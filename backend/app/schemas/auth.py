from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import EmailStr, Field

from app.schemas.common import CamelSchema

# Public self-registration strictly excludes admin
SelfRegisterRole = Literal["business", "transporter", "driver"]


class RegisterRequest(CamelSchema):
    account_type: SelfRegisterRole
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    phone: str = Field(min_length=10, max_length=32)
    password: str = Field(min_length=8, max_length=128)
    organization_or_vehicle: str = Field(min_length=2, max_length=200)
    town: str = Field(min_length=2, max_length=100)
    district: str = Field(default="Guntur", max_length=100)
    pincode: str = Field(default="522001", max_length=12)


class LoginRequest(CamelSchema):
    identifier: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=6, max_length=128)


class RefreshRequest(CamelSchema):
    refresh_token: str | None = None


class ChangePasswordRequest(CamelSchema):
    current_password: str = Field(min_length=6, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class ForgotPasswordRequest(CamelSchema):
    identifier: str = Field(min_length=3, max_length=255)


class ResetPasswordRequest(CamelSchema):
    token: str = Field(min_length=10)
    new_password: str = Field(min_length=8, max_length=128)


class UserOut(CamelSchema):
    id: UUID
    full_name: str
    email: EmailStr
    phone: str
    role: str
    is_active: bool
    verification_status: str
    created_at: datetime


class AuthTokenResponse(CamelSchema):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class MessageResponse(CamelSchema):
    message: str
    reset_token_preview: str | None = None
