from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import CamelSchema


class ConstraintCheckOut(CamelSchema):
    name: str
    passed: bool
    is_hard: bool
    detail: str


class CompatibilityMatchOut(CamelSchema):
    shipment_id: UUID
    reference_code: str
    pickup_town: str
    drop_town: str
    cargo_category: str
    weight_kg: float
    volume_m3: float
    is_feasible: bool
    score: int
    category: str
    pickup_proximity_km: float | None
    delivery_proximity_km: float | None
    distance_source: str
    scoring_note: str
    checks: list[ConstraintCheckOut]
    compatibility_reasons: list[str]
    rejection_reasons: list[str]


class PoolingProposalCreate(CamelSchema):
    corridor_name: str = Field(min_length=3, max_length=200)
    shipment_ids: list[UUID] = Field(min_length=1, max_length=20)
    vehicle_id: UUID | None = None
    expires_in_hours: int = Field(default=24, ge=1, le=168)


class AddShipmentToProposalRequest(CamelSchema):
    shipment_id: UUID


class AssignVehicleToProposalRequest(CamelSchema):
    vehicle_id: UUID


class ApprovalDecisionRequest(CamelSchema):
    expected_version: int | None = Field(default=None, ge=1)
    remarks: str | None = Field(default=None, max_length=255)


class ProposalMemberShipmentOut(CamelSchema):
    shipment_id: UUID
    business_id: UUID
    added_in_version: int


class ProposalApprovalOut(CamelSchema):
    id: UUID
    proposal_version: int
    business_id: UUID
    actor_user_id: UUID
    decision: str
    remarks: str | None
    is_valid: bool
    created_at: datetime


class PoolingProposalOut(CamelSchema):
    id: UUID
    code: str
    corridor_name: str
    vehicle_id: UUID | None
    version: int
    status: str
    total_weight_kg: float
    total_volume_m3: float
    expires_at: datetime
    shipments: list[ProposalMemberShipmentOut]
    approvals: list[ProposalApprovalOut]
    created_at: datetime
