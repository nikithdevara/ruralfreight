from uuid import UUID

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.orm import Session

from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.pooling import ApprovalDecision
from app.models.user import User, UserRole
from app.schemas.pooling import (
    AddShipmentToProposalRequest,
    ApprovalDecisionRequest,
    AssignVehicleToProposalRequest,
    PoolingProposalCreate,
    PoolingProposalOut,
)
from app.services.pooling_service import (
    add_shipment_to_proposal,
    assign_vehicle_to_proposal,
    create_pooling_proposal,
    decide_proposal,
    get_pooling_proposal,
    list_pooling_proposals,
    remove_shipment_from_proposal,
)

router = APIRouter(prefix="/pooling", tags=["Pooling"])


@router.post("", response_model=PoolingProposalOut, status_code=status.HTTP_201_CREATED)
def create_proposal_endpoint(
    payload: PoolingProposalCreate,
    current_user: User = Depends(require_roles(UserRole.BUSINESS, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> PoolingProposalOut:
    return create_pooling_proposal(db, current_user, payload)


@router.get("", response_model=list[PoolingProposalOut])
def list_proposals_endpoint(
    current_user: User = Depends(
        require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
) -> list[PoolingProposalOut]:
    return list_pooling_proposals(db, current_user)


@router.get("/{proposal_id}", response_model=PoolingProposalOut)
def get_proposal_endpoint(
    proposal_id: UUID,
    current_user: User = Depends(
        require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
) -> PoolingProposalOut:
    return get_pooling_proposal(db, proposal_id, current_user)


@router.post("/{proposal_id}/shipments", response_model=PoolingProposalOut)
def add_shipment_endpoint(
    proposal_id: UUID,
    payload: AddShipmentToProposalRequest,
    current_user: User = Depends(require_roles(UserRole.BUSINESS, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> PoolingProposalOut:
    return add_shipment_to_proposal(
        db,
        proposal_id=proposal_id,
        shipment_id=payload.shipment_id,
        current_user=current_user,
    )


@router.delete(
    "/{proposal_id}/shipments/{shipment_id}",
    response_model=PoolingProposalOut,
)
def remove_shipment_endpoint(
    proposal_id: UUID,
    shipment_id: UUID,
    current_user: User = Depends(require_roles(UserRole.BUSINESS, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> PoolingProposalOut:
    return remove_shipment_from_proposal(
        db,
        proposal_id=proposal_id,
        shipment_id=shipment_id,
        current_user=current_user,
    )


@router.patch("/{proposal_id}/vehicle", response_model=PoolingProposalOut)
def assign_vehicle_endpoint(
    proposal_id: UUID,
    payload: AssignVehicleToProposalRequest,
    current_user: User = Depends(
        require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
) -> PoolingProposalOut:
    return assign_vehicle_to_proposal(
        db,
        proposal_id=proposal_id,
        vehicle_id=payload.vehicle_id,
        current_user=current_user,
    )


@router.post("/{proposal_id}/approve", response_model=PoolingProposalOut)
def approve_proposal_endpoint(
    proposal_id: UUID,
    payload: ApprovalDecisionRequest | None = None,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(require_roles(UserRole.BUSINESS)),
    db: Session = Depends(get_db),
) -> PoolingProposalOut:
    return decide_proposal(
        db,
        proposal_id=proposal_id,
        decision=ApprovalDecision.APPROVED,
        payload=payload or ApprovalDecisionRequest(),
        current_user=current_user,
        idempotency_key=idempotency_key,
    )


@router.post("/{proposal_id}/reject", response_model=PoolingProposalOut)
def reject_proposal_endpoint(
    proposal_id: UUID,
    payload: ApprovalDecisionRequest | None = None,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(require_roles(UserRole.BUSINESS)),
    db: Session = Depends(get_db),
) -> PoolingProposalOut:
    return decide_proposal(
        db,
        proposal_id=proposal_id,
        decision=ApprovalDecision.REJECTED,
        payload=payload or ApprovalDecisionRequest(),
        current_user=current_user,
        idempotency_key=idempotency_key,
    )
