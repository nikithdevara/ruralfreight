from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.orm import Session

from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.trip import (
    CancelTripRequest,
    CompleteStopRequest,
    CreateTripRequest,
    RecordTrackingRequest,
    ReportStopIssueRequest,
    TrackingEventOut,
    TripResponse,
)
from app.services.trip_service import (
    cancel_scheduled_trip,
    complete_trip_stop,
    create_trip,
    get_trip,
    list_trips,
    mark_stop_arrived,
    record_tracking_event,
    report_stop_issue,
    start_trip,
)

router = APIRouter(prefix="/trips", tags=["Trips & Tracking"])


@router.post("", response_model=TripResponse, status_code=status.HTTP_201_CREATED)
def create_trip_endpoint(
    payload: CreateTripRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.DRIVER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> TripResponse:
    return create_trip(db, current_user, payload, idempotency_key=idempotency_key)


@router.get("", response_model=list[TripResponse])
def list_trips_endpoint(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(
        require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.DRIVER, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
) -> list[TripResponse]:
    return list_trips(db, current_user, status_filter=status_filter, limit=limit, offset=offset)


@router.get("/{trip_id}", response_model=TripResponse)
def get_trip_endpoint(
    trip_id: UUID,
    current_user: User = Depends(
        require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.DRIVER, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
) -> TripResponse:
    return get_trip(db, current_user, trip_id)


@router.post("/{trip_id}/start", response_model=TripResponse)
def start_trip_endpoint(
    trip_id: UUID,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.DRIVER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> TripResponse:
    return start_trip(db, current_user, trip_id, idempotency_key=idempotency_key)


@router.post("/{trip_id}/cancel", response_model=TripResponse)
def cancel_trip_endpoint(
    trip_id: UUID,
    payload: CancelTripRequest | None = None,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.DRIVER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> TripResponse:
    return cancel_scheduled_trip(
        db,
        current_user,
        trip_id,
        payload or CancelTripRequest(),
        idempotency_key=idempotency_key,
    )


@router.post("/{trip_id}/tracking", response_model=TrackingEventOut, status_code=status.HTTP_201_CREATED)
def record_tracking_endpoint(
    trip_id: UUID,
    payload: RecordTrackingRequest,
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.DRIVER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> TrackingEventOut:
    return record_tracking_event(db, current_user, trip_id, payload)


@router.post("/{trip_id}/stops/{stop_id}/arrive", response_model=TripResponse)
def mark_stop_arrived_endpoint(
    trip_id: UUID,
    stop_id: UUID,
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.DRIVER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> TripResponse:
    return mark_stop_arrived(db, current_user, trip_id, stop_id)


@router.post("/{trip_id}/stops/{stop_id}/complete", response_model=TripResponse)
def complete_trip_stop_endpoint(
    trip_id: UUID,
    stop_id: UUID,
    payload: CompleteStopRequest | None = None,
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.DRIVER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> TripResponse:
    return complete_trip_stop(db, current_user, trip_id, stop_id, payload or CompleteStopRequest())


@router.post("/{trip_id}/stops/{stop_id}/issue", response_model=TripResponse)
def report_stop_issue_endpoint(
    trip_id: UUID,
    stop_id: UUID,
    payload: ReportStopIssueRequest,
    current_user: User = Depends(require_roles(UserRole.TRANSPORTER, UserRole.DRIVER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> TripResponse:
    return report_stop_issue(db, current_user, trip_id, stop_id, payload)
