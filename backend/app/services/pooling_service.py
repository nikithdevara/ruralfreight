import json
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import status
from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import AppError
from app.core.permissions import get_owned_business
from app.engines.compatibility.engine import evaluate_shipment_compatibility
from app.models.logistics import Shipment, ShipmentStatus, Vehicle, VehicleStatus
from app.models.pooling import (
    ApprovalDecision,
    AuditLog,
    IdempotencyRecord,
    PoolingApproval,
    PoolingProposal,
    PoolingProposalShipment,
    ProposalStatus,
)
from app.models.profile import Business
from app.models.routing import RoutePlan
from app.models.user import User, UserRole
from app.repositories.pooling_repository import ACTIVE_PROPOSAL_STATUSES, PoolingRepository
from app.repositories.shipment_repository import ShipmentRepository
from app.repositories.vehicle_repository import VehicleRepository
from app.schemas.logistics import PaginatedResponse
from app.schemas.pooling import (
    ApprovalDecisionRequest,
    CompatibilityMatchOut,
    ConstraintCheckOut,
    PoolingProposalCreate,
    PoolingProposalOut,
)


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def _log_audit(
    db: Session,
    *,
    actor_user_id: UUID,
    action: str,
    entity_type: str,
    entity_id: UUID,
    details: dict[str, object] | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_user_id=actor_user_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            details_json=json.dumps(details) if details else None,
        )
    )


