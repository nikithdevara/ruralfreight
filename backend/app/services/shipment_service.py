import secrets
from uuid import UUID

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.permissions import get_owned_business
from app.models.logistics import (
    Shipment,
    ShipmentCargo,
    ShipmentStatus,
    ShipmentStatusHistory,
)
from app.models.profile import Business
from app.models.user import User, UserRole
from app.repositories.shipment_repository import ShipmentRepository
from app.schemas.logistics import (
    PaginatedResponse,
    ShipmentCancelRequest,
    ShipmentCreate,
    ShipmentOut,
    ShipmentStatusHistoryOut,
    ShipmentUpdate,
)

ALLOWED_SHIPMENT_TRANSITIONS: dict[str, set[str]] = {
    ShipmentStatus.DRAFT.value: {
        ShipmentStatus.SUBMITTED.value,
        ShipmentStatus.CANCELLED.value,
    },
    ShipmentStatus.SUBMITTED.value: {
        ShipmentStatus.CANCELLED.value,
    },
    ShipmentStatus.CANCELLED.value: set(),
}


def _estimate_solo_cost_inr(weight_kg: float, priority: str) -> float:
    base_fee = 850.0
    per_kg = 3.2
    multiplier = 1.2 if priority == "urgent" else 1.0
    return round((base_fee + weight_kg * per_kg) * multiplier, 2)


