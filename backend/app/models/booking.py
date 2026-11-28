import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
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


class BookingStatus(StrEnum):
    PENDING_ACCEPTANCE = "pending_acceptance"
    ACCEPTED = "accepted"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    INTERRUPTED = "interrupted"
    COMPLETED = "completed"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class AssignmentStatus(StrEnum):
    ACTIVE = "active"
    REASSIGNED = "reassigned"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class DriverStatus(StrEnum):
    AVAILABLE = "available"
    ASSIGNED = "assigned"
    IN_TRANSIT = "in_transit"
    OFFLINE = "offline"


class Booking(Base, TimestampMixin):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("booking_type IN ('pooled', 'recovery')", name="ck_booking_type_valid"),
        CheckConstraint(
            "(booking_type = 'pooled' AND proposal_id IS NOT NULL AND route_plan_id IS NOT NULL "
            "AND source_recovery_id IS NULL) OR "
            "(booking_type = 'recovery' AND proposal_id IS NULL AND route_plan_id IS NULL "
            "AND source_recovery_id IS NOT NULL)",
            name="ck_booking_type_refs",
        ),
        Index(
            "uq_active_booking_per_proposal",
            "proposal_id",
            unique=True,
            postgresql_where=text(
                "proposal_id IS NOT NULL AND status IN "
                "('pending_acceptance', 'accepted', 'assigned', 'in_progress', 'interrupted')"
            ),
            sqlite_where=text(
                "proposal_id IS NOT NULL AND status IN "
                "('pending_acceptance', 'accepted', 'assigned', 'in_progress', 'interrupted')"
            ),
        ),
        Index(
            "uq_recovery_booking_per_source",
            "source_recovery_id",
            unique=True,
            postgresql_where=text("source_recovery_id IS NOT NULL"),
            sqlite_where=text("source_recovery_id IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    booking_code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    booking_type: Mapped[str] = mapped_column(String(24), default="pooled", nullable=False)
    proposal_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pooling_proposals.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    proposal_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    route_plan_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("route_plans.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    source_recovery_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "shipment_custody_recoveries.id",
            ondelete="RESTRICT",
            use_alter=True,
            name="fk_bookings_source_recovery_id_shipment_custody_recoveries",
        ),
        nullable=True,
        index=True,
    )
    transporter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("transporter_profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(32), default=BookingStatus.PENDING_ACCEPTANCE.value, index=True, nullable=False
    )
    total_pooled_cost_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    shipment_snapshots: Mapped[list["BookingShipment"]] = relationship(
        back_populates="booking",
        cascade="all, delete-orphan",
    )
    assignments: Mapped[list["VehicleAssignment"]] = relationship(
        back_populates="booking",
        order_by="VehicleAssignment.created_at",
        cascade="all, delete-orphan",
    )


class BookingShipment(Base, TimestampMixin):
    __tablename__ = "booking_shipments"
    __table_args__ = (
        UniqueConstraint("booking_id", "shipment_id", name="uq_booking_shipment"),
        Index(
            "uq_active_booking_per_shipment",
            "shipment_id",
            unique=True,
            postgresql_where=text("is_active = true"),
            sqlite_where=text("is_active = 1"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    booking_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    shipment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("shipments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status_at_acceptance: Mapped[str | None] = mapped_column(String(32), nullable=True)
    restored_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    booking: Mapped[Booking] = relationship(back_populates="shipment_snapshots")


class VehicleAssignment(Base, TimestampMixin):
    __tablename__ = "vehicle_assignments"
    __table_args__ = (
        Index(
            "uq_active_vehicle_assignment",
            "vehicle_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
            sqlite_where=text("status = 'active'"),
        ),
        Index(
            "uq_active_driver_assignment",
            "driver_id",
            unique=True,
            postgresql_where=text("status = 'active' AND driver_id IS NOT NULL"),
            sqlite_where=text("status = 'active' AND driver_id IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    booking_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("vehicles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    driver_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("driver_profiles.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), default=AssignmentStatus.ACTIVE.value, index=True, nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    booking: Mapped[Booking] = relationship(back_populates="assignments")


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    notification_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
