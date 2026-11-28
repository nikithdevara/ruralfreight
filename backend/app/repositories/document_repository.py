from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document


class DocumentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, document_id: UUID) -> Document | None:
        return self.db.scalar(select(Document).where(Document.id == document_id))

    def list_for_user(
        self,
        *,
        owner_user_id: UUID | None = None,
        business_id: UUID | None = None,
        shipment_id: UUID | None = None,
    ) -> list[Document]:
        stmt = select(Document)
        if owner_user_id is not None:
            stmt = stmt.where(Document.owner_user_id == owner_user_id)
        if business_id is not None:
            stmt = stmt.where(Document.business_id == business_id)
        if shipment_id is not None:
            stmt = stmt.where(Document.shipment_id == shipment_id)
        return list(self.db.scalars(stmt.order_by(Document.created_at.desc())).all())
