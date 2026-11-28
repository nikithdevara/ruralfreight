from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.permissions import (
    get_current_driver_profile,
    get_current_transporter_profile,
    get_owned_business,
    require_roles,
)
from app.db.session import get_db
from app.models.profile import Business, DriverProfile, TransporterProfile
from app.models.user import User, UserRole
from app.schemas.profile import (
    BusinessProfileOut,
    BusinessProfileUpdate,
    DriverProfileOut,
    DriverProfileUpdate,
    TransporterProfileOut,
    TransporterProfileUpdate,
)

router = APIRouter(tags=["Profiles"])


@router.get("/businesses/me", response_model=BusinessProfileOut)
def get_my_business(
    current_user: User = Depends(require_roles(UserRole.BUSINESS)),
    db: Session = Depends(get_db),
) -> BusinessProfileOut:
    business = db.scalar(
        select(Business).where(Business.owner_user_id == current_user.id)
    )
    if business is None:
        raise AppError(
            code="PROFILE_NOT_FOUND",
            message="Business profile not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return BusinessProfileOut.model_validate(business)


@router.get("/businesses/{business_id}", response_model=BusinessProfileOut)
def get_business_by_id(
    business_id: UUID,
    current_user: User = Depends(require_roles(UserRole.BUSINESS, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> BusinessProfileOut:
    business = get_owned_business(business_id, current_user, db)
    return BusinessProfileOut.model_validate(business)


@router.patch("/businesses/{business_id}", response_model=BusinessProfileOut)
def update_business_profile(
    business_id: UUID,
    payload: BusinessProfileUpdate,
    current_user: User = Depends(require_roles(UserRole.BUSINESS, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> BusinessProfileOut:
    business = get_owned_business(business_id, current_user, db)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(business, field, value)
    db.commit()
    db.refresh(business)
    return BusinessProfileOut.model_validate(business)


@router.get("/transporters/me", response_model=TransporterProfileOut)
def get_my_transporter_profile(
    profile: TransporterProfile = Depends(get_current_transporter_profile),
) -> TransporterProfileOut:
    return TransporterProfileOut.model_validate(profile)


@router.patch("/transporters/me", response_model=TransporterProfileOut)
def update_my_transporter_profile(
    payload: TransporterProfileUpdate,
    profile: TransporterProfile = Depends(get_current_transporter_profile),
    db: Session = Depends(get_db),
) -> TransporterProfileOut:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return TransporterProfileOut.model_validate(profile)


@router.get("/drivers/me", response_model=DriverProfileOut)
def get_my_driver_profile(
    profile: DriverProfile = Depends(get_current_driver_profile),
) -> DriverProfileOut:
    return DriverProfileOut.model_validate(profile)


@router.patch("/drivers/me", response_model=DriverProfileOut)
def update_my_driver_profile(
    payload: DriverProfileUpdate,
    profile: DriverProfile = Depends(get_current_driver_profile),
    db: Session = Depends(get_db),
) -> DriverProfileOut:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return DriverProfileOut.model_validate(profile)
