import uuid

from sqlalchemy import BigInteger, Boolean, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class RoutePlan(Base, TimestampMixin):
    __tablename__ = "route_plans"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    proposal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pooling_proposals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    proposal_version: Mapped[int] = mapped_column(Integer, nullable=False)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    optimization_status: Mapped[str] = mapped_column(String(32), nullable=False)
    routing_provider_name: Mapped[str] = mapped_column(String(100), nullable=False)
    distance_source: Mapped[str] = mapped_column(String(64), nullable=False)
    is_approximate: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_valid: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    invalidation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    total_distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    total_duration_min: Mapped[int] = mapped_column(Integer, nullable=False)
    total_pooled_cost_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    allocation_method: Mapped[str] = mapped_column(String(32), default="hybrid", nullable=False)
    is_manual_override: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    solver_notes_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    stops: Mapped[list["RouteStop"]] = relationship(
        back_populates="route_plan",
        order_by="RouteStop.stop_sequence",
        cascade="all, delete-orphan",
    )
    cost_allocations: Mapped[list["CostAllocation"]] = relationship(
        back_populates="route_plan",
        cascade="all, delete-orphan",
    )


class RouteStop(Base, TimestampMixin):
    __tablename__ = "route_stops"
    __table_args__ = (
        UniqueConstraint("route_plan_id", "vehicle_id", "stop_sequence", name="uq_route_plan_vehicle_seq"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    route_plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("route_plans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("vehicles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    shipment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("shipments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    stop_sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    stop_type: Mapped[str] = mapped_column(String(16), nullable=False)
    location_name: Mapped[str] = mapped_column(String(255), nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    planned_arrival_min: Mapped[int] = mapped_column(Integer, nullable=False)
    planned_departure_min: Mapped[int] = mapped_column(Integer, nullable=False)
    service_duration_min: Mapped[int] = mapped_column(Integer, nullable=False)
    cumulative_load_kg: Mapped[float] = mapped_column(Float, nullable=False)
    cumulative_volume_m3: Mapped[float] = mapped_column(Float, nullable=False)
    time_window_start_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    time_window_end_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_constraint_valid: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    validation_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    route_plan: Mapped[RoutePlan] = relationship(back_populates="stops")


class CostAllocation(Base, TimestampMixin):
    __tablename__ = "cost_allocations"
    __table_args__ = (
        UniqueConstraint("route_plan_id", "business_id", name="uq_route_plan_business_allocation"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    route_plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("route_plans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    allocation_method: Mapped[str] = mapped_column(String(32), nullable=False)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    volume_m3: Mapped[float] = mapped_column(Float, nullable=False)
    distance_contribution_km: Mapped[float] = mapped_column(Float, nullable=False)
    share_ratio: Mapped[float] = mapped_column(Float, nullable=False)
    allocated_cost_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    is_estimate: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)

    route_plan: Mapped[RoutePlan] = relationship(back_populates="cost_allocations")
