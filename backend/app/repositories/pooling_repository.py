from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.pooling import (
    IdempotencyRecord,
    PoolingProposal,
    PoolingProposalShipment,
    ProposalStatus,
)

ACTIVE_PROPOSAL_STATUSES = {
    ProposalStatus.FORMING.value,
    ProposalStatus.PROPOSED.value,
    ProposalStatus.APPROVED.value,
}


class PoolingRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(
        self, proposal_id: UUID, *, for_update: bool = False
    ) -> PoolingProposal | None:
        stmt = (
            select(PoolingProposal)
            .options(
                joinedload(PoolingProposal.shipments),
                joinedload(PoolingProposal.approvals),
            )
            .where(PoolingProposal.id == proposal_id)
        )
        if for_update:
            stmt = stmt.with_for_update(of=PoolingProposal)
        return self.db.scalars(stmt).unique().one_or_none()

    def shipment_in_active_proposal(
        self, shipment_id: UUID, *, exclude_proposal_id: UUID | None = None
    ) -> bool:
        stmt = (
            select(PoolingProposalShipment.id)
            .join(PoolingProposal, PoolingProposal.id == PoolingProposalShipment.proposal_id)
            .where(
                PoolingProposalShipment.shipment_id == shipment_id,
                PoolingProposal.status.in_(ACTIVE_PROPOSAL_STATUSES),
            )
        )
        if exclude_proposal_id is not None:
            stmt = stmt.where(PoolingProposal.id != exclude_proposal_id)
        return self.db.scalar(stmt) is not None

    def list_for_business(self, business_id: UUID) -> list[PoolingProposal]:
        stmt = (
            select(PoolingProposal)
            .join(
                PoolingProposalShipment,
                PoolingProposalShipment.proposal_id == PoolingProposal.id,
            )
            .options(
                joinedload(PoolingProposal.shipments),
                joinedload(PoolingProposal.approvals),
            )
            .where(PoolingProposalShipment.business_id == business_id)
            .distinct()
            .order_by(PoolingProposal.created_at.desc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def list_all(self) -> list[PoolingProposal]:
        stmt = (
            select(PoolingProposal)
            .options(
                joinedload(PoolingProposal.shipments),
                joinedload(PoolingProposal.approvals),
            )
            .order_by(PoolingProposal.created_at.desc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def get_idempotency_record(
        self, *, actor_user_id: UUID, endpoint: str, key: str
    ) -> IdempotencyRecord | None:
        return self.db.scalar(
            select(IdempotencyRecord).where(
                IdempotencyRecord.actor_user_id == actor_user_id,
                IdempotencyRecord.endpoint == endpoint,
                IdempotencyRecord.idempotency_key == key,
            )
        )