def _get_user_primary_business(db: Session, user: User) -> Business:
    business = db.scalar(select(Business).where(Business.owner_user_id == user.id))
    if business is None:
        raise AppError(
            code="BUSINESS_PROFILE_REQUIRED",
            message="A business profile is required to manage shipments.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    return business


def create_shipment(
    db: Session,
    current_user: User,
    payload: ShipmentCreate,
) -> ShipmentOut:
    business = _get_user_primary_business(db, current_user)
    c = payload.cargo
    volume_m3 = round((c.length_cm * c.width_cm * c.height_cm) / 1_000_000.0, 3)
    ref_code = f"RF-{payload.pickup_town[:3].upper()}-{secrets.token_hex(3).upper()}"
    initial_status = (
        ShipmentStatus.SUBMITTED.value
        if payload.submit_immediately
        else ShipmentStatus.DRAFT.value
    )

    shipment = Shipment(
        reference_code=ref_code,
        business_id=business.id,
        title=payload.title,
        pickup_label=payload.pickup_label,
        pickup_address=payload.pickup_address,
        pickup_town=payload.pickup_town,
        pickup_lat=payload.pickup_lat,
        pickup_lng=payload.pickup_lng,
        drop_label=payload.drop_label,
        drop_address=payload.drop_address,
        drop_town=payload.drop_town,
        drop_lat=payload.drop_lat,
        drop_lng=payload.drop_lng,
        pickup_window_start=payload.pickup_window_start,
        pickup_window_end=payload.pickup_window_end,
        delivery_deadline=payload.delivery_deadline,
        priority=payload.priority,
        estimated_solo_cost_inr=_estimate_solo_cost_inr(c.weight_kg, payload.priority),
        status=initial_status,
    )
    db.add(shipment)
    db.flush()

    db.add(
        ShipmentCargo(
            shipment_id=shipment.id,
            description=c.description,
            category=c.category,
            weight_kg=c.weight_kg,
            volume_m3=volume_m3,
            length_cm=c.length_cm,
            width_cm=c.width_cm,
            height_cm=c.height_cm,
            package_count=c.package_count,
            package_unit=c.package_unit,
            is_stackable=c.is_stackable,
            requires_covered_body=c.requires_covered_body,
            handling_notes=c.handling_notes,
        )
    )
    db.add(
        ShipmentStatusHistory(
            shipment_id=shipment.id,
            previous_status=None,
            new_status=initial_status,
            changed_by_user_id=current_user.id,
            remarks="Shipment created",
        )
    )
    db.commit()
    loaded = ShipmentRepository(db).get_by_id(shipment.id)
    assert loaded is not None
    return ShipmentOut.model_validate(loaded)


def list_shipments(
    db: Session,
    current_user: User,
    *,
    status_filter: str | None = None,
    search: str | None = None,
    sort_by: str = "created_at",
    sort_dir: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> PaginatedResponse[ShipmentOut]:
    business_id = (
        None
        if current_user.role == UserRole.ADMIN.value
        else _get_user_primary_business(db, current_user).id
    )
    items, total = ShipmentRepository(db).list_paginated(
        business_id=business_id,
        status=status_filter,
        search=search,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[ShipmentOut.model_validate(s) for s in items],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_shipment(
    db: Session,
    shipment_id: UUID,
    current_user: User,
) -> ShipmentOut:
    shipment = ShipmentRepository(db).get_by_id(shipment_id)
    if shipment is None:
        raise AppError(
            code="NOT_FOUND",
            message="Shipment not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    get_owned_business(shipment.business_id, current_user, db)
    return ShipmentOut.model_validate(shipment)


def update_shipment(
    db: Session,
    shipment_id: UUID,
    current_user: User,
    payload: ShipmentUpdate,
) -> ShipmentOut:
    repo = ShipmentRepository(db)
    shipment = repo.get_by_id(shipment_id)
    if shipment is None:
        raise AppError(
            code="NOT_FOUND",
            message="Shipment not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    get_owned_business(shipment.business_id, current_user, db)

    if shipment.status == ShipmentStatus.CANCELLED.value:
        raise AppError(
            code="SHIPMENT_IMMUTABLE",
            message="Cancelled shipments cannot be modified.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    updates = payload.model_dump(exclude_unset=True)
    next_status = updates.pop("status", None)
    for field, value in updates.items():
        setattr(shipment, field, value)

    if next_status and next_status != shipment.status:
        allowed = ALLOWED_SHIPMENT_TRANSITIONS.get(shipment.status, set())
        if next_status not in allowed:
            raise AppError(
                code="INVALID_SHIPMENT_TRANSITION",
                message=f"Cannot transition shipment from '{shipment.status}' to '{next_status}'.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        prev = shipment.status
        shipment.status = next_status
        db.add(
            ShipmentStatusHistory(
                shipment_id=shipment.id,
                previous_status=prev,
                new_status=next_status,
                changed_by_user_id=current_user.id,
                remarks="Status updated via shipment edit",
            )
        )

    db.commit()
    loaded = repo.get_by_id(shipment.id)
    assert loaded is not None
    return ShipmentOut.model_validate(loaded)


def cancel_shipment(
    db: Session,
    shipment_id: UUID,
    current_user: User,
    payload: ShipmentCancelRequest,
) -> ShipmentOut:
    repo = ShipmentRepository(db)
    shipment = repo.get_by_id(shipment_id)
    if shipment is None:
        raise AppError(
            code="NOT_FOUND",
            message="Shipment not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    get_owned_business(shipment.business_id, current_user, db)

    allowed = ALLOWED_SHIPMENT_TRANSITIONS.get(shipment.status, set())
    if ShipmentStatus.CANCELLED.value not in allowed:
        raise AppError(
            code="INVALID_SHIPMENT_TRANSITION",
            message=f"Shipment in status '{shipment.status}' cannot be cancelled.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    prev = shipment.status
    shipment.status = ShipmentStatus.CANCELLED.value
    db.add(
        ShipmentStatusHistory(
            shipment_id=shipment.id,
            previous_status=prev,
            new_status=ShipmentStatus.CANCELLED.value,
            changed_by_user_id=current_user.id,
            remarks=payload.remarks or "Cancelled by shipper",
        )
    )
    db.commit()
    loaded = repo.get_by_id(shipment.id)
    assert loaded is not None
    return ShipmentOut.model_validate(loaded)


def get_shipment_history(
    db: Session,
    shipment_id: UUID,
    current_user: User,
) -> list[ShipmentStatusHistoryOut]:
    repo = ShipmentRepository(db)
    shipment = repo.get_by_id(shipment_id)
    if shipment is None:
        raise AppError(
            code="NOT_FOUND",
            message="Shipment not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    get_owned_business(shipment.business_id, current_user, db)
    rows = repo.list_history(shipment_id)
    return [ShipmentStatusHistoryOut.model_validate(r) for r in rows]