def _get_user_business(db: Session, user: User) -> Business:
    biz = db.scalar(select(Business).where(Business.owner_user_id == user.id))
    if biz is None:
        raise AppError(
            code="BUSINESS_PROFILE_REQUIRED",
            message="Business profile required.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    return biz


def discover_compatible_shipments(
    db: Session,
    *,
    shipment_id: UUID,
    current_user: User,
    pickup_town: str | None = None,
    drop_town: str | None = None,
    only_feasible: bool = True,
    vehicle_id: UUID | None = None,
    page: int = 1,
    page_size: int = 20,
) -> PaginatedResponse[CompatibilityMatchOut]:
    primary = ShipmentRepository(db).get_by_id(shipment_id)
    if primary is None:
        raise AppError(
            code="NOT_FOUND",
            message="Shipment not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    get_owned_business(primary.business_id, current_user, db)

    vehicle: Vehicle | None = None
    if vehicle_id is not None:
        vehicle = VehicleRepository(db).get_by_id(vehicle_id)
        if vehicle is None:
            raise AppError(
                code="NOT_FOUND",
                message="Vehicle not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

    stmt = (
        select(Shipment)
        .options(joinedload(Shipment.cargo))
        .where(
            Shipment.id != primary.id,
            Shipment.status == ShipmentStatus.SUBMITTED.value,
        )
    )
    if pickup_town:
        stmt = stmt.where(Shipment.pickup_town.ilike(f"%{pickup_town}%"))
    if drop_town:
        stmt = stmt.where(Shipment.drop_town.ilike(f"%{drop_town}%"))

    candidates = list(db.scalars(stmt).all())
    pooling_repo = PoolingRepository(db)

    matches: list[CompatibilityMatchOut] = []
    for cand in candidates:
        if pooling_repo.shipment_in_active_proposal(cand.id):
            continue
        ev = evaluate_shipment_compatibility(primary, cand, vehicle=vehicle)
        if only_feasible and not ev.is_feasible:
            continue
        matches.append(
            CompatibilityMatchOut(
                shipment_id=cand.id,
                reference_code=cand.reference_code,
                pickup_town=cand.pickup_town,
                drop_town=cand.drop_town,
                cargo_category=cand.cargo.category,
                weight_kg=cand.cargo.weight_kg,
                volume_m3=cand.cargo.volume_m3,
                is_feasible=ev.is_feasible,
                score=ev.score,
                category=ev.category,
                pickup_proximity_km=ev.pickup_proximity_km,
                delivery_proximity_km=ev.delivery_proximity_km,
                distance_source=ev.distance_source,
                scoring_note=ev.scoring_note,
                checks=[
                    ConstraintCheckOut(
                        name=c.name, passed=c.passed, is_hard=c.is_hard, detail=c.detail
                    )
                    for c in ev.checks
                ],
                compatibility_reasons=ev.compatibility_reasons,
                rejection_reasons=ev.rejection_reasons,
            )
        )

    matches.sort(key=lambda m: (m.is_feasible, m.score), reverse=True)
    total = len(matches)
    start = (page - 1) * page_size
    return PaginatedResponse(
        items=matches[start : start + page_size],
        total=total,
        page=page,
        page_size=page_size,
    )


def _validate_proposal_shipments_and_vehicle(
    db: Session,
    shipments: list[Shipment],
    vehicle: Vehicle | None,
    *,
    proposal_id: UUID | None = None,
) -> tuple[float, float]:
    if not shipments:
        raise AppError(
            code="EMPTY_PROPOSAL",
            message="A pooling proposal must include at least one shipment.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    seen_ids: set[UUID] = set()
    repo = PoolingRepository(db)
    for shp in shipments:
        if shp.id in seen_ids:
            raise AppError(
                code="DUPLICATE_SHIPMENT",
                message="Duplicate shipment inclusion is not allowed.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        seen_ids.add(shp.id)
        if shp.status != ShipmentStatus.SUBMITTED.value:
            raise AppError(
                code="INELIGIBLE_SHIPMENT",
                message=f"Shipment {shp.reference_code} is '{shp.status}' and ineligible for pooling.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if repo.shipment_in_active_proposal(shp.id, exclude_proposal_id=proposal_id):
            raise AppError(
                code="SHIPMENT_ALREADY_POOLED",
                message=f"Shipment {shp.reference_code} already belongs to an active proposal.",
                status_code=status.HTTP_409_CONFLICT,
            )

    anchor = shipments[0]
    for other in shipments[1:]:
        ev = evaluate_shipment_compatibility(anchor, other, vehicle=vehicle)
        if not ev.is_feasible:
            raise AppError(
                code="INCOMPATIBLE_SHIPMENTS",
                message="; ".join(ev.rejection_reasons) or "Shipments failed compatibility checks.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

    total_wt = round(sum(s.cargo.weight_kg for s in shipments), 2)
    total_vol = round(sum(s.cargo.volume_m3 for s in shipments), 3)

    if vehicle is not None:
        if not vehicle.is_active or vehicle.status != VehicleStatus.AVAILABLE.value:
            raise AppError(
                code="VEHICLE_UNAVAILABLE",
                message="Selected vehicle is not active and available.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if total_wt > vehicle.available_weight_kg or total_vol > vehicle.available_volume_m3:
            raise AppError(
                code="CAPACITY_EXCEEDED",
                message="Combined cargo exceeds selected vehicle's available capacity.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if any(s.cargo.requires_covered_body for s in shipments) and not vehicle.is_covered:
            raise AppError(
                code="COVERED_BODY_REQUIRED",
                message="At least one shipment requires a covered vehicle body.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

    return total_wt, total_vol


def _invalidate_approvals_on_material_change(
    db: Session,
    proposal: PoolingProposal,
    *,
    actor_user_id: UUID,
    reason: str,
) -> None:
    proposal.version += 1
    if proposal.status == ProposalStatus.APPROVED.value:
        proposal.status = ProposalStatus.PROPOSED.value
    db.execute(
        update(PoolingApproval)
        .where(
            PoolingApproval.proposal_id == proposal.id,
            PoolingApproval.is_valid.is_(True),
        )
        .values(is_valid=False)
    )
    db.execute(
        update(RoutePlan)
        .where(
            RoutePlan.proposal_id == proposal.id,
            RoutePlan.is_valid.is_(True),
        )
        .values(
            is_valid=False,
            invalidation_reason=(
                f"Proposal modified ({reason}) to v{proposal.version}; route plan requires re-optimization."
            ),
        )
    )
    _log_audit(
        db,
        actor_user_id=actor_user_id,
        action="proposal_material_change",
        entity_type="pooling_proposal",
        entity_id=proposal.id,
        details={"new_version": proposal.version, "reason": reason},
    )


def create_pooling_proposal(
    db: Session,
    current_user: User,
    payload: PoolingProposalCreate,
) -> PoolingProposalOut:
    if len(set(payload.shipment_ids)) != len(payload.shipment_ids):
        raise AppError(
            code="DUPLICATE_SHIPMENT",
            message="Duplicate shipment IDs in proposal request.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    shipments: list[Shipment] = []
    shp_repo = ShipmentRepository(db)
    for sid in payload.shipment_ids:
        shp = shp_repo.get_by_id(sid)
        if shp is None:
            raise AppError(
                code="NOT_FOUND",
                message=f"Shipment {sid} not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        shipments.append(shp)

    if current_user.role == UserRole.BUSINESS.value:
        user_biz = _get_user_business(db, current_user)
        if not any(s.business_id == user_biz.id for s in shipments):
            raise AppError(
                code="FORBIDDEN",
                message="You must include at least one of your own shipments.",
                status_code=status.HTTP_403_FORBIDDEN,
            )

    vehicle: Vehicle | None = None
    if payload.vehicle_id is not None:
        vehicle = VehicleRepository(db).get_by_id(payload.vehicle_id)
        if vehicle is None:
            raise AppError(
                code="NOT_FOUND",
                message="Vehicle not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

    total_wt, total_vol = _validate_proposal_shipments_and_vehicle(db, shipments, vehicle)

    proposal = PoolingProposal(
        code=f"POOL-{secrets.token_hex(3).upper()}",
        corridor_name=payload.corridor_name,
        created_by_user_id=current_user.id,
        vehicle_id=vehicle.id if vehicle else None,
        version=1,
        status=ProposalStatus.PROPOSED.value,
        total_weight_kg=total_wt,
        total_volume_m3=total_vol,
        expires_at=datetime.now(UTC) + timedelta(hours=payload.expires_in_hours),
    )
    db.add(proposal)
    db.flush()

    for shp in shipments:
        db.add(
            PoolingProposalShipment(
                proposal_id=proposal.id,
                shipment_id=shp.id,
                business_id=shp.business_id,
                added_by_user_id=current_user.id,
                added_in_version=1,
            )
        )

    _log_audit(
        db,
        actor_user_id=current_user.id,
        action="proposal_created",
        entity_type="pooling_proposal",
        entity_id=proposal.id,
        details={"code": proposal.code, "version": 1},
    )
    db.commit()
    loaded = PoolingRepository(db).get_by_id(proposal.id)
    assert loaded is not None
    return PoolingProposalOut.model_validate(loaded)


def _ensure_proposal_access(
    db: Session, proposal: PoolingProposal, current_user: User
) -> Business | None:
    if current_user.role in {UserRole.ADMIN.value, UserRole.TRANSPORTER.value}:
        return None
    user_biz = _get_user_business(db, current_user)
    if not any(m.business_id == user_biz.id for m in proposal.shipments):
        raise AppError(
            code="FORBIDDEN",
            message="You do not participate in this pooling proposal.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return user_biz


def get_pooling_proposal(
    db: Session, proposal_id: UUID, current_user: User
) -> PoolingProposalOut:
    proposal = PoolingRepository(db).get_by_id(proposal_id)
    if proposal is None:
        raise AppError(
            code="NOT_FOUND",
            message="Pooling proposal not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _ensure_proposal_access(db, proposal, current_user)
    return PoolingProposalOut.model_validate(proposal)


def list_pooling_proposals(
    db: Session, current_user: User
) -> list[PoolingProposalOut]:
    repo = PoolingRepository(db)
    if current_user.role in {UserRole.ADMIN.value, UserRole.TRANSPORTER.value}:
        rows = repo.list_all()
    else:
        biz = _get_user_business(db, current_user)
        rows = repo.list_for_business(biz.id)
    return [PoolingProposalOut.model_validate(p) for p in rows]


def add_shipment_to_proposal(
    db: Session,
    *,
    proposal_id: UUID,
    shipment_id: UUID,
    current_user: User,
) -> PoolingProposalOut:
    repo = PoolingRepository(db)
    proposal = repo.get_by_id(proposal_id)
    if proposal is None:
        raise AppError(
            code="NOT_FOUND",
            message="Pooling proposal not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _ensure_proposal_access(db, proposal, current_user)
    if proposal.status not in ACTIVE_PROPOSAL_STATUSES:
        raise AppError(
            code="PROPOSAL_CLOSED",
            message=f"Cannot modify proposal in '{proposal.status}' status.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    new_shp = ShipmentRepository(db).get_by_id(shipment_id)
    if new_shp is None:
        raise AppError(
            code="NOT_FOUND",
            message="Shipment not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    shp_repo = ShipmentRepository(db)
    current_shipments = [
        shp_repo.get_by_id(m.shipment_id) for m in proposal.shipments
    ]
    all_shipments = [s for s in current_shipments if s is not None] + [new_shp]
    vehicle = VehicleRepository(db).get_by_id(proposal.vehicle_id) if proposal.vehicle_id else None

    total_wt, total_vol = _validate_proposal_shipments_and_vehicle(
        db, all_shipments, vehicle, proposal_id=proposal.id
    )
    _invalidate_approvals_on_material_change(
        db, proposal, actor_user_id=current_user.id, reason="shipment_added"
    )

    proposal.total_weight_kg = total_wt
    proposal.total_volume_m3 = total_vol
    db.add(
        PoolingProposalShipment(
            proposal_id=proposal.id,
            shipment_id=new_shp.id,
            business_id=new_shp.business_id,
            added_by_user_id=current_user.id,
            added_in_version=proposal.version,
        )
    )
    db.commit()
    db.expire_all()
    loaded = repo.get_by_id(proposal.id)
    assert loaded is not None
    return PoolingProposalOut.model_validate(loaded)


def remove_shipment_from_proposal(
    db: Session,
    *,
    proposal_id: UUID,
    shipment_id: UUID,
    current_user: User,
) -> PoolingProposalOut:
    repo = PoolingRepository(db)
    proposal = repo.get_by_id(proposal_id)
    if proposal is None:
        raise AppError(
            code="NOT_FOUND",
            message="Pooling proposal not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _ensure_proposal_access(db, proposal, current_user)
    if len(proposal.shipments) <= 1:
        raise AppError(
            code="MIN_SHIPMENTS_REQUIRED",
            message="Cannot remove the last shipment from a pooling proposal.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    target_member = next(
        (m for m in proposal.shipments if m.shipment_id == shipment_id), None
    )
    if target_member is None:
        raise AppError(
            code="NOT_FOUND",
            message="Shipment is not part of this proposal.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    db.delete(target_member)
    db.flush()

    shp_repo = ShipmentRepository(db)
    remaining = [
        shp_repo.get_by_id(m.shipment_id)
        for m in proposal.shipments
        if m.shipment_id != shipment_id
    ]
    valid_remaining = [s for s in remaining if s is not None]
    proposal.total_weight_kg = round(sum(s.cargo.weight_kg for s in valid_remaining), 2)
    proposal.total_volume_m3 = round(sum(s.cargo.volume_m3 for s in valid_remaining), 3)

    _invalidate_approvals_on_material_change(
        db, proposal, actor_user_id=current_user.id, reason="shipment_removed"
    )
    db.commit()
    db.expire_all()
    loaded = repo.get_by_id(proposal.id)
    assert loaded is not None
    return PoolingProposalOut.model_validate(loaded)


def assign_vehicle_to_proposal(
    db: Session,
    *,
    proposal_id: UUID,
    vehicle_id: UUID,
    current_user: User,
) -> PoolingProposalOut:
    repo = PoolingRepository(db)
    proposal = repo.get_by_id(proposal_id)
    if proposal is None:
        raise AppError(
            code="NOT_FOUND",
            message="Pooling proposal not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _ensure_proposal_access(db, proposal, current_user)
    vehicle = VehicleRepository(db).get_by_id(vehicle_id)
    if vehicle is None:
        raise AppError(
            code="NOT_FOUND",
            message="Vehicle not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    shp_repo = ShipmentRepository(db)
    shipments = [
        shp_repo.get_by_id(m.shipment_id) for m in proposal.shipments
    ]
    valid_shipments = [s for s in shipments if s is not None]
    _validate_proposal_shipments_and_vehicle(
        db, valid_shipments, vehicle, proposal_id=proposal.id
    )

    proposal.vehicle_id = vehicle.id
    _invalidate_approvals_on_material_change(
        db, proposal, actor_user_id=current_user.id, reason="vehicle_changed"
    )
    db.commit()
    db.expire_all()
    loaded = repo.get_by_id(proposal.id)
    assert loaded is not None
    return PoolingProposalOut.model_validate(loaded)


def decide_proposal(
    db: Session,
    *,
    proposal_id: UUID,
    decision: ApprovalDecision,
    payload: ApprovalDecisionRequest,
    current_user: User,
    idempotency_key: str | None = None,
) -> PoolingProposalOut:
    repo = PoolingRepository(db)
    proposal = repo.get_by_id(proposal_id, for_update=True)
    if proposal is None:
        raise AppError(
            code="NOT_FOUND",
            message="Pooling proposal not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    if (
        payload.expected_version is not None
        and payload.expected_version != proposal.version
    ):
        raise AppError(
            code="STALE_PROPOSAL_VERSION",
            message=(
                f"Proposal is at version {proposal.version}, "
                f"not {payload.expected_version}. Re-review required."
            ),
            status_code=status.HTTP_409_CONFLICT,
        )

    # Scope idempotency strictly to the current proposal version
    endpoint = f"/pooling/{proposal_id}/v{proposal.version}/{decision.value}"
    if idempotency_key:
        cached = repo.get_idempotency_record(
            actor_user_id=current_user.id, endpoint=endpoint, key=idempotency_key
        )
        if cached is not None:
            return PoolingProposalOut.model_validate_json(cached.response_body)
    user_biz = _ensure_proposal_access(db, proposal, current_user)
    if user_biz is None:
        raise AppError(
            code="FORBIDDEN",
            message="Only participating businesses can submit business approval decisions.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    now = datetime.now(UTC)
    if _as_utc(proposal.expires_at) < now:
        proposal.status = ProposalStatus.EXPIRED.value
        db.commit()
        raise AppError(
            code="PROPOSAL_EXPIRED",
            message="This pooling proposal has expired.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    if proposal.status not in {ProposalStatus.PROPOSED.value, ProposalStatus.APPROVED.value}:
        raise AppError(
            code="PROPOSAL_NOT_ACTIONABLE",
            message=f"Proposal in '{proposal.status}' status cannot be approved or rejected.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    existing_for_version = next(
        (
            a
            for a in proposal.approvals
            if a.business_id == user_biz.id
            and a.proposal_version == proposal.version
            and a.is_valid
        ),
        None,
    )
    if existing_for_version is not None:
        if existing_for_version.decision == decision.value:
            return PoolingProposalOut.model_validate(proposal)
        raise AppError(
            code="ALREADY_DECIDED",
            message="Your business already submitted a conflicting decision for this version.",
            status_code=status.HTTP_409_CONFLICT,
        )

    db.add(
        PoolingApproval(
            proposal_id=proposal.id,
            proposal_version=proposal.version,
            business_id=user_biz.id,
            actor_user_id=current_user.id,
            decision=decision.value,
            remarks=payload.remarks,
            is_valid=True,
        )
    )
    db.flush()

    if decision == ApprovalDecision.REJECTED:
        proposal.status = ProposalStatus.REJECTED.value
    else:
        participating_biz_ids = {m.business_id for m in proposal.shipments}
        approved_biz_ids = {
            a.business_id
            for a in proposal.approvals
            if a.proposal_version == proposal.version
            and a.is_valid
            and a.decision == ApprovalDecision.APPROVED.value
        }
        approved_biz_ids.add(user_biz.id)
        if participating_biz_ids.issubset(approved_biz_ids):
            proposal.status = ProposalStatus.APPROVED.value

    _log_audit(
        db,
        actor_user_id=current_user.id,
        action=f"proposal_{decision.value}",
        entity_type="pooling_proposal",
        entity_id=proposal.id,
        details={"version": proposal.version, "business_id": str(user_biz.id)},
    )
    db.flush()
    db.expire_all()
    loaded = repo.get_by_id(proposal.id)
    assert loaded is not None
    out = PoolingProposalOut.model_validate(loaded)

    if idempotency_key:
        db.add(
            IdempotencyRecord(
                actor_user_id=current_user.id,
                endpoint=endpoint,
                idempotency_key=idempotency_key,
                response_status=200,
                response_body=out.model_dump_json(by_alias=True),
            )
        )

    db.commit()
    return out
