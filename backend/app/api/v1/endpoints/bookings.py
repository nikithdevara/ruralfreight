from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.orm import Session

from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.booking import (
    AssignBookingResourcesRequest,
    BookingResponse,
    CancelBookingRequest,
    CreateBookingRequest,
    RejectBookingRequest,
)
from app.services.booking_service import (
    accept_booking,
    assign_booking_resources,
    cancel_booking,
    create_booking,
    get_booking,
    list_bookings,
    reject_booking,
)

router = APIRouter(prefix="/bookings", tags=["Bookings & Assignments"])


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create_booking_endpoint(
    payload: CreateBookingRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(require_roles(UserRole.BUSINESS, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> BookingResponse:
    return create_booking(db, current_user, payload, idempotency_key=idempotency_key)


@router.get("", response_model=list[BookingResponse])
def list_bookings_endpoint(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(
        require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.DRIVER, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
) -> list[BookingResponse]:
    return list_bookings(db, current_user, status_filter=status_filter, limit=limit, offset=offset)


@router.get("/{booking_id}", response_model=BookingResponse)
def get_booking_endpoint(
    booking_id: UUID,
    current_user: User = Depends(
        require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.DRIVER, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
) -> BookingResponse:
    return get_booking(db, current_user, booking_id)


@router.post("/{booking_id}/accept", response_model=BookingResponse)
def accept_booking_endpoint(
    booking_id: UUID,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> BookingResponse:
    return accept_booking(db, current_user, booking_id, idempotency_key=idempotency_key)


@router.post("/{booking_id}/reject", response_model=BookingResponse)
def reject_booking_endpoint(
    booking_id: UUID,
    payload: RejectBookingRequest | None = None,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> BookingResponse:
    return reject_booking(
        db,
        current_user,
        booking_id,
        payload or RejectBookingRequest(),
        idempotency_key=idempotency_key,
    )


@router.post("/{booking_id}/assign", response_model=BookingResponse)
def assign_booking_endpoint(
    booking_id: UUID,
    payload: AssignBookingResourcesRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> BookingResponse:
    return assign_booking_resources(db, current_user, booking_id, payload, idempotency_key=idempotency_key)


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking_endpoint(
    booking_id: UUID,
    payload: CancelBookingRequest | None = None,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> BookingResponse:
    return cancel_booking(
        db,
        current_user,
        booking_id,
        payload or CancelBookingRequest(),
        idempotency_key=idempotency_key,
    )
