from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.logistics import Vehicle


class VehicleRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, vehicle_id: UUID) -> Vehicle | None:
        return self.db.scalar(select(Vehicle).where(Vehicle.id == vehicle_id))

    def get_by_registration(self, registration_number: str) -> Vehicle | None:
        return self.db.scalar(
            select(Vehicle).where(Vehicle.registration_number == registration_number)
        )

    def list_paginated(
        self,
        *,
        transporter_id: UUID | None = None,
        status: str | None = None,
        base_town: str | None = None,
        is_active: bool | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Vehicle], int]:
        stmt = select(Vehicle)
        count_stmt = select(func.count(Vehicle.id))

        if transporter_id is not None:
            stmt = stmt.where(Vehicle.transporter_id == transporter_id)
            count_stmt = count_stmt.where(Vehicle.transporter_id == transporter_id)
        if status is not None:
            stmt = stmt.where(Vehicle.status == status)
            count_stmt = count_stmt.where(Vehicle.status == status)
        if base_town is not None:
            stmt = stmt.where(Vehicle.base_town.ilike(f"%{base_town}%"))
            count_stmt = count_stmt.where(Vehicle.base_town.ilike(f"%{base_town}%"))
        if is_active is not None:
            stmt = stmt.where(Vehicle.is_active == is_active)
            count_stmt = count_stmt.where(Vehicle.is_active == is_active)

        total = int(self.db.scalar(count_stmt) or 0)
        items = list(
            self.db.scalars(
                stmt.order_by(Vehicle.created_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
        )
        return items, total
