from fastapi import APIRouter, Cookie, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.permissions import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthTokenResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserOut,
)
from app.services.auth_service import (
    change_user_password,
    login_user,
    register_user,
    request_password_reset,
    reset_user_password,
    revoke_refresh_token,
    rotate_refresh_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=refresh_token,
        httponly=True,
        samesite="lax",
        secure=settings.effective_cookie_secure,
        max_age=settings.refresh_token_expire_days * 86400,
        path="/api/v1/auth",
    )


def _verify_cookie_csrf_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin:
        settings = get_settings()
        if origin not in settings.cors_origins:
            raise AppError(
                code="CSRF_ORIGIN_MISMATCH",
                message="Cross-origin cookie request rejected.",
                status_code=status.HTTP_403_FORBIDDEN,
            )


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    result = register_user(db, payload)
    _set_refresh_cookie(response, result.refresh_token)
    return result


@router.post("/login", response_model=AuthTokenResponse)
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    result = login_user(db, payload)
    _set_refresh_cookie(response, result.refresh_token)
    return result


@router.post("/refresh", response_model=AuthTokenResponse)
def refresh_tokens(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    rf_refresh_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    body_token = payload.refresh_token if payload else None
    if not body_token and rf_refresh_token:
        _verify_cookie_csrf_origin(request)
    raw_token = body_token or rf_refresh_token
    if not raw_token:
        raise AppError(
            code="MISSING_REFRESH_TOKEN",
            message="Refresh token is required.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    result = rotate_refresh_token(db, raw_token)
    _set_refresh_cookie(response, result.refresh_token)
    return result


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    rf_refresh_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
) -> MessageResponse:
    settings = get_settings()
    body_token = payload.refresh_token if payload else None
    if not body_token and rf_refresh_token:
        _verify_cookie_csrf_origin(request)
    raw_token = body_token or rf_refresh_token
    revoke_refresh_token(db, raw_token)
    response.delete_cookie(key=settings.refresh_cookie_name, path="/api/v1/auth")
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    return change_user_password(db, current_user, payload)


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    settings = get_settings()
    return request_password_reset(
        db,
        payload,
        include_dev_preview=settings.app_env != "production",
    )


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    return reset_user_password(db, payload)
