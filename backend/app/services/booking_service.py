import json
import secrets
from datetime import UTC, datetime
from uuid import UUID

from fastapi import status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import AppError
from app.models.booking import (
    AssignmentStatus,
    Booking,
    BookingShipment,
    BookingStatus,
    DriverStatus,
    Notification,
    VehicleAssignment,
)
from app.models.logistics import Shipment, ShipmentStatus, ShipmentStatusHistory, Vehicle, VehicleStatus
from app.models.pooling import IdempotencyRecord, ProposalStatus
from app.models.profile import Business, BusinessMember, DriverProfile, TransporterProfile
from app.models.routing import RoutePlan
from app.models.user import User, UserRole
from app.repositories.booking_repository import BookingRepository, NotificationRepository
from app.repositories.pooling_repository import PoolingRepository
from app.repositories.route_repository import RouteRepository
from app.schemas.booking import (
    AssignBookingResourcesRequest,
    BookingResponse,
    BookingShipmentSnapshotOut,
    CancelBookingRequest,
    CreateBookingRequest,
    NotificationResponse,
    RejectBookingRequest,
    VehicleAssignmentOut,
)
from app.services.pooling_service import _ensure_proposal_access, _log_audit

ELIGIBLE_NOTIFICATION_MEMBER_ROLES = {"owner", "operator", "manager", "dispatcher"}
ELIGIBLE_BOOKING_SHIPMENT_STATES = {ShipmentStatus.SUBMITTED.value, ShipmentStatus.POOLED.value}


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _is_postgres(db: Session) -> bool:
    return db.get_bind().dialect.name == "postgresql"


def _to_booking_response(booking: Booking) -> BookingResponse:
    return BookingResponse(
        id=booking.id,
        booking_code=booking.booking_code,
        proposal_id=booking.proposal_id,
        proposal_version=booking.proposal_version,
        route_plan_id=booking.route_plan_id,
        transporter_id=booking.transporter_id,
        created_by_user_id=booking.created_by_user_id,
        status=booking.status,
        total_pooled_cost_paise=booking.total_pooled_cost_paise,
        estimated_total_cost_inr=round(booking.total_pooled_cost_paise / 100.0, 2),
        accepted_at=booking.accepted_at,
        rejected_at=booking.rejected_at,
        rejection_reason=booking.rejection_reason,
        cancelled_at=booking.cancelled_at,
        cancellation_reason=booking.cancellation_reason,
        shipment_snapshots=[
            BookingShipmentSnapshotOut.model_validate(s)
            for s in sorted(booking.shipment_snapshots, key=lambda x: str(x.shipment_id))
        ],
        assignments=[
            VehicleAssignmentOut.model_validate(a) for a in sorted(booking.assignments, key=lambda x: x.assigned_at)
        ],
        created_at=booking.created_at,
        updated_at=booking.updated_at,
    )


def _check_idempotency(
    db: Session,
    *,
    user_id: UUID,
    scope: str,
    idempotency_key: str | None,
    request_hash: str,
) -> UUID | None:
    if not idempotency_key:
        return None
    existing = db.scalars(
        select(IdempotencyRecord).where(
            IdempotencyRecord.actor_user_id == user_id,
            IdempotencyRecord.endpoint == scope,
            IdempotencyRecord.idempotency_key == idempotency_key,
        )
    ).one_or_none()
    if existing is None:
        return None
    body = json.loads(existing.response_body)
    if body.get("request_hash") != request_hash:
        raise AppError(
            code="IDEMPOTENCY_CONFLICT",
            message="Idempotency-Key was already used with a different request payload.",
            status_code=status.HTTP_409_CONFLICT,
        )
    return UUID(str(body["booking_id"]))


def _save_idempotency(
    db: Session,
    *,
    user_id: UUID,
    scope: str,
    idempotency_key: str | None,
    request_hash: str,
    booking_id: UUID,
    status_code: int,
) -> None:
    if not idempotency_key:
        return
    db.add(
        IdempotencyRecord(
            actor_user_id=user_id,
            endpoint=scope,
            idempotency_key=idempotency_key,
            response_status=status_code,
            response_body=json.dumps({"request_hash": request_hash, "booking_id": str(booking_id)}),
        )
    )


def _resolve_idempotency_race(
    db: Session,
    *,
    user_id: UUID,
    scope: str,
    idempotency_key: str | None,
    request_hash: str,
) -> BookingResponse:
    db.rollback()
    cached_id = _check_idempotency(
        db,
        user_id=user_id,
        scope=scope,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
    )
    if cached_id is not None:
        existing = BookingRepository(db).get_by_id(cached_id)
        if existing is not None:
            return _to_booking_response(existing)
    raise AppError(
        code="IDEMPOTENCY_CONFLICT",
        message="Concurrent request with the same Idempotency-Key could not be resolved.",
        status_code=status.HTTP_409_CONFLICT,
    )


