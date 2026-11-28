import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class VehicleStatus(StrEnum):
    AVAILABLE = "available"
    ASSIGNED = "assigned"
    IN_TRANSIT = "in_transit"
    MAINTENANCE = "maintenance"
    OFFLINE = "offline"


class ShipmentStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    POOLED = "pooled"
    BOOKED = "booked"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    RETURNED = "returned"
    CANCELLED = "cancelled"


class Vehicle(TimestampMixin, Base):
    __tablename__ = "vehicles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    transporter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transporter_profiles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    registration_number: Mapped[str] = mapped_column(
        String(32), unique=True, index=True, nullable=False
    )
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    vehicle_type: Mapped[str] = mapped_column(String(48), nullable=False)
    max_weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    max_volume_m3: Mapped[float] = mapped_column(Float, nullable=False)
    available_weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    available_volume_m3: Mapped[float] = mapped_column(Float, nullable=False)
    deck_length_ft: Mapped[float] = mapped_column(Float, nullable=False)
    deck_width_ft: Mapped[float] = mapped_column(Float, nullable=False)
    is_covered: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    base_town: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), default=VehicleStatus.AVAILABLE.value, index=True, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Shipment(TimestampMixin, Base):
    __tablename__ = "shipments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    reference_code: Mapped[str] = mapped_column(
        String(40), unique=True, index=True, nullable=False
    )
    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("businesses.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    pickup_label: Mapped[str] = mapped_column(String(150), nullable=False)
    pickup_address: Mapped[str] = mapped_column(String(255), nullable=False)
    pickup_town: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    pickup_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    pickup_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    drop_label: Mapped[str] = mapped_column(String(150), nullable=False)
    drop_address: Mapped[str] = mapped_column(String(255), nullable=False)
    drop_town: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    drop_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    drop_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    pickup_window_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    pickup_window_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    delivery_deadline: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    priority: Mapped[str] = mapped_column(String(24), default="normal", nullable=False)
    estimated_solo_cost_inr: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default=ShipmentStatus.DRAFT.value, index=True, nullable=False
    )

    cargo: Mapped["ShipmentCargo"] = relationship(
        back_populates="shipment", uselist=False, cascade="all, delete-orphan"
    )
    status_history: Mapped[list["ShipmentStatusHistory"]] = relationship(
        back_populates="shipment",
        order_by="ShipmentStatusHistory.created_at",
        cascade="all, delete-orphan",
    )


class ShipmentCargo(TimestampMixin, Base):
    __tablename__ = "shipment_cargos"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    shipment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("shipments.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    description: Mapped[str] = mapped_column(String(300), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    volume_m3: Mapped[float] = mapped_column(Float, nullable=False)
    length_cm: Mapped[float] = mapped_column(Float, nullable=False)
    width_cm: Mapped[float] = mapped_column(Float, nullable=False)
    height_cm: Mapped[float] = mapped_column(Float, nullable=False)
    package_count: Mapped[int] = mapped_column(Integer, nullable=False)
    package_unit: Mapped[str] = mapped_column(String(24), nullable=False)
    is_stackable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    requires_covered_body: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    handling_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    shipment: Mapped["Shipment"] = relationship(back_populates="cargo")


class ShipmentStatusHistory(Base):
    __tablename__ = "shipment_status_history"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    shipment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("shipments.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    remarks: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    shipment: Mapped["Shipment"] = relationship(back_populates="status_history")
