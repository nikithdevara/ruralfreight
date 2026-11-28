from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.booking import Booking, BookingStatus, Notification, VehicleAssignment


class BookingRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _is_postgres(self) -> bool:
        bind = self.db.get_bind()
        return bind.dialect.name == "postgresql"

    def get_by_id(self, booking_id: UUID, *, for_update: bool = False) -> Booking | None:
        stmt = (
            select(Booking)
            .where(Booking.id == booking_id)
            .options(
                joinedload(Booking.shipment_snapshots),
                joinedload(Booking.assignments),
            )
        )
        if for_update and self._is_postgres():
            stmt = stmt.with_for_update(of=Booking)
        return self.db.scalars(stmt).unique().one_or_none()

    def get_active_for_proposal(self, proposal_id: UUID) -> Booking | None:
        active_statuses = (
            BookingStatus.PENDING_ACCEPTANCE.value,
            BookingStatus.ACCEPTED.value,
            BookingStatus.ASSIGNED.value,
            BookingStatus.IN_PROGRESS.value,
        )
        stmt = select(Booking).where(
            Booking.proposal_id == proposal_id,
            Booking.status.in_(active_statuses),
        )
        return self.db.scalars(stmt).first()

    def list_bookings(
        self,
        *,
        status_filter: str | None = None,
        transporter_id: UUID | None = None,
        driver_id: UUID | None = None,
        proposal_ids: list[UUID] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Booking]:
        stmt = select(Booking).options(
            joinedload(Booking.shipment_snapshots),
            joinedload(Booking.assignments),
        )
        if status_filter is not None:
            stmt = stmt.where(Booking.status == status_filter)
        if transporter_id is not None:
            stmt = stmt.where(Booking.transporter_id == transporter_id)
        if driver_id is not None:
            stmt = stmt.join(VehicleAssignment, VehicleAssignment.booking_id == Booking.id).where(
                VehicleAssignment.driver_id == driver_id
            )
        if proposal_ids is not None:
            if not proposal_ids:
                return []
            stmt = stmt.where(Booking.proposal_id.in_(proposal_ids))
        stmt = stmt.order_by(Booking.created_at.desc()).offset(offset).limit(limit)
        return list(self.db.scalars(stmt).unique().all())

    def create(self, booking: Booking) -> Booking:
        self.db.add(booking)
        self.db.flush()
        return booking


class NotificationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_user(self, user_id: UUID, *, unread_only: bool = False, limit: int = 50) -> list[Notification]:
        stmt = select(Notification).where(Notification.user_id == user_id)
        if unread_only:
            stmt = stmt.where(Notification.is_read.is_(False))
        stmt = stmt.order_by(Notification.created_at.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def get_for_user(self, notification_id: UUID, user_id: UUID) -> Notification | None:
        stmt = select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        )
        return self.db.scalars(stmt).one_or_none()
