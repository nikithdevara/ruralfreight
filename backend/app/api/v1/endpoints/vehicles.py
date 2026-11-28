from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.profile import TransporterProfile
from app.models.user import User, UserRole
from app.schemas.logistics import (
    PaginatedResponse,
    VehicleCreate,
    VehicleOut,
    VehicleStatusUpdate,
    VehicleUpdate,
)
from app.services.vehicle_service import (
    get_vehicle,
    list_vehicles,
    register_vehicle,
    transition_vehicle_status,
    update_vehicle,
)

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])


def _resolve_transporter_profile(db: Session, user: User) -> TransporterProfile | None:
    if user.role == UserRole.ADMIN.value:
        return None
    return db.scalar(
        select(TransporterProfile).where(TransporterProfile.user_id == user.id)
    )


@router.post("", response_model=VehicleOut, status_code=status.HTTP_201_CREATED)
def create_vehicle_endpoint(
    payload: VehicleCreate,
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER)),
    db: Session = Depends(get_db),
) -> VehicleOut:
    profile = _resolve_transporter_profile(db, current_user)
    assert profile is not None
    return register_vehicle(db, profile, payload)


@router.get("", response_model=PaginatedResponse[VehicleOut])
def list_vehicles_endpoint(
    status_filter: str | None = Query(default=None, alias="status"),
    base_town: str | None = Query(default=None, alias="baseTown"),
    is_active: bool | None = Query(default=None, alias="isActive"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize"),
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[VehicleOut]:
    profile = _resolve_transporter_profile(db, current_user)
    return list_vehicles(
        db,
        current_user=current_user,
        transporter_profile=profile,
        status_filter=status_filter,
        base_town=base_town,
        is_active=is_active,
        page=page,
        page_size=page_size,
    )


@router.get("/{vehicle_id}", response_model=VehicleOut)
def get_vehicle_endpoint(
    vehicle_id: UUID,
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> VehicleOut:
    profile = _resolve_transporter_profile(db, current_user)
    return get_vehicle(
        db, vehicle_id, current_user=current_user, transporter_profile=profile
    )


@router.patch("/{vehicle_id}", response_model=VehicleOut)
def update_vehicle_endpoint(
    vehicle_id: UUID,
    payload: VehicleUpdate,
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> VehicleOut:
    profile = _resolve_transporter_profile(db, current_user)
    return update_vehicle(
        db,
        vehicle_id,
        payload,
        current_user=current_user,
        transporter_profile=profile,
    )


@router.patch("/{vehicle_id}/status", response_model=VehicleOut)
def update_vehicle_status_endpoint(
    vehicle_id: UUID,
    payload: VehicleStatusUpdate,
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> VehicleOut:
    profile = _resolve_transporter_profile(db, current_user)
    return transition_vehicle_status(
        db,
        vehicle_id,
        payload,
        current_user=current_user,
        transporter_profile=profile,
    )
