import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class TripStatus(StrEnum):
    SCHEDULED = "scheduled"
    EN_ROUTE_TO_PICKUP = "en_route_to_pickup"
    IN_TRANSIT = "in_transit"
    INTERRUPTED = "interrupted"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TripStopStatus(StrEnum):
    PENDING = "pending"
    ARRIVED = "arrived"
    COMPLETED = "completed"


class TripStopShipmentStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    RESCHEDULED = "rescheduled"
    UNRECOVERABLE = "unrecoverable"


class PodVerificationStatus(StrEnum):
    SUBMITTED = "submitted"
    VERIFIED = "verified"
    REJECTED = "rejected"
    REVOKED = "revoked"


class TrackingSource(StrEnum):
    DRIVER_MANUAL = "driver_manual"
    SIMULATED = "simulated"
    GPS_PROVIDER = "gps_provider"


class ExceptionReasonCode(StrEnum):
    RECIPIENT_UNAVAILABLE = "recipient_unavailable"
    SHIPMENT_DAMAGED = "shipment_damaged"
    INCORRECT_DESTINATION = "incorrect_destination"
    VEHICLE_BREAKDOWN = "vehicle_breakdown"
    DRIVER_DELAY = "driver_delay"
    FAILED_PICKUP = "failed_pickup"
    FAILED_DELIVERY = "failed_delivery"
    POD_REJECTED = "pod_rejected"


class ExceptionStatus(StrEnum):
    OPEN = "open"
    RESCHEDULED = "rescheduled"
    RESOLVED = "resolved"


class RecoveryAction(StrEnum):
    RETURNED_TO_ORIGIN = "returned_to_origin"
    TRANSFERRED_TO_TRANSPORTER = "transferred_to_transporter"
    REASSIGNED_FOR_RETRY = "reassigned_for_retry"
    MARKED_LOST_OR_DAMAGED = "marked_lost_or_damaged"


class RecoveryRecordStatus(StrEnum):
    PENDING_ACCEPTANCE = "pending_acceptance"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    FINALIZED = "finalized"


