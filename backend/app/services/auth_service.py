import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import status
from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.profile import Business, BusinessMember, DriverProfile, TransporterProfile
from app.models.user import (
    PasswordResetToken,
    RefreshToken,
    User,
    UserRole,
    UserRoleAssignment,
)
from app.schemas.auth import (
    AuthTokenResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResetPasswordRequest,
    UserOut,
)


def _issue_session_tokens(db: Session, user: User, family_id: uuid.UUID) -> tuple[str, str]:
    access_token = create_access_token(user_id=user.id, role=user.role)
    raw_refresh, expires_at = create_refresh_token(user_id=user.id, family_id=family_id)
    rt_record = RefreshToken(
        user_id=user.id,
        token_family_id=family_id,
        token_hash=hash_token(raw_refresh),
        expires_at=expires_at,
    )
    db.add(rt_record)
    return access_token, raw_refresh


def register_user(db: Session, payload: RegisterRequest) -> AuthTokenResponse:
    existing = db.scalar(
        select(User).where(or_(User.email == payload.email, User.phone == payload.phone))
    )
    if existing is not None:
        raise AppError(
            code="ACCOUNT_EXISTS",
            message="An account with this email or phone number already exists.",
            status_code=status.HTTP_409_CONFLICT,
        )

    user = User(
        full_name=payload.full_name,
        email=str(payload.email).lower(),
        phone=payload.phone.strip(),
        password_hash=hash_password(payload.password),
        role=payload.account_type,
        is_active=True,
    )
    db.add(user)
    db.flush()

    db.add(UserRoleAssignment(user_id=user.id, role=user.role))

    if payload.account_type == UserRole.BUSINESS.value:
        biz = Business(
            owner_user_id=user.id,
            name=payload.organization_or_vehicle,
            address_line=f"{payload.town} Market Road",
            town=payload.town,
            district=payload.district,
            pincode=payload.pincode,
        )
        db.add(biz)
        db.flush()
        db.add(BusinessMember(business_id=biz.id, user_id=user.id, member_role="owner"))
    elif payload.account_type == UserRole.TRANSPORTER.value:
        db.add(
            TransporterProfile(
                user_id=user.id,
                company_name=payload.organization_or_vehicle,
                base_town=payload.town,
            )
        )
    elif payload.account_type == UserRole.DRIVER.value:
        db.add(
            DriverProfile(
                user_id=user.id,
                license_number=payload.organization_or_vehicle,
                home_town=payload.town,
            )
        )

    access_token, raw_refresh = _issue_session_tokens(db, user, uuid.uuid4())
    db.commit()
    db.refresh(user)

    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        user=UserOut.model_validate(user),
    )


def login_user(db: Session, payload: LoginRequest) -> AuthTokenResponse:
    ident = payload.identifier.strip().lower()
    user = db.scalar(select(User).where(or_(User.email == ident, User.phone == payload.identifier.strip())))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise AppError(
            code="INVALID_CREDENTIALS",
            message="Invalid email/phone or password.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    if not user.is_active:
        raise AppError(
            code="INACTIVE_USER",
            message="This account has been deactivated.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    access_token, raw_refresh = _issue_session_tokens(db, user, uuid.uuid4())
    db.commit()

    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        user=UserOut.model_validate(user),
    )


def rotate_refresh_token(db: Session, raw_refresh_token: str) -> AuthTokenResponse:
    try:
        decoded = decode_token(raw_refresh_token)
    except jwt.PyJWTError as exc:
        raise AppError(
            code="INVALID_REFRESH_TOKEN",
            message="Refresh token is invalid or expired.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    if decoded.get("type") != "refresh":
        raise AppError(
            code="INVALID_TOKEN_TYPE",
            message="Expected a refresh token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    token_hash = hash_token(raw_refresh_token)
    stored = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if stored is None:
        raise AppError(
            code="INVALID_REFRESH_TOKEN",
            message="Refresh token was not recognized.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    now = datetime.now(UTC)

    # Refresh token reuse detection: revoke entire token family immediately
    if stored.revoked_at is not None:
        db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.token_family_id == stored.token_family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        db.commit()
        raise AppError(
            code="REFRESH_TOKEN_REUSE_DETECTED",
            message="Refresh token reuse detected. Session family revoked.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    expires_at = stored.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at < now:
        stored.revoked_at = now
        db.commit()
        raise AppError(
            code="REFRESH_TOKEN_EXPIRED",
            message="Refresh token has expired.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    # Atomic conditional revocation prevents concurrent double-rotation
    revoke_result = db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.id == stored.id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    if revoke_result.rowcount != 1:  # type: ignore[attr-defined]
        db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.token_family_id == stored.token_family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        db.commit()
        raise AppError(
            code="REFRESH_TOKEN_REUSE_DETECTED",
            message="Concurrent refresh reuse detected. Session family revoked.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    user = db.scalar(select(User).where(User.id == stored.user_id))
    if user is None or not user.is_active:
        raise AppError(
            code="INACTIVE_USER",
            message="User account is inactive.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    access_token, new_raw_refresh = _issue_session_tokens(db, user, stored.token_family_id)
    db.flush()
    new_record = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(new_raw_refresh))
    )
    stored.replaced_by_token_id = new_record.id if new_record else None
    db.commit()

    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=new_raw_refresh,
        user=UserOut.model_validate(user),
    )


def revoke_refresh_token(db: Session, raw_refresh_token: str | None) -> None:
    if not raw_refresh_token:
        return
    stored = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_refresh_token))
    )
    if stored is None:
        return
    now = datetime.now(UTC)
    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.token_family_id == stored.token_family_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    db.commit()


def change_user_password(
    db: Session, user: User, payload: ChangePasswordRequest
) -> MessageResponse:
    if not verify_password(payload.current_password, user.password_hash):
        raise AppError(
            code="INVALID_PASSWORD",
            message="Current password is incorrect.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    user.password_hash = hash_password(payload.new_password)
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    db.commit()
    return MessageResponse(message="Password updated and active sessions revoked.")


def request_password_reset(
    db: Session, payload: ForgotPasswordRequest, *, include_dev_preview: bool = False
) -> MessageResponse:
    ident = payload.identifier.strip().lower()
    user = db.scalar(
        select(User).where(or_(User.email == ident, User.phone == payload.identifier.strip()))
    )
    raw_token: str | None = None
    if user is not None:
        raw_token = secrets.token_urlsafe(32)
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=datetime.now(UTC) + timedelta(minutes=30),
            )
        )
        db.commit()

    return MessageResponse(
        message="If an account matches that identifier, reset instructions have been issued.",
        reset_token_preview=raw_token if include_dev_preview else None,
    )


def reset_user_password(db: Session, payload: ResetPasswordRequest) -> MessageResponse:
    record = db.scalar(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == hash_token(payload.token)
        )
    )
    now = datetime.now(UTC)
    if record is None or record.used_at is not None:
        raise AppError(
            code="INVALID_RESET_TOKEN",
            message="Password reset token is invalid or already used.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    exp = record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=UTC)
    if exp < now:
        raise AppError(
            code="EXPIRED_RESET_TOKEN",
            message="Password reset token has expired.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    user = db.scalar(select(User).where(User.id == record.user_id))
    if user is None:
        raise AppError(
            code="NOT_FOUND",
            message="User not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    user.password_hash = hash_password(payload.new_password)
    record.used_at = now
    db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    db.commit()
    return MessageResponse(message="Password has been reset successfully.")