def _is_idempotency_violation(exc: IntegrityError) -> bool:
    msg = str(exc.orig).lower()
    return (
        "uq_idempotency_actor_endpoint_key" in msg
        or "idempotency_records" in msg
    )


def _handle_integrity_error(exc: IntegrityError) -> AppError:
    msg = str(exc.orig).lower()
    if "uq_active_booking_per_proposal" in msg or "bookings.proposal_id" in msg:
        return AppError(
            code="BOOKING_ALREADY_ACTIVE",
            message="An active booking already exists for this pooling proposal.",
            status_code=status.HTTP_409_CONFLICT,
        )
    if "uq_active_vehicle_assignment" in msg or "vehicle_assignments.vehicle_id" in msg:
        return AppError(
            code="VEHICLE_ALREADY_ASSIGNED",
            message="Vehicle is already actively assigned to another booking.",
            status_code=status.HTTP_409_CONFLICT,
        )
    if "uq_active_driver_assignment" in msg or "vehicle_assignments.driver_id" in msg:
        return AppError(
            code="DRIVER_ALREADY_ASSIGNED",
            message="Driver is already actively assigned to another booking.",
            status_code=status.HTTP_409_CONFLICT,
        )
    return AppError(
        code="BOOKING_CONFLICT",
        message="Concurrent booking or assignment conflict detected.",
        status_code=status.HTTP_409_CONFLICT,
    )


def _resolve_business_recipients(db: Session, business_ids: set[UUID]) -> set[UUID]:
    if not business_ids:
        return set()
    recipients: set[UUID] = set()

    # Owners (active users only)
    owner_rows = db.scalars(
        select(Business.owner_user_id)
        .join(User, User.id == Business.owner_user_id)
        .where(Business.id.in_(business_ids), User.is_active.is_(True))
    ).all()
    recipients.update(owner_rows)

    # Operational members (active users only)
    member_rows = db.scalars(
        select(BusinessMember.user_id)
        .join(User, User.id == BusinessMember.user_id)
        .where(
            BusinessMember.business_id.in_(business_ids),
            BusinessMember.member_role.in_(ELIGIBLE_NOTIFICATION_MEMBER_ROLES),
            User.is_active.is_(True),
        )
    ).all()
    recipients.update(member_rows)
    return recipients


def _create_notifications(
    db: Session,
    *,
    recipient_user_ids: set[UUID],
    notification_type: str,
    title: str,
    message: str,
    entity_type: str,
    entity_id: UUID,
) -> None:
    for uid in sorted(recipient_user_ids, key=str):
        db.add(
            Notification(
                user_id=uid,
                notification_type=notification_type,
                title=title,
                message=message,
                entity_type=entity_type,
                entity_id=str(entity_id),
            )
        )


def _load_booking_shipments(
    db: Session,
    booking: Booking,
    *,
    for_update: bool = False,
) -> list[Shipment]:
    shp_ids = sorted((s.shipment_id for s in booking.shipment_snapshots), key=str)
    if not shp_ids:
        return []
    stmt = (
        select(Shipment)
        .where(Shipment.id.in_(shp_ids))
        .options(joinedload(Shipment.cargo))
        .order_by(Shipment.id)
    )
    if for_update:
        stmt = stmt.with_for_update(of=Shipment)
    by_id = {s.id: s for s in db.scalars(stmt).unique().all()}
    return [by_id[sid] for sid in shp_ids if sid in by_id]


def _get_participating_business_ids(db: Session, booking: Booking) -> set[UUID]:
    shipments = _load_booking_shipments(db, booking, for_update=True)
    return {s.business_id for s in shipments}