class Trip(Base, TimestampMixin):
    __tablename__ = "trips"
    __table_args__ = (
        Index(
            "uq_active_trip_per_booking",
            "booking_id",
            unique=True,
            postgresql_where=text("status IN ('scheduled', 'en_route_to_pickup', 'in_transit', 'interrupted')"),
            sqlite_where=text("status IN ('scheduled', 'en_route_to_pickup', 'in_transit', 'interrupted')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    booking_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("bookings.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    route_plan_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("route_plans.id", ondelete="RESTRICT"), nullable=True
    )
    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("vehicles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    driver_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("driver_profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    transporter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("transporter_profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(32), default=TripStatus.SCHEDULED.value, index=True, nullable=False)
    pre_interruption_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    interrupted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    recovered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_location_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_tracking_source: Mapped[str | None] = mapped_column(String(32), nullable=True)

    stops: Mapped[list["TripStop"]] = relationship(
        back_populates="trip",
        order_by="TripStop.stop_sequence",
    )
    stop_shipments: Mapped[list["TripStopShipment"]] = relationship(back_populates="trip")
    tracking_events: Mapped[list["TrackingEvent"]] = relationship(
        back_populates="trip",
        order_by="TrackingEvent.recorded_at",
    )
    delivery_proofs: Mapped[list["DeliveryProof"]] = relationship(back_populates="trip")
    exceptions: Mapped[list["TripException"]] = relationship(back_populates="trip")


class TripStop(Base, TimestampMixin):
    __tablename__ = "trip_stops"
    __table_args__ = (UniqueConstraint("trip_id", "stop_sequence", name="uq_trip_stop_sequence"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trips.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    stop_sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    location_name: Mapped[str] = mapped_column(String(255), nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    planned_arrival_min: Mapped[int] = mapped_column(Integer, nullable=False)
    planned_departure_min: Mapped[int] = mapped_column(Integer, nullable=False)
    service_duration_min: Mapped[int] = mapped_column(Integer, nullable=False)
    time_window_start_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    time_window_end_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default=TripStopStatus.PENDING.value, index=True, nullable=False)
    arrived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    trip: Mapped[Trip] = relationship(back_populates="stops")
    stop_shipments: Mapped[list["TripStopShipment"]] = relationship(back_populates="trip_stop")


class TripStopShipment(Base, TimestampMixin):
    __tablename__ = "trip_stop_shipments"
    __table_args__ = (
        UniqueConstraint("trip_id", "route_stop_id", name="uq_trip_route_stop"),
        UniqueConstraint("trip_id", "shipment_id", "action_type", name="uq_trip_shipment_action"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trips.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    trip_stop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trip_stops.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    route_stop_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("route_stops.id", ondelete="RESTRICT"), nullable=True
    )
    shipment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("shipments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    action_type: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default=TripStopShipmentStatus.PENDING.value, index=True, nullable=False
    )
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    trip: Mapped[Trip] = relationship(back_populates="stop_shipments")
    trip_stop: Mapped[TripStop] = relationship(back_populates="stop_shipments")


class DeliveryProof(Base, TimestampMixin):
    __tablename__ = "delivery_proofs"
    __table_args__ = (
        UniqueConstraint("trip_stop_shipment_id", "revision_number", name="uq_pod_shipment_revision"),
        Index(
            "uq_latest_pod_per_shipment_stop",
            "trip_stop_shipment_id",
            unique=True,
            postgresql_where=text("is_latest = true"),
            sqlite_where=text("is_latest = 1"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trips.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    trip_stop_shipment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trip_stop_shipments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    shipment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("shipments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    revision_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_latest: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="RESTRICT"), nullable=True
    )
    recipient_name: Mapped[str] = mapped_column(String(150), nullable=False)
    recipient_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    otp_or_signature_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), default=PodVerificationStatus.SUBMITTED.value, index=True, nullable=False
    )
    submitted_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    revoked_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revocation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    trip: Mapped[Trip] = relationship(back_populates="delivery_proofs")


class TrackingEvent(Base, TimestampMixin):
    __tablename__ = "tracking_events"
    __table_args__ = (
        UniqueConstraint("trip_id", "event_type", "recorded_at", "source", name="uq_tracking_event_dedup"),
        Index("ix_tracking_events_trip_source_received", "trip_id", "source", "received_at"),
        Index("ix_tracking_events_trip_recorded", "trip_id", "recorded_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trips.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    trip_stop_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trip_stops.id", ondelete="RESTRICT"), nullable=True
    )
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(48), nullable=False)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    accuracy_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    speed_kmh: Mapped[float | None] = mapped_column(Float, nullable=True)
    heading_deg: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    is_live_gps: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    trip: Mapped[Trip] = relationship(back_populates="tracking_events")


class TripException(Base, TimestampMixin):
    __tablename__ = "trip_exceptions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trips.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    trip_stop_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trip_stops.id", ondelete="RESTRICT"), nullable=True
    )
    trip_stop_shipment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trip_stop_shipments.id", ondelete="RESTRICT"), nullable=True
    )
    shipment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("shipments.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    reason_code: Mapped[str] = mapped_column(String(48), nullable=False)
    severity: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default=ExceptionStatus.OPEN.value, index=True, nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="RESTRICT"), nullable=True
    )
    reported_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resolved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_action: Mapped[str | None] = mapped_column(String(48), nullable=True)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    trip: Mapped[Trip] = relationship(back_populates="exceptions")


class ShipmentCustodyRecovery(Base, TimestampMixin):
    __tablename__ = "shipment_custody_recoveries"
    __table_args__ = (
        UniqueConstraint("trip_id", "shipment_id", "attempt_number", name="uq_trip_shipment_recovery_attempt"),
        Index(
            "uq_pending_recovery_per_trip_shipment",
            "trip_id",
            "shipment_id",
            unique=True,
            postgresql_where=text("recovery_status = 'pending_acceptance'"),
            sqlite_where=text("recovery_status = 'pending_acceptance'"),
        ),
        Index(
            "uq_finalized_recovery_per_trip_shipment",
            "trip_id",
            "shipment_id",
            unique=True,
            postgresql_where=text("recovery_status IN ('accepted', 'finalized')"),
            sqlite_where=text("recovery_status IN ('accepted', 'finalized')"),
        ),
        Index(
            "uq_unclaimed_transfer_per_shipment",
            "shipment_id",
            unique=True,
            postgresql_where=text(
                "recovery_action = 'transferred_to_transporter' "
                "AND recovery_status IN ('pending_acceptance', 'accepted') "
                "AND claimed_by_booking_id IS NULL"
            ),
            sqlite_where=text(
                "recovery_action = 'transferred_to_transporter' "
                "AND recovery_status IN ('pending_acceptance', 'accepted') "
                "AND claimed_by_booking_id IS NULL"
            ),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trips.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    shipment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("shipments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    attempt_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    exception_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trip_exceptions.id", ondelete="RESTRICT"), nullable=True
    )
    recovery_action: Mapped[str] = mapped_column(String(48), nullable=False)
    recovery_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    previous_shipment_status: Mapped[str] = mapped_column(String(32), nullable=False)
    resulting_shipment_status: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    receiving_transporter_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("transporter_profiles.id", ondelete="RESTRICT"), nullable=True
    )
    receiving_party_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    handover_accepted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    handover_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    handover_rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    claimed_by_booking_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("bookings.id", ondelete="RESTRICT"), nullable=True
    )
    evidence_document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="RESTRICT"), nullable=True
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    reconciled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
