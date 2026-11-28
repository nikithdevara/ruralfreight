from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CreateBookingRequest(BaseModel):
    proposal_id: UUID
    route_plan_id: UUID
    transporter_id: UUID


class RejectBookingRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class CancelBookingRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class AssignBookingResourcesRequest(BaseModel):
    vehicle_id: UUID
    driver_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=500)


class BookingShipmentSnapshotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    shipment_id: UUID
    previous_status: str | None
    status_at_acceptance: str | None
    restored_at: datetime | None


class VehicleAssignmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    booking_id: UUID
    vehicle_id: UUID
    driver_id: UUID | None
    assigned_by_user_id: UUID
    status: str
    assigned_at: datetime
    released_at: datetime | None
    notes: str | None


class BookingResponse(BaseModel):
    id: UUID
    booking_code: str
    proposal_id: UUID | None
    proposal_version: int
    route_plan_id: UUID | None
    transporter_id: UUID
    created_by_user_id: UUID
    status: str
    total_pooled_cost_paise: int
    estimated_total_cost_inr: float
    accepted_at: datetime | None
    rejected_at: datetime | None
    rejection_reason: str | None
    cancelled_at: datetime | None
    cancellation_reason: str | None
    shipment_snapshots: list[BookingShipmentSnapshotOut]
    assignments: list[VehicleAssignmentOut]
    created_at: datetime
    updated_at: datetime


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    notification_type: str
    title: str
    message: str
    entity_type: str
    entity_id: str
    is_read: bool
    read_at: datetime | None
    created_at: datetime
