from uuid import UUID

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.logistics import Vehicle, VehicleStatus
from app.models.profile import TransporterProfile
from app.models.user import User, UserRole
from app.repositories.vehicle_repository import VehicleRepository
from app.schemas.logistics import (
    PaginatedResponse,
    VehicleCreate,
    VehicleOut,
    VehicleStatusUpdate,
    VehicleUpdate,
)

ALLOWED_VEHICLE_TRANSITIONS: dict[str, set[str]] = {
    VehicleStatus.AVAILABLE.value: {
        VehicleStatus.ASSIGNED.value,
        VehicleStatus.MAINTENANCE.value,
        VehicleStatus.OFFLINE.value,
    },
    VehicleStatus.ASSIGNED.value: {
        VehicleStatus.AVAILABLE.value,
        VehicleStatus.IN_TRANSIT.value,
        VehicleStatus.MAINTENANCE.value,
    },
    VehicleStatus.IN_TRANSIT.value: {
        VehicleStatus.AVAILABLE.value,
        VehicleStatus.MAINTENANCE.value,
    },
    VehicleStatus.MAINTENANCE.value: {
        VehicleStatus.AVAILABLE.value,
        VehicleStatus.OFFLINE.value,
    },
    VehicleStatus.OFFLINE.value: {
        VehicleStatus.AVAILABLE.value,
        VehicleStatus.MAINTENANCE.value,
    },
}


def _ensure_vehicle_access(
    vehicle: Vehicle,
    current_user: User,
    transporter_profile: TransporterProfile | None,
) -> None:
    if current_user.role == UserRole.ADMIN.value:
        return
    if transporter_profile is None or vehicle.transporter_id != transporter_profile.id:
        raise AppError(
            code="FORBIDDEN",
            message="You do not own this vehicle.",
            status_code=status.HTTP_403_FORBIDDEN,
        )


def register_vehicle(
    db: Session,
    transporter_profile: TransporterProfile,
    payload: VehicleCreate,
) -> VehicleOut:
    repo = VehicleRepository(db)
    if repo.get_by_registration(payload.registration_number) is not None:
        raise AppError(
            code="DUPLICATE_VEHICLE_REGISTRATION",
            message="A vehicle with this registration number already exists.",
            status_code=status.HTTP_409_CONFLICT,
        )

    vehicle = Vehicle(
        transporter_id=transporter_profile.id,
        registration_number=payload.registration_number,
        model_name=payload.model_name,
        vehicle_type=payload.vehicle_type,
        max_weight_kg=payload.max_weight_kg,
        max_volume_m3=payload.max_volume_m3,
        available_weight_kg=(
            payload.available_weight_kg
            if payload.available_weight_kg is not None
            else payload.max_weight_kg
        ),
        available_volume_m3=(
            payload.available_volume_m3
            if payload.available_volume_m3 is not None
            else payload.max_volume_m3
        ),
        deck_length_ft=payload.deck_length_ft,
        deck_width_ft=payload.deck_width_ft,
        is_covered=payload.is_covered,
        base_town=payload.base_town,
        latitude=payload.latitude,
        longitude=payload.longitude,
    )
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return VehicleOut.model_validate(vehicle)


def list_vehicles(
    db: Session,
    *,
    current_user: User,
    transporter_profile: TransporterProfile | None,
    status_filter: str | None = None,
    base_town: str | None = None,
    is_active: bool | None = None,
    page: int = 1,
    page_size: int = 20,
) -> PaginatedResponse[VehicleOut]:
    repo = VehicleRepository(db)
    scoped_transporter_id = (
        None if current_user.role == UserRole.ADMIN.value else transporter_profile.id  # type: ignore[union-attr]
    )
    items, total = repo.list_paginated(
        transporter_id=scoped_transporter_id,
        status=status_filter,
        base_town=base_town,
        is_active=is_active,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[VehicleOut.model_validate(v) for v in items],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_vehicle(
    db: Session,
    vehicle_id: UUID,
    *,
    current_user: User,
    transporter_profile: TransporterProfile | None,
) -> VehicleOut:
    vehicle = VehicleRepository(db).get_by_id(vehicle_id)
    if vehicle is None:
        raise AppError(
            code="NOT_FOUND",
            message="Vehicle not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _ensure_vehicle_access(vehicle, current_user, transporter_profile)
    return VehicleOut.model_validate(vehicle)


def update_vehicle(
    db: Session,
    vehicle_id: UUID,
    payload: VehicleUpdate,
    *,
    current_user: User,
    transporter_profile: TransporterProfile | None,
) -> VehicleOut:
    vehicle = VehicleRepository(db).get_by_id(vehicle_id)
    if vehicle is None:
        raise AppError(
            code="NOT_FOUND",
            message="Vehicle not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _ensure_vehicle_access(vehicle, current_user, transporter_profile)

    updates = payload.model_dump(exclude_unset=True)
    next_max_wt = updates.get("max_weight_kg", vehicle.max_weight_kg)
    next_avail_wt = updates.get("available_weight_kg", vehicle.available_weight_kg)
    next_max_vol = updates.get("max_volume_m3", vehicle.max_volume_m3)
    next_avail_vol = updates.get("available_volume_m3", vehicle.available_volume_m3)

    if next_avail_wt > next_max_wt or next_avail_vol > next_max_vol:
        raise AppError(
            code="INVALID_CAPACITY",
            message="Available capacity cannot exceed maximum vehicle capacity.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    for field, value in updates.items():
        setattr(vehicle, field, value)
    if updates.get("is_active") is False:
        vehicle.status = VehicleStatus.OFFLINE.value
    db.commit()
    db.refresh(vehicle)
    return VehicleOut.model_validate(vehicle)


def transition_vehicle_status(
    db: Session,
    vehicle_id: UUID,
    payload: VehicleStatusUpdate,
    *,
    current_user: User,
    transporter_profile: TransporterProfile | None,
) -> VehicleOut:
    vehicle = VehicleRepository(db).get_by_id(vehicle_id)
    if vehicle is None:
        raise AppError(
            code="NOT_FOUND",
            message="Vehicle not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _ensure_vehicle_access(vehicle, current_user, transporter_profile)

    if not vehicle.is_active and payload.status == VehicleStatus.AVAILABLE.value:
        raise AppError(
            code="VEHICLE_INACTIVE",
            message="Inactive vehicles cannot be marked as available.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    if payload.status != vehicle.status:
        allowed = ALLOWED_VEHICLE_TRANSITIONS.get(vehicle.status, set())
        if payload.status not in allowed:
            raise AppError(
                code="INVALID_VEHICLE_TRANSITION",
                message=f"Cannot transition vehicle from '{vehicle.status}' to '{payload.status}'.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        vehicle.status = payload.status
        db.commit()
        db.refresh(vehicle)

    return VehicleOut.model_validate(vehicle)
