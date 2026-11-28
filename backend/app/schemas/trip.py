from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CreateTripRequest(BaseModel):
    booking_id: UUID


class CancelTripRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class CompleteStopRequest(BaseModel):
    recipient_name: str | None = Field(default=None, max_length=150)
    recipient_phone: str | None = Field(default=None, max_length=32)
    otp_or_signature_ref: str | None = Field(default=None, max_length=64)
    notes: str | None = Field(default=None, max_length=500)


class ReportStopIssueRequest(BaseModel):
    reason_code: str = Field(default="stop_delay", max_length=48)
    severity: str = Field(default="medium", max_length=24)
    notes: str = Field(min_length=2, max_length=500)


class RecordTrackingRequest(BaseModel):
    lat: float = Field(ge=-90.0, le=90.0)
    lng: float = Field(ge=-180.0, le=180.0)
    recorded_at: datetime | None = None
    accuracy_m: float | None = Field(default=None, ge=0.0)
    speed_kmh: float | None = Field(default=None, ge=0.0)
    heading_deg: float | None = Field(default=None, ge=0.0, le=360.0)
    notes: str | None = Field(default=None, max_length=500)


class TripStopShipmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    trip_stop_id: UUID
    route_stop_id: UUID | None
    shipment_id: UUID
    action_type: str
    status: str
    retry_count: int
    completed_at: datetime | None
    notes: str | None


class TripStopOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    stop_sequence: int
    location_name: str
    lat: float
    lng: float
    planned_arrival_min: int
    planned_departure_min: int
    service_duration_min: int
    time_window_start_min: int | None
    time_window_end_min: int | None
    status: str
    arrived_at: datetime | None
    completed_at: datetime | None
    notes: str | None
    stop_shipments: list[TripStopShipmentOut]


class TrackingEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    trip_id: UUID
    trip_stop_id: UUID | None
    recorded_by_user_id: UUID
    event_type: str
    lat: float | None
    lng: float | None
    accuracy_m: float | None
    speed_kmh: float | None
    heading_deg: float | None
    source: str
    is_live_gps: bool
    recorded_at: datetime
    received_at: datetime
    notes: str | None


class TripResponse(BaseModel):
    id: UUID
    trip_code: str
    booking_id: UUID
    route_plan_id: UUID | None
    vehicle_id: UUID
    driver_id: UUID
    transporter_id: UUID
    status: str
    pre_interruption_status: str | None
    scheduled_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    interrupted_at: datetime | None
    recovered_at: datetime | None
    cancellation_reason: str | None
    current_lat: float | None
    current_lng: float | None
    last_location_at: datetime | None
    last_tracking_source: str | None
    stops: list[TripStopOut]
    tracking_events: list[TrackingEventOut]
    created_at: datetime
    updated_at: datetime