def _ensure_booking_transporter_or_admin(
    db: Session, current_user: User, booking: Booking
) -> TransporterProfile | None:
    if current_user.role == UserRole.ADMIN.value:
        return db.scalars(
            select(TransporterProfile).where(TransporterProfile.id == booking.transporter_id)
        ).one_or_none()
    if current_user.role != UserRole.TRANSPORTER.value:
        raise AppError(
            code="FORBIDDEN",
            message="Only the assigned transporter or admin can perform this action.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    transporter = db.scalars(
        select(TransporterProfile).where(TransporterProfile.user_id == current_user.id)
    ).one_or_none()
    if transporter is None or transporter.id != booking.transporter_id:
        raise AppError(
            code="FORBIDDEN",
            message="You do not own the transporter profile assigned to this booking.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return transporter


def _ensure_booking_read_access(db: Session, current_user: User, booking: Booking) -> None:
    if current_user.role == UserRole.ADMIN.value:
        return
    if current_user.role == UserRole.TRANSPORTER.value:
        transporter = db.scalars(
            select(TransporterProfile).where(TransporterProfile.user_id == current_user.id)
        ).one_or_none()
        if transporter is not None and transporter.id == booking.transporter_id:
            return
    elif current_user.role == UserRole.DRIVER.value:
        driver = db.scalars(select(DriverProfile).where(DriverProfile.user_id == current_user.id)).one_or_none()
        if driver is not None and any(a.driver_id == driver.id for a in booking.assignments):
            return
    elif current_user.role == UserRole.BUSINESS.value:
        if booking.proposal_id is not None:
            proposal = PoolingRepository(db).get_by_id(booking.proposal_id)
            if proposal is not None:
                _ensure_proposal_access(db, proposal, current_user)
                return
    raise AppError(
        code="FORBIDDEN",
        message="You do not have access to this booking.",
        status_code=status.HTTP_403_FORBIDDEN,
    )


def create_booking(
    db: Session,
    current_user: User,
    payload: CreateBookingRequest,
    *,
    idempotency_key: str | None = None,
) -> BookingResponse:
    booking_repo = BookingRepository(db)
    request_hash = json.dumps(
        {
            "proposal_id": str(payload.proposal_id),
            "route_plan_id": str(payload.route_plan_id),
            "transporter_id": str(payload.transporter_id),
        },
        sort_keys=True,
    )
    scope = f"booking_create:{payload.proposal_id}"
    cached_id = _check_idempotency(
        db, user_id=current_user.id, scope=scope, idempotency_key=idempotency_key, request_hash=request_hash
    )
    if cached_id is not None:
        existing = booking_repo.get_by_id(cached_id)
        if existing is not None:
            return _to_booking_response(existing)

    proposal = PoolingRepository(db).get_by_id(payload.proposal_id, for_update=True)
    if proposal is None:
        raise AppError(code="PROPOSAL_NOT_FOUND", message="Pooling proposal not found.", status_code=404)
    _ensure_proposal_access(db, proposal, current_user)

    if proposal.status != ProposalStatus.APPROVED.value:
        raise AppError(
            code="PROPOSAL_NOT_APPROVED",
            message="Bookings can only be created from approved pooling proposals.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if _ensure_utc(proposal.expires_at) <= datetime.now(UTC):
        raise AppError(
            code="PROPOSAL_EXPIRED",
            message="Pooling proposal has expired.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    route_plan: RoutePlan | None = RouteRepository(db).get_by_id(payload.route_plan_id)
    if route_plan is None:
        raise AppError(code="ROUTE_PLAN_NOT_FOUND", message="Route plan not found.", status_code=404)
    if route_plan.proposal_id != proposal.id:
        raise AppError(
            code="ROUTE_PROPOSAL_MISMATCH",
            message="Route plan does not belong to the specified proposal.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if not route_plan.is_valid or route_plan.proposal_version != proposal.version:
        raise AppError(
            code="STALE_ROUTE_PLAN",
            message="Route plan is stale or invalidated; re-optimize before creating a booking.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    transporter = db.scalars(
        select(TransporterProfile).where(TransporterProfile.id == payload.transporter_id)
    ).one_or_none()
    if transporter is None:
        raise AppError(code="TRANSPORTER_NOT_FOUND", message="Transporter profile not found.", status_code=404)
    transporter_user = db.scalars(select(User).where(User.id == transporter.user_id)).one()
    if not transporter_user.is_active:
        raise AppError(
            code="TRANSPORTER_INACTIVE",
            message="Selected transporter account is inactive.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if not transporter.is_available:
        raise AppError(
            code="TRANSPORTER_UNAVAILABLE",
            message="Selected transporter is currently unavailable for new bookings.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    if booking_repo.get_active_for_proposal(proposal.id) is not None:
        raise AppError(
            code="BOOKING_ALREADY_ACTIVE",
            message="An active booking already exists for this pooling proposal.",
            status_code=status.HTTP_409_CONFLICT,
        )

    booking = Booking(
        booking_code=f"RF-BK-{secrets.token_hex(4).upper()}",
        proposal_id=proposal.id,
        proposal_version=proposal.version,
        route_plan_id=route_plan.id,
        transporter_id=transporter.id,
        created_by_user_id=current_user.id,
        status=BookingStatus.PENDING_ACCEPTANCE.value,
        total_pooled_cost_paise=route_plan.total_pooled_cost_paise,
    )
    for item in proposal.shipments:
        booking.shipment_snapshots.append(BookingShipment(shipment_id=item.shipment_id))

    try:
        booking_repo.create(booking)
        _save_idempotency(
            db,
            user_id=current_user.id,
            scope=scope,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            booking_id=booking.id,
            status_code=201,
        )
        _create_notifications(
            db,
            recipient_user_ids={transporter.user_id},
            notification_type="booking_created",
            title="New Pooled Booking Request",
            message=f"Booking {booking.booking_code} for corridor '{proposal.corridor_name}' awaits your acceptance.",
            entity_type="booking",
            entity_id=booking.id,
        )
        _log_audit(
            db,
            actor_user_id=current_user.id,
            action="booking_created",
            entity_type="booking",
            entity_id=booking.id,
            details={
                "before": None,
                "after": {
                    "status": booking.status,
                    "proposal_id": str(proposal.id),
                    "proposal_version": proposal.version,
                    "route_plan_id": str(route_plan.id),
                    "transporter_id": str(transporter.id),
                    "total_pooled_cost_paise": booking.total_pooled_cost_paise,
                },
            },
        )
        db.commit()
    except IntegrityError as exc:
        if idempotency_key and _is_idempotency_violation(exc):
            return _resolve_idempotency_race(
                db,
                user_id=current_user.id,
                scope=scope,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
            )
        db.rollback()
        raise _handle_integrity_error(exc) from exc

    db.refresh(booking)
    return _to_booking_response(booking)


def list_bookings(
    db: Session,
    current_user: User,
    *,
    status_filter: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[BookingResponse]:
    repo = BookingRepository(db)
    if current_user.role == UserRole.ADMIN.value:
        rows = repo.list_bookings(status_filter=status_filter, limit=limit, offset=offset)
    elif current_user.role == UserRole.TRANSPORTER.value:
        trans = db.scalars(
            select(TransporterProfile).where(TransporterProfile.user_id == current_user.id)
        ).one_or_none()
        if trans is None:
            return []
        rows = repo.list_bookings(status_filter=status_filter, transporter_id=trans.id, limit=limit, offset=offset)
    elif current_user.role == UserRole.DRIVER.value:
        drv = db.scalars(select(DriverProfile).where(DriverProfile.user_id == current_user.id)).one_or_none()
        if drv is None:
            return []
        rows = repo.list_bookings(status_filter=status_filter, driver_id=drv.id, limit=limit, offset=offset)
    else:
        biz_ids = set(
            db.scalars(select(Business.id).where(Business.owner_user_id == current_user.id)).all()
        )
        biz_ids.update(
            db.scalars(select(BusinessMember.business_id).where(BusinessMember.user_id == current_user.id)).all()
        )
        proposal_ids: list[UUID] = []
        pooling_repo = PoolingRepository(db)
        for bid in biz_ids:
            proposal_ids.extend(p.id for p in pooling_repo.list_for_business(bid))
        rows = repo.list_bookings(
            status_filter=status_filter,
            proposal_ids=list(set(proposal_ids)),
            limit=limit,
            offset=offset,
        )
    return [_to_booking_response(b) for b in rows]


def get_booking(db: Session, current_user: User, booking_id: UUID) -> BookingResponse:
    booking = BookingRepository(db).get_by_id(booking_id)
    if booking is None:
        raise AppError(code="BOOKING_NOT_FOUND", message="Booking not found.", status_code=404)
    _ensure_booking_read_access(db, current_user, booking)
    return _to_booking_response(booking)


def accept_booking(
    db: Session,
    current_user: User,
    booking_id: UUID,
    *,
    idempotency_key: str | None = None,
) -> BookingResponse:
    repo = BookingRepository(db)
    request_hash = json.dumps({"booking_id": str(booking_id), "action": "accept"}, sort_keys=True)
    scope = f"booking_accept:{booking_id}"
    cached_id = _check_idempotency(
        db, user_id=current_user.id, scope=scope, idempotency_key=idempotency_key, request_hash=request_hash
    )
    if cached_id is not None:
        existing = repo.get_by_id(cached_id)
        if existing is not None:
            return _to_booking_response(existing)

    booking = repo.get_by_id(booking_id, for_update=True)
    if booking is None:
        raise AppError(code="BOOKING_NOT_FOUND", message="Booking not found.", status_code=404)
    _ensure_booking_transporter_or_admin(db, current_user, booking)

    if booking.status != BookingStatus.PENDING_ACCEPTANCE.value:
        raise AppError(
            code="INVALID_BOOKING_TRANSITION",
            message=f"Cannot accept booking from status '{booking.status}'.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    shipments = _load_booking_shipments(db, booking, for_update=True)
    snap_by_shp = {s.shipment_id: s for s in booking.shipment_snapshots}
    prev_status = booking.status
    now = datetime.now(UTC)

    for shipment in shipments:
        if shipment.status not in ELIGIBLE_BOOKING_SHIPMENT_STATES:
            raise AppError(
                code="INVALID_SHIPMENT_STATE",
                message=(f"Shipment {shipment.reference_code} is in state '{shipment.status}' and cannot be booked."),
                status_code=status.HTTP_409_CONFLICT,
            )
        snap = snap_by_shp[shipment.id]
        snap.previous_status = shipment.status
        snap.status_at_acceptance = ShipmentStatus.BOOKED.value
        shipment.status = ShipmentStatus.BOOKED.value
        db.add(
            ShipmentStatusHistory(
                shipment_id=shipment.id,
                previous_status=snap.previous_status,
                new_status=ShipmentStatus.BOOKED.value,
                changed_by_user_id=current_user.id,
                remarks=f"Booked under {booking.booking_code}.",
            )
        )

    booking.status = BookingStatus.ACCEPTED.value
    booking.accepted_at = now

    _save_idempotency(
        db,
        user_id=current_user.id,
        scope=scope,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        booking_id=booking.id,
        status_code=200,
    )
    biz_recipients = _resolve_business_recipients(db, {s.business_id for s in shipments})
    _create_notifications(
        db,
        recipient_user_ids=biz_recipients,
        notification_type="booking_accepted",
        title="Booking Accepted by Transporter",
        message=f"Booking {booking.booking_code} has been accepted. Vehicle and driver assignment pending.",
        entity_type="booking",
        entity_id=booking.id,
    )
    _log_audit(
        db,
        actor_user_id=current_user.id,
        action="booking_accepted",
        entity_type="booking",
        entity_id=booking.id,
        details={
            "before": {"status": prev_status},
            "after": {
                "status": booking.status,
                "shipment_ids": [str(s.id) for s in shipments],
            },
        },
    )
    try:
        db.commit()
    except IntegrityError as exc:
        if idempotency_key and _is_idempotency_violation(exc):
            return _resolve_idempotency_race(
                db,
                user_id=current_user.id,
                scope=scope,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
            )
        db.rollback()
        raise _handle_integrity_error(exc) from exc
    db.refresh(booking)
    return _to_booking_response(booking)


def reject_booking(
    db: Session,
    current_user: User,
    booking_id: UUID,
    payload: RejectBookingRequest,
    *,
    idempotency_key: str | None = None,
) -> BookingResponse:
    repo = BookingRepository(db)
    request_hash = json.dumps(
        {"booking_id": str(booking_id), "action": "reject", "reason": payload.reason}, sort_keys=True
    )
    scope = f"booking_reject:{booking_id}"
    cached_id = _check_idempotency(
        db, user_id=current_user.id, scope=scope, idempotency_key=idempotency_key, request_hash=request_hash
    )
    if cached_id is not None:
        existing = repo.get_by_id(cached_id)
        if existing is not None:
            return _to_booking_response(existing)

    booking = repo.get_by_id(booking_id, for_update=True)
    if booking is None:
        raise AppError(code="BOOKING_NOT_FOUND", message="Booking not found.", status_code=404)
    _ensure_booking_transporter_or_admin(db, current_user, booking)

    if booking.status != BookingStatus.PENDING_ACCEPTANCE.value:
        raise AppError(
            code="INVALID_BOOKING_TRANSITION",
            message=f"Cannot reject booking from status '{booking.status}'.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    prev_status = booking.status
    booking.status = BookingStatus.REJECTED.value
    booking.rejected_at = datetime.now(UTC)
    booking.rejection_reason = payload.reason
    for snap in booking.shipment_snapshots:
        snap.is_active = False

    _save_idempotency(
        db,
        user_id=current_user.id,
        scope=scope,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        booking_id=booking.id,
        status_code=200,
    )
    biz_recipients = _resolve_business_recipients(db, _get_participating_business_ids(db, booking))
    _create_notifications(
        db,
        recipient_user_ids=biz_recipients,
        notification_type="booking_rejected",
        title="Booking Rejected by Transporter",
        message=f"Booking {booking.booking_code} was rejected. You may book another eligible transporter.",
        entity_type="booking",
        entity_id=booking.id,
    )
    _log_audit(
        db,
        actor_user_id=current_user.id,
        action="booking_rejected",
        entity_type="booking",
        entity_id=booking.id,
        details={
            "before": {"status": prev_status},
            "after": {"status": booking.status, "reason": payload.reason},
        },
    )
    try:
        db.commit()
    except IntegrityError as exc:
        if idempotency_key and _is_idempotency_violation(exc):
            return _resolve_idempotency_race(
                db,
                user_id=current_user.id,
                scope=scope,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
            )
        db.rollback()
        raise _handle_integrity_error(exc) from exc
    db.refresh(booking)
    return _to_booking_response(booking)


def assign_booking_resources(
    db: Session,
    current_user: User,
    booking_id: UUID,
    payload: AssignBookingResourcesRequest,
    *,
    idempotency_key: str | None = None,
) -> BookingResponse:
    repo = BookingRepository(db)
    request_hash = json.dumps(
        {
            "booking_id": str(booking_id),
            "vehicle_id": str(payload.vehicle_id),
            "driver_id": str(payload.driver_id) if payload.driver_id else None,
            "notes": payload.notes,
        },
        sort_keys=True,
    )
    scope = f"booking_assign:{booking_id}"
    cached_id = _check_idempotency(
        db, user_id=current_user.id, scope=scope, idempotency_key=idempotency_key, request_hash=request_hash
    )
    if cached_id is not None:
        existing = repo.get_by_id(cached_id)
        if existing is not None:
            return _to_booking_response(existing)

    # Consistent lock order: Booking -> Vehicle -> DriverProfile
    booking = repo.get_by_id(booking_id, for_update=True)
    if booking is None:
        raise AppError(code="BOOKING_NOT_FOUND", message="Booking not found.", status_code=404)
    _ensure_booking_transporter_or_admin(db, current_user, booking)

    if booking.status not in {BookingStatus.ACCEPTED.value, BookingStatus.ASSIGNED.value}:
        raise AppError(
            code="INVALID_BOOKING_TRANSITION",
            message=f"Cannot assign vehicle/driver when booking is '{booking.status}'.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    v_stmt = select(Vehicle).where(Vehicle.id == payload.vehicle_id)
    if _is_postgres(db):
        v_stmt = v_stmt.with_for_update()
    vehicle = db.scalars(v_stmt).one_or_none()
    if vehicle is None:
        raise AppError(code="VEHICLE_NOT_FOUND", message="Vehicle not found.", status_code=404)

    if vehicle.transporter_id != booking.transporter_id:
        raise AppError(
            code="TRANSPORTER_VEHICLE_MISMATCH",
            message="Vehicle does not belong to the booking's transporter.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    if not vehicle.is_active:
        raise AppError(code="VEHICLE_INACTIVE", message="Vehicle is inactive.", status_code=400)

    active_assignment = next(
        (a for a in booking.assignments if a.status == AssignmentStatus.ACTIVE.value),
        None,
    )
    same_vehicle_as_active = active_assignment is not None and active_assignment.vehicle_id == vehicle.id
    if not same_vehicle_as_active and vehicle.status != VehicleStatus.AVAILABLE.value:
        raise AppError(
            code="VEHICLE_ALREADY_ASSIGNED",
            message=f"Vehicle {vehicle.registration_number} is currently '{vehicle.status}'.",
            status_code=status.HTTP_409_CONFLICT,
        )

    shipments = _load_booking_shipments(db, booking, for_update=True)
    total_wt = sum(s.cargo.weight_kg for s in shipments)
    total_vol = sum(s.cargo.volume_m3 for s in shipments)
    if vehicle.available_weight_kg < total_wt or vehicle.max_weight_kg < total_wt:
        raise AppError(
            code="VEHICLE_WEIGHT_CAPACITY_EXCEEDED",
            message="Selected vehicle does not have sufficient weight capacity for booking cargo.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if vehicle.available_volume_m3 < total_vol or vehicle.max_volume_m3 < total_vol:
        raise AppError(
            code="VEHICLE_VOLUME_CAPACITY_EXCEEDED",
            message="Selected vehicle does not have sufficient volume capacity for booking cargo.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if any(s.cargo.requires_covered_body for s in shipments) and not vehicle.is_covered:
        raise AppError(
            code="COVERED_BODY_REQUIRED",
            message="Booking cargo requires a covered-body vehicle.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    driver: DriverProfile | None = None
    if payload.driver_id is not None:
        d_stmt = select(DriverProfile).where(DriverProfile.id == payload.driver_id)
        if _is_postgres(db):
            d_stmt = d_stmt.with_for_update()
        driver = db.scalars(d_stmt).one_or_none()
        if driver is None:
            raise AppError(code="DRIVER_NOT_FOUND", message="Driver profile not found.", status_code=404)
        if driver.transporter_id != booking.transporter_id:
            raise AppError(
                code="TRANSPORTER_DRIVER_MISMATCH",
                message="Driver does not belong to the booking's transporter.",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        driver_user = db.scalars(select(User).where(User.id == driver.user_id)).one()
        if not driver_user.is_active:
            raise AppError(code="DRIVER_INACTIVE", message="Selected driver account is inactive.", status_code=400)
        same_driver_as_active = active_assignment is not None and active_assignment.driver_id == driver.id
        if not same_driver_as_active and driver.status != DriverStatus.AVAILABLE.value:
            raise AppError(
                code="DRIVER_ALREADY_ASSIGNED",
                message=f"Driver is currently '{driver.status}'.",
                status_code=status.HTTP_409_CONFLICT,
            )

    now = datetime.now(UTC)
    prev_state = {
        "status": booking.status,
        "vehicle_id": str(active_assignment.vehicle_id) if active_assignment else None,
        "driver_id": str(active_assignment.driver_id) if active_assignment and active_assignment.driver_id else None,
    }
    prev_driver_user_id: UUID | None = None

    try:
        if active_assignment is not None:
            active_assignment.status = AssignmentStatus.REASSIGNED.value
            active_assignment.released_at = now
            prev_veh = db.scalars(select(Vehicle).where(Vehicle.id == active_assignment.vehicle_id)).one()
            prev_veh.status = VehicleStatus.AVAILABLE.value
            if active_assignment.driver_id is not None:
                prev_drv = db.scalars(
                    select(DriverProfile).where(DriverProfile.id == active_assignment.driver_id)
                ).one()
                prev_drv.status = DriverStatus.AVAILABLE.value
                prev_driver_user_id = prev_drv.user_id
            db.flush()

        new_assignment = VehicleAssignment(
            booking_id=booking.id,
            vehicle_id=vehicle.id,
            driver_id=driver.id if driver is not None else None,
            assigned_by_user_id=current_user.id,
            status=AssignmentStatus.ACTIVE.value,
            assigned_at=now,
            notes=payload.notes,
        )
        booking.assignments.append(new_assignment)
        vehicle.status = VehicleStatus.ASSIGNED.value
        if driver is not None:
            driver.status = DriverStatus.ASSIGNED.value
        booking.status = BookingStatus.ASSIGNED.value

        db.flush()

        _save_idempotency(
            db,
            user_id=current_user.id,
            scope=scope,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            booking_id=booking.id,
            status_code=200,
        )
        recipients = _resolve_business_recipients(db, {s.business_id for s in shipments})
        if driver is not None:
            recipients.add(driver.user_id)
        if prev_driver_user_id is not None and (driver is None or prev_driver_user_id != driver.user_id):
            _create_notifications(
                db,
                recipient_user_ids={prev_driver_user_id},
                notification_type="assignment_released",
                title="Booking Assignment Released",
                message=f"You have been released from booking {booking.booking_code} due to reassignment.",
                entity_type="booking",
                entity_id=booking.id,
            )
        _create_notifications(
            db,
            recipient_user_ids=recipients,
            notification_type="booking_reassigned" if active_assignment is not None else "booking_assigned",
            title="Vehicle & Driver Assigned" if active_assignment is None else "Vehicle & Driver Reassigned",
            message=f"Vehicle {vehicle.registration_number} assigned to booking {booking.booking_code}.",
            entity_type="booking",
            entity_id=booking.id,
        )
        _log_audit(
            db,
            actor_user_id=current_user.id,
            action="booking_reassigned" if active_assignment is not None else "booking_assigned",
            entity_type="booking",
            entity_id=booking.id,
            details={
                "before": prev_state,
                "after": {
                    "status": booking.status,
                    "vehicle_id": str(vehicle.id),
                    "driver_id": str(driver.id) if driver else None,
                },
            },
        )
        db.commit()
    except IntegrityError as exc:
        if idempotency_key and _is_idempotency_violation(exc):
            return _resolve_idempotency_race(
                db,
                user_id=current_user.id,
                scope=scope,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
            )
        db.rollback()
        raise _handle_integrity_error(exc) from exc

    db.refresh(booking)
    return _to_booking_response(booking)


def cancel_booking(
    db: Session,
    current_user: User,
    booking_id: UUID,
    payload: CancelBookingRequest,
    *,
    idempotency_key: str | None = None,
    _commit: bool = True,
    _allow_assigned_driver: bool = False,
) -> BookingResponse:
    repo = BookingRepository(db)
    request_hash = json.dumps(
        {"booking_id": str(booking_id), "action": "cancel", "reason": payload.reason}, sort_keys=True
    )
    scope = f"booking_cancel:{booking_id}"
    cached_id = _check_idempotency(
        db, user_id=current_user.id, scope=scope, idempotency_key=idempotency_key, request_hash=request_hash
    )
    if cached_id is not None:
        existing = repo.get_by_id(cached_id)
        if existing is not None:
            return _to_booking_response(existing)

    booking = repo.get_by_id(booking_id, for_update=True)
    if booking is None:
        raise AppError(code="BOOKING_NOT_FOUND", message="Booking not found.", status_code=404)

    # Participating business, assigned transporter, or admin can cancel
    if current_user.role == UserRole.TRANSPORTER.value:
        _ensure_booking_transporter_or_admin(db, current_user, booking)
    elif current_user.role == UserRole.BUSINESS.value:
        if booking.proposal_id is None:
            raise AppError(code="FORBIDDEN", message="Cannot cancel recovery booking.", status_code=403)
        proposal = PoolingRepository(db).get_by_id(booking.proposal_id)
        if proposal is None:
            raise AppError(code="PROPOSAL_NOT_FOUND", message="Proposal not found.", status_code=404)
        _ensure_proposal_access(db, proposal, current_user)
    elif current_user.role == UserRole.DRIVER.value and _allow_assigned_driver:
        drv = db.scalars(select(DriverProfile).where(DriverProfile.user_id == current_user.id)).one_or_none()
        has_active_drv = drv is not None and any(
            a.status == AssignmentStatus.ACTIVE.value and a.driver_id == drv.id for a in booking.assignments
        )
        if not has_active_drv:
            raise AppError(code="FORBIDDEN", message="Driver is not assigned to this booking.", status_code=403)
    elif current_user.role != UserRole.ADMIN.value:
        raise AppError(code="FORBIDDEN", message="Insufficient permissions to cancel booking.", status_code=403)

    if booking.status not in {
        BookingStatus.PENDING_ACCEPTANCE.value,
        BookingStatus.ACCEPTED.value,
        BookingStatus.ASSIGNED.value,
    }:
        raise AppError(
            code="INVALID_BOOKING_TRANSITION",
            message=f"Cannot cancel booking from status '{booking.status}'.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    now = datetime.now(UTC)
    prev_status = booking.status
    shipments = _load_booking_shipments(db, booking, for_update=True)
    shp_by_id = {s.id: s for s in shipments}

    # Restore exact previous status for shipments transitioned on acceptance
    for snap in booking.shipment_snapshots:
        snap.is_active = False
        if snap.previous_status is not None and snap.restored_at is None:
            shipment = shp_by_id[snap.shipment_id]
            if shipment.status != ShipmentStatus.BOOKED.value:
                raise AppError(
                    code="INVALID_SHIPMENT_STATE",
                    message=(
                        f"Shipment {shipment.reference_code} is in state '{shipment.status}' "
                        "and cannot be restored from booked."
                    ),
                    status_code=status.HTTP_409_CONFLICT,
                )
            shipment.status = snap.previous_status
            snap.restored_at = now
            db.add(
                ShipmentStatusHistory(
                    shipment_id=shipment.id,
                    previous_status=ShipmentStatus.BOOKED.value,
                    new_status=snap.previous_status,
                    changed_by_user_id=current_user.id,
                    remarks=f"Restored on cancellation of {booking.booking_code}.",
                )
            )

    # Release any active vehicle/driver assignment
    released_driver_user_id: UUID | None = None
    for assignment in booking.assignments:
        if assignment.status == AssignmentStatus.ACTIVE.value:
            assignment.status = AssignmentStatus.CANCELLED.value
            assignment.released_at = now
            veh = db.scalars(select(Vehicle).where(Vehicle.id == assignment.vehicle_id)).one()
            veh.status = VehicleStatus.AVAILABLE.value
            if assignment.driver_id is not None:
                drv = db.scalars(select(DriverProfile).where(DriverProfile.id == assignment.driver_id)).one()
                drv.status = DriverStatus.AVAILABLE.value
                released_driver_user_id = drv.user_id

    booking.status = BookingStatus.CANCELLED.value
    booking.cancelled_at = now
    booking.cancellation_reason = payload.reason

    _save_idempotency(
        db,
        user_id=current_user.id,
        scope=scope,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        booking_id=booking.id,
        status_code=200,
    )
    transporter = db.scalars(select(TransporterProfile).where(TransporterProfile.id == booking.transporter_id)).one()
    recipients = _resolve_business_recipients(db, {s.business_id for s in shipments})
    recipients.add(transporter.user_id)
    if released_driver_user_id is not None:
        recipients.add(released_driver_user_id)
    _create_notifications(
        db,
        recipient_user_ids=recipients,
        notification_type="booking_cancelled",
        title="Booking Cancelled",
        message=f"Booking {booking.booking_code} has been cancelled and assigned resources released.",
        entity_type="booking",
        entity_id=booking.id,
    )
    _log_audit(
        db,
        actor_user_id=current_user.id,
        action="booking_cancelled",
        entity_type="booking",
        entity_id=booking.id,
        details={
            "before": {"status": prev_status},
            "after": {"status": booking.status, "reason": payload.reason},
        },
    )
    if not _commit:
        db.flush()
        return _to_booking_response(booking)

    try:
        db.commit()
    except IntegrityError as exc:
        if idempotency_key and _is_idempotency_violation(exc):
            return _resolve_idempotency_race(
                db,
                user_id=current_user.id,
                scope=scope,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
            )
        db.rollback()
        raise _handle_integrity_error(exc) from exc
    db.refresh(booking)
    return _to_booking_response(booking)


def list_user_notifications(
    db: Session,
    current_user: User,
    *,
    unread_only: bool = False,
) -> list[NotificationResponse]:
    items = NotificationRepository(db).list_for_user(current_user.id, unread_only=unread_only)
    return [NotificationResponse.model_validate(item) for item in items]


def mark_notification_read(
    db: Session,
    current_user: User,
    notification_id: UUID,
) -> NotificationResponse:
    notif = NotificationRepository(db).get_for_user(notification_id, current_user.id)
    if notif is None:
        raise AppError(code="NOTIFICATION_NOT_FOUND", message="Notification not found.", status_code=404)
    if not notif.is_read:
        notif.is_read = True
        notif.read_at = datetime.now(UTC)
        db.commit()
        db.refresh(notif)
    return NotificationResponse.model_validate(notif)
