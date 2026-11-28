import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from app.schemas.common import CamelSchema

REG_PATTERN = re.compile(r"^[A-Z0-9-]{6,20}$")


class PaginatedResponse[T](CamelSchema):
    items: list[T]
    total: int
    page: int
    page_size: int


class VehicleCreate(CamelSchema):
    registration_number: str = Field(min_length=6, max_length=32)
    model_name: str = Field(min_length=2, max_length=120)
    vehicle_type: Literal[
        "mini_truck_1t",
        "pickup_1_5t",
        "lcv_3t",
        "icv_5t",
        "closed_van_2t",
    ]
    max_weight_kg: float = Field(gt=0, le=50000)
    max_volume_m3: float = Field(gt=0, le=200)
    available_weight_kg: float | None = Field(default=None, ge=0)
    available_volume_m3: float | None = Field(default=None, ge=0)
    deck_length_ft: float = Field(gt=0, le=60)
    deck_width_ft: float = Field(gt=0, le=15)
    is_covered: bool = True
    base_town: str = Field(min_length=2, max_length=100)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("registration_number")
    @classmethod
    def normalize_registration(cls, value: str) -> str:
        cleaned = value.strip().upper().replace(" ", "")
        if not REG_PATTERN.match(cleaned):
            raise ValueError(
                "Registration number must be 6-20 alphanumeric/hyphen characters."
            )
        return cleaned

    @model_validator(mode="after")
    def validate_available_capacity(self) -> "VehicleCreate":
        if (
            self.available_weight_kg is not None
            and self.available_weight_kg > self.max_weight_kg
        ):
            raise ValueError("availableWeightKg cannot exceed maxWeightKg.")
        if (
            self.available_volume_m3 is not None
            and self.available_volume_m3 > self.max_volume_m3
        ):
            raise ValueError("availableVolumeM3 cannot exceed maxVolumeM3.")
        return self


class VehicleUpdate(CamelSchema):
    model_name: str | None = Field(default=None, min_length=2, max_length=120)
    max_weight_kg: float | None = Field(default=None, gt=0, le=50000)
    max_volume_m3: float | None = Field(default=None, gt=0, le=200)
    available_weight_kg: float | None = Field(default=None, ge=0)
    available_volume_m3: float | None = Field(default=None, ge=0)
    is_covered: bool | None = None
    base_town: str | None = Field(default=None, min_length=2, max_length=100)
    is_active: bool | None = None


class VehicleStatusUpdate(CamelSchema):
    status: Literal["available", "assigned", "in_transit", "maintenance", "offline"]


class VehicleOut(CamelSchema):
    id: UUID
    transporter_id: UUID
    registration_number: str
    model_name: str
    vehicle_type: str
    max_weight_kg: float
    max_volume_m3: float
    available_weight_kg: float
    available_volume_m3: float
    deck_length_ft: float
    deck_width_ft: float
    is_covered: bool
    base_town: str
    latitude: float | None
    longitude: float | None
    status: str
    is_active: bool
    created_at: datetime


class ShipmentCargoInput(CamelSchema):
    description: str = Field(min_length=3, max_length=300)
    category: Literal[
        "agri_produce",
        "packaged_goods",
        "textile_bales",
        "farm_inputs",
        "perishable",
    ]
    weight_kg: float = Field(gt=0, le=30000)
    length_cm: float = Field(gt=0, le=2000)
    width_cm: float = Field(gt=0, le=500)
    height_cm: float = Field(gt=0, le=500)
    package_count: int = Field(ge=1, le=10000)
    package_unit: Literal["bags", "crates", "cartons", "bales", "pallets"]
    is_stackable: bool = True
    requires_covered_body: bool = True
    handling_notes: str | None = Field(default=None, max_length=500)


class ShipmentCargoOut(ShipmentCargoInput):
    id: UUID
    volume_m3: float


class ShipmentCreate(CamelSchema):
    title: str = Field(min_length=3, max_length=200)
    pickup_label: str = Field(min_length=2, max_length=150)
    pickup_address: str = Field(min_length=5, max_length=255)
    pickup_town: str = Field(min_length=2, max_length=100)
    pickup_lat: float | None = Field(default=None, ge=-90, le=90)
    pickup_lng: float | None = Field(default=None, ge=-180, le=180)
    drop_label: str = Field(min_length=2, max_length=150)
    drop_address: str = Field(min_length=5, max_length=255)
    drop_town: str = Field(min_length=2, max_length=100)
    drop_lat: float | None = Field(default=None, ge=-90, le=90)
    drop_lng: float | None = Field(default=None, ge=-180, le=180)
    pickup_window_start: datetime
    pickup_window_end: datetime
    delivery_deadline: datetime
    priority: Literal["low", "normal", "urgent"] = "normal"
    submit_immediately: bool = True
    cargo: ShipmentCargoInput

    @model_validator(mode="after")
    def validate_windows(self) -> "ShipmentCreate":
        if self.pickup_window_end <= self.pickup_window_start:
            raise ValueError("pickupWindowEnd must be after pickupWindowStart.")
        if self.delivery_deadline < self.pickup_window_start:
            raise ValueError("deliveryDeadline cannot precede pickupWindowStart.")
        return self


class ShipmentUpdate(CamelSchema):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    pickup_address: str | None = Field(default=None, min_length=5, max_length=255)
    drop_address: str | None = Field(default=None, min_length=5, max_length=255)
    priority: Literal["low", "normal", "urgent"] | None = None
    status: Literal["draft", "submitted"] | None = None


class ShipmentCancelRequest(CamelSchema):
    remarks: str | None = Field(default=None, max_length=255)


class ShipmentStatusHistoryOut(CamelSchema):
    id: UUID
    shipment_id: UUID
    previous_status: str | None
    new_status: str
    changed_by_user_id: UUID
    remarks: str | None
    created_at: datetime


class ShipmentOut(CamelSchema):
    id: UUID
    reference_code: str
    business_id: UUID
    title: str
    pickup_label: str
    pickup_address: str
    pickup_town: str
    pickup_lat: float | None
    pickup_lng: float | None
    drop_label: str
    drop_address: str
    drop_town: str
    drop_lat: float | None
    drop_lng: float | None
    pickup_window_start: datetime
    pickup_window_end: datetime
    delivery_deadline: datetime
    priority: str
    estimated_solo_cost_inr: float
    status: str
    cargo: ShipmentCargoOut
    created_at: datetime


class DocumentOut(CamelSchema):
    id: UUID
    owner_user_id: UUID
    business_id: UUID | None
    shipment_id: UUID | None
    category: str
    original_filename: str
    content_type: str
    size_bytes: int
    sha256_checksum: str
    created_at: datetime
