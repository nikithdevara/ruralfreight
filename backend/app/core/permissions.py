from collections.abc import Callable
from uuid import UUID

import jwt
from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.profile import Business, BusinessMember, DriverProfile, TransporterProfile
from app.models.user import User, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise AppError(
            code="UNAUTHORIZED",
            message="Authentication credentials were not provided.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        payload = decode_token(credentials.credentials)
    except jwt.ExpiredSignatureError as exc:
        raise AppError(
            code="TOKEN_EXPIRED",
            message="Access token has expired.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc
    except jwt.PyJWTError as exc:
        raise AppError(
            code="INVALID_TOKEN",
            message="Invalid authentication token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    if payload.get("type") != "access" or not payload.get("sub"):
        raise AppError(
            code="INVALID_TOKEN_TYPE",
            message="Expected an access token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    user = db.scalar(select(User).where(User.id == UUID(str(payload["sub"]))))
    if user is None or not user.is_active:
        raise AppError(
            code="INACTIVE_USER",
            message="User account is inactive or not found.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return user


def require_roles(*allowed_roles: UserRole) -> Callable[[User], User]:
    allowed = {r.value for r in allowed_roles}

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise AppError(
                code="FORBIDDEN",
                message="You do not have permission to access this resource.",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        return current_user

    return dependency


def get_owned_business(
    business_id: UUID,
    current_user: User,
    db: Session,
) -> Business:
    business = db.scalar(select(Business).where(Business.id == business_id))
    if business is None:
        raise AppError(
            code="NOT_FOUND",
            message="Business profile not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if current_user.role == UserRole.ADMIN.value:
        return business
    if business.owner_user_id == current_user.id:
        return business
    member = db.scalar(
        select(BusinessMember).where(
            BusinessMember.business_id == business.id,
            BusinessMember.user_id == current_user.id,
        )
    )
    if member is None:
        raise AppError(
            code="FORBIDDEN",
            message="You do not have access to this business.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return business


def get_current_transporter_profile(
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER)),
    db: Session = Depends(get_db),
) -> TransporterProfile:
    profile = db.scalar(
        select(TransporterProfile).where(TransporterProfile.user_id == current_user.id)
    )
    if profile is None:
        raise AppError(
            code="PROFILE_NOT_FOUND",
            message="Transporter profile not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return profile


def get_current_driver_profile(
    current_user: User = Depends(require_roles(UserRole.DRIVER)),
    db: Session = Depends(get_db),
) -> DriverProfile:
    profile = db.scalar(
        select(DriverProfile).where(DriverProfile.user_id == current_user.id)
    )
    if profile is None:
        raise AppError(
            code="PROFILE_NOT_FOUND",
            message="Driver profile not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return profile
