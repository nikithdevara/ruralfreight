from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.trip import TrackingEvent, Trip, TripStop


class TripRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _is_postgres(self) -> bool:
        return self.db.get_bind().dialect.name == "postgresql"

    def get_by_id(self, trip_id: UUID, *, for_update: bool = False) -> Trip | None:
        stmt = (
            select(Trip)
            .where(Trip.id == trip_id)
            .options(
                joinedload(Trip.stops).joinedload(TripStop.stop_shipments),
                joinedload(Trip.tracking_events),
            )
        )
        if for_update and self._is_postgres():
            stmt = stmt.with_for_update(of=Trip)
        return self.db.scalars(stmt).unique().one_or_none()

    def get_active_for_booking(self, booking_id: UUID) -> Trip | None:
        stmt = select(Trip).where(
            Trip.booking_id == booking_id,
            Trip.status.in_(("scheduled", "en_route_to_pickup", "in_transit", "interrupted")),
        )
        return self.db.scalars(stmt).first()

    def list_trips(
        self,
        *,
        status_filter: str | None = None,
        transporter_id: UUID | None = None,
        driver_id: UUID | None = None,
        booking_ids: list[UUID] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Trip]:
        stmt = select(Trip).options(
            joinedload(Trip.stops).joinedload(TripStop.stop_shipments),
            joinedload(Trip.tracking_events),
        )
        if status_filter is not None:
            stmt = stmt.where(Trip.status == status_filter)
        if transporter_id is not None:
            stmt = stmt.where(Trip.transporter_id == transporter_id)
        if driver_id is not None:
            stmt = stmt.where(Trip.driver_id == driver_id)
        if booking_ids is not None:
            if not booking_ids:
                return []
            stmt = stmt.where(Trip.booking_id.in_(booking_ids))
        stmt = stmt.order_by(Trip.created_at.desc()).offset(offset).limit(limit)
        return list(self.db.scalars(stmt).unique().all())

    def get_latest_tracking_received_at(self, trip_id: UUID, source: str) -> datetime | None:
        stmt = select(func.max(TrackingEvent.received_at)).where(
            TrackingEvent.trip_id == trip_id,
            TrackingEvent.source == source,
            TrackingEvent.event_type == "location_ping",
        )
        return self.db.scalar(stmt)

    def create(self, trip: Trip) -> Trip:
        self.db.add(trip)
        self.db.flush()
        return trip
