from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import CamelSchema


class BusinessProfileOut(CamelSchema):
    id: UUID
    owner_user_id: UUID
    name: str
    gst_number: str | None
    category: str
    address_line: str
    town: str
    district: str
    state: str
    pincode: str
    latitude: float | None
    longitude: float | None
    verified: bool
    created_at: datetime


class BusinessProfileUpdate(CamelSchema):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    gst_number: str | None = Field(default=None, max_length=32)
    category: str | None = Field(default=None, max_length=64)
    address_line: str | None = Field(default=None, max_length=255)
    town: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    pincode: str | None = Field(default=None, max_length=12)
    latitude: float | None = None
    longitude: float | None = None


class TransporterProfileOut(CamelSchema):
    id: UUID
    user_id: UUID
    company_name: str
    permit_number: str | None
    base_town: str
    operating_regions: str
    is_available: bool
    verified: bool
    created_at: datetime


class TransporterProfileUpdate(CamelSchema):
    company_name: str | None = Field(default=None, min_length=2, max_length=200)
    permit_number: str | None = Field(default=None, max_length=64)
    base_town: str | None = Field(default=None, max_length=100)
    operating_regions: str | None = Field(default=None, max_length=255)
    is_available: bool | None = None


class DriverProfileOut(CamelSchema):
    id: UUID
    user_id: UUID
    transporter_id: UUID | None
    license_number: str
    home_town: str
    status: str
    created_at: datetime


class DriverProfileUpdate(CamelSchema):
    license_number: str | None = Field(default=None, min_length=4, max_length=64)
    home_town: str | None = Field(default=None, min_length=2, max_length=100)
    status: str | None = Field(default=None, max_length=32)
