from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.engines.cost_allocation.allocator import AllocationMethod


class OptimizeRouteRequest(BaseModel):
    proposal_id: UUID
    vehicle_ids: list[UUID] | None = None
    allocation_method: AllocationMethod = AllocationMethod.HYBRID
    estimated_total_cost_inr: float | None = Field(default=None, ge=0)
    total_pooled_cost_paise: int | None = Field(default=None, ge=0)
    max_route_duration_min: int = Field(default=720, ge=60, le=2880)
    time_limit_seconds: int = Field(default=5, ge=1, le=30)


class ReorderStopsRequest(BaseModel):
    stop_ids: list[UUID] = Field(min_length=2)
    vehicle_id: UUID | None = None


class UpdateStopRequest(BaseModel):
    planned_arrival_min: int | None = Field(default=None, ge=0)
    planned_departure_min: int | None = Field(default=None, ge=0)
    service_duration_min: int | None = Field(default=None, ge=1, le=480)


class AllocateCostsRequest(BaseModel):
    allocation_method: AllocationMethod = AllocationMethod.HYBRID
    estimated_total_cost_inr: float | None = Field(default=None, ge=0)
    total_pooled_cost_paise: int | None = Field(default=None, ge=0)


class RouteStopResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    vehicle_id: UUID
    shipment_id: UUID
    stop_sequence: int
    stop_type: str
    location_name: str
    lat: float
    lng: float
    planned_arrival_min: int
    planned_departure_min: int
    service_duration_min: int
    cumulative_load_kg: float
    cumulative_volume_m3: float
    time_window_start_min: int | None
    time_window_end_min: int | None
    is_constraint_valid: bool
    validation_note: str | None


class CostAllocationResponse(BaseModel):
    id: UUID
    business_id: UUID
    allocation_method: str
    weight_kg: float
    volume_m3: float
    distance_contribution_km: float
    share_ratio: float
    allocated_cost_paise: int
    allocated_cost_inr: float
    is_estimate: bool
    explanation: str


class RoutePlanResponse(BaseModel):
    id: UUID
    proposal_id: UUID
    proposal_version: int
    optimization_status: str
    routing_provider_name: str
    distance_source: str
    is_approximate: bool
    is_valid: bool
    invalidation_reason: str | None
    total_distance_km: float
    total_duration_min: int
    total_pooled_cost_paise: int
    estimated_total_cost_inr: float
    allocation_method: str
    is_manual_override: bool
    solver_notes: list[str]
    stops: list[RouteStopResponse]
    cost_allocations: list[CostAllocationResponse]
    created_at: datetime
    updated_at: datetime
