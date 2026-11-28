from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.logistics import Shipment, ShipmentStatusHistory


class ShipmentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, shipment_id: UUID) -> Shipment | None:
        return self.db.scalar(
            select(Shipment)
            .options(joinedload(Shipment.cargo))
            .where(Shipment.id == shipment_id)
        )

    def list_paginated(
        self,
        *,
        business_id: UUID | None = None,
        status: str | None = None,
        search: str | None = None,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Shipment], int]:
        stmt = select(Shipment).options(joinedload(Shipment.cargo))
        count_stmt = select(func.count(Shipment.id))

        if business_id is not None:
            stmt = stmt.where(Shipment.business_id == business_id)
            count_stmt = count_stmt.where(Shipment.business_id == business_id)
        if status is not None:
            stmt = stmt.where(Shipment.status == status)
            count_stmt = count_stmt.where(Shipment.status == status)
        if search:
            pattern = f"%{search.strip()}%"
            cond = or_(
                Shipment.reference_code.ilike(pattern),
                Shipment.title.ilike(pattern),
                Shipment.pickup_town.ilike(pattern),
                Shipment.drop_town.ilike(pattern),
            )
            stmt = stmt.where(cond)
            count_stmt = count_stmt.where(cond)

        sort_col = {
            "created_at": Shipment.created_at,
            "pickup_window_start": Shipment.pickup_window_start,
            "estimated_solo_cost_inr": Shipment.estimated_solo_cost_inr,
        }.get(sort_by, Shipment.created_at)

        order_expr = sort_col.asc() if sort_dir == "asc" else sort_col.desc()
        total = int(self.db.scalar(count_stmt) or 0)
        items = list(
            self.db.scalars(
                stmt.order_by(order_expr)
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
        )
        return items, total

    def list_history(self, shipment_id: UUID) -> list[ShipmentStatusHistory]:
        return list(
            self.db.scalars(
                select(ShipmentStatusHistory)
                .where(ShipmentStatusHistory.shipment_id == shipment_id)
                .order_by(ShipmentStatusHistory.created_at.asc())
            ).all()
        )
