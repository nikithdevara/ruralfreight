import json
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.integrations.tracking import DriverManualTrackingProvider, TrackingLocationInput
from app.models.booking import (
    AssignmentStatus,
    BookingStatus,
    DriverStatus,
    VehicleAssignment,
)
from app.models.logistics import Shipment, ShipmentStatus, Vehicle, VehicleStatus
from app.models.pooling import IdempotencyRecord
from app.models.profile import DriverProfile, TransporterProfile
from app.models.routing import RoutePlan, RouteStop
from app.models.trip import (
    DeliveryProof,
    PodVerificationStatus,
    TrackingEvent,
    TrackingSource,
    Trip,
    TripException,
    TripStatus,
    TripStop,
    TripStopShipment,
    TripStopShipmentStatus,
    TripStopStatus,
)
from app.models.user import User, UserRole
from app.repositories.booking_repository import BookingRepository
from app.repositories.pooling_repository import PoolingRepository
from app.repositories.route_repository import RouteRepository
from app.repositories.trip_repository import TripRepository
from app.schemas.booking import CancelBookingRequest
from app.schemas.trip import (
    CancelTripRequest,
    CompleteStopRequest,
    CreateTripRequest,
    RecordTrackingRequest,
    ReportStopIssueRequest,
    TrackingEventOut,
    TripResponse,
    TripStopOut,
    TripStopShipmentOut,
)
from app.services.booking_service import (
    _create_notifications,
    _ensure_booking_read_access,
    _get_participating_business_ids,
    _resolve_business_recipients,
    cancel_booking,
)
from app.services.pooling_service import _log_audit

COORD_TOLERANCE = 1e-5
MAX_FUTURE_CLOCK_SKEW_MINUTES = 5


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _is_postgres(db: Session) -> bool:
    return db.get_bind().dialect.name == "postgresql"


def _to_trip_response(trip: Trip) -> TripResponse:
    sorted_stops = sorted(trip.stops, key=lambda s: s.stop_sequence)
    stop_outs = [
        TripStopOut(
            id=s.id,
            stop_sequence=s.stop_sequence,
            location_name=s.location_name,
            lat=s.lat,
            lng=s.lng,
            planned_arrival_min=s.planned_arrival_min,
            planned_departure_min=s.planned_departure_min,
            service_duration_min=s.service_duration_min,
            time_window_start_min=s.time_window_start_min,
            time_window_end_min=s.time_window_end_min,
            status=s.status,
            arrived_at=s.arrived_at,
            completed_at=s.completed_at,
            notes=s.notes,
            stop_shipments=[
                TripStopShipmentOut.model_validate(ss)
                for ss in sorted(s.stop_shipments, key=lambda x: (x.action_type, str(x.shipment_id)))
            ],
        )
        for s in sorted_stops
    ]
    sorted_events = sorted(trip.tracking_events, key=lambda e: (e.recorded_at, e.received_at))
    return TripResponse(
        id=trip.id,
        trip_code=trip.trip_code,
        booking_id=trip.booking_id,
        route_plan_id=trip.route_plan_id,
        vehicle_id=trip.vehicle_id,
        driver_id=trip.driver_id,
        transporter_id=trip.transporter_id,
        status=trip.status,
        pre_interruption_status=trip.pre_interruption_status,
        scheduled_at=trip.scheduled_at,
        started_at=trip.started_at,
        completed_at=trip.completed_at,
        cancelled_at=trip.cancelled_at,
        interrupted_at=trip.interrupted_at,
        recovered_at=trip.recovered_at,
        cancellation_reason=trip.cancellation_reason,
        current_lat=trip.current_lat,
        current_lng=trip.current_lng,
        last_location_at=trip.last_location_at,
        last_tracking_source=trip.last_tracking_source,
        stops=stop_outs,
        tracking_events=[TrackingEventOut.model_validate(e) for e in sorted_events],
        created_at=trip.created_at,
        updated_at=trip.updated_at,
    )


def _check_trip_idempotency(
    db: Session,
    *,
    user_id: UUID,
    scope: str,
    idempotency_key: str | None,
    request_hash: str,
) -> UUID | None:
    if not idempotency_key:
        return None
    existing = db.scalars(
        select(IdempotencyRecord).where(
            IdempotencyRecord.actor_user_id == user_id,
            IdempotencyRecord.endpoint == scope,
            IdempotencyRecord.idempotency_key == idempotency_key,
        )
    ).one_or_none()
    if existing is None:
        return None
    body = json.loads(existing.response_body)
    if body.get("request_hash") != request_hash:
        raise AppError(
            code="IDEMPOTENCY_CONFLICT",
            message="Idempotency-Key was already used with a different request payload.",
            status_code=status.HTTP_409_CONFLICT,
        )
    return UUID(str(body["trip_id"]))


def _save_trip_idempotency(
    db: Session,
    *,
    user_id: UUID,
    scope: str,
    idempotency_key: str | None,
    request_hash: str,
    trip_id: UUID,
    status_code: int,
) -> None:
    if not idempotency_key:
        return
    db.add(
        IdempotencyRecord(
            actor_user_id=user_id,
            endpoint=scope,
            idempotency_key=idempotency_key,
            response_status=status_code,
            response_body=json.dumps({"request_hash": request_hash, "trip_id": str(trip_id)}),
        )
    )


def _resolve_trip_idempotency_race(
    db: Session,
    *,
    user_id: UUID,
    scope: str,
    idempotency_key: str | None,
    request_hash: str,
) -> TripResponse:
    db.rollback()
    cached_id = _check_trip_idempotency(
        db, user_id=user_id, scope=scope, idempotency_key=idempotency_key, request_hash=request_hash
    )
    if cached_id is not None:
        existing = TripRepository(db).get_by_id(cached_id)
        if existing is not None:
            return _to_trip_response(existing)
    raise AppError(
        code="IDEMPOTENCY_CONFLICT",
        message="Concurrent request with the same Idempotency-Key could not be resolved.",
        status_code=status.HTTP_409_CONFLICT,
    )


def _handle_trip_integrity_error(exc: IntegrityError) -> AppError:
    msg = str(exc.orig).lower()
    if "uq_active_trip_per_booking" in msg or "trips.booking_id" in msg:
        return AppError(
            code="TRIP_ALREADY_ACTIVE",
            message="An active trip already exists for this booking.",
            status_code=status.HTTP_409_CONFLICT,
        )
    if "uq_tracking_event_dedup" in msg or "tracking_events" in msg:
        return AppError(
            code="DUPLICATE_TRACKING_EVENT",
            message="Duplicate tracking event for the same trip, type, source, and timestamp.",
            status_code=status.HTTP_409_CONFLICT,
        )
    return AppError(
        code="TRIP_CONFLICT",
        message="Concurrent trip state conflict detected.",
        status_code=status.HTTP_409_CONFLICT,
    )


def _ensure_driver_transporter_or_admin(
    db: Session,
    current_user: User,
    *,
    transporter_id: UUID,
    driver_id: UUID,
) -> None:
    if current_user.role == UserRole.ADMIN.value:
        return
    if current_user.role == UserRole.TRANSPORTER.value:
        trans = db.scalars(
            select(TransporterProfile).where(TransporterProfile.user_id == current_user.id)
        ).one_or_none()
        if trans is not None and trans.id == transporter_id:
            return
    elif current_user.role == UserRole.DRIVER.value:
        drv = db.scalars(select(DriverProfile).where(DriverProfile.user_id == current_user.id)).one_or_none()
        if drv is not None and drv.id == driver_id:
            return
    raise AppError(
        code="FORBIDDEN",
        message="Only the assigned driver, booking transporter, or admin can perform this trip action.",
        status_code=status.HTTP_403_FORBIDDEN,
    )


def _stops_can_coalesce(prev: RouteStop, curr: RouteStop) -> bool:
    same_name = prev.location_name.strip().casefold() == curr.location_name.strip().casefold()
    if not same_name:
        return False
    same_coords = abs(prev.lat - curr.lat) <= COORD_TOLERANCE and abs(prev.lng - curr.lng) <= COORD_TOLERANCE
    if not same_coords:
        return False
    # Check time-window consistency: combined arrival/departure cannot violate the tighter end window
    if prev.time_window_end_min is not None and curr.planned_arrival_min > prev.time_window_end_min:
        return False
    if curr.time_window_end_min is not None and prev.planned_arrival_min > curr.time_window_end_min:
        return False
    return True


def _group_route_stops_into_trip_stops(
    *,
    trip_id: UUID,
    route_stops: list[RouteStop],
    vehicle_id: UUID,
    expected_shipment_ids: set[UUID],
) -> tuple[list[TripStop], list[TripStopShipment]]:
    vehicle_stops = sorted(
        (rs for rs in route_stops if rs.vehicle_id == vehicle_id),
        key=lambda r: (r.stop_sequence, str(r.id)),
    )
    if not vehicle_stops:
        raise AppError(
            code="INVALID_ROUTE_STOPS",
            message="No route stops found for the assigned vehicle.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    # Validate monotonic stop_sequence, full shipment coverage, and pickup-before-delivery precedence
    seen_seqs: set[int] = set()
    pickup_seq_by_shp: dict[UUID, int] = {}
    delivery_seq_by_shp: dict[UUID, int] = {}
    for rs in vehicle_stops:
        if rs.stop_sequence in seen_seqs or rs.stop_sequence <= 0:
            raise AppError(
                code="INVALID_ROUTE_STOPS",
                message="Route stops contain duplicate or non-positive stop sequences.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if rs.shipment_id not in expected_shipment_ids:
            raise AppError(
                code="INVALID_ROUTE_STOPS",
                message=f"Route stop references unexpected shipment {rs.shipment_id}.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        seen_seqs.add(rs.stop_sequence)
        if rs.stop_type == "pickup":
            if rs.shipment_id in pickup_seq_by_shp:
                raise AppError(
                    code="INVALID_ROUTE_STOPS",
                    message=f"Duplicate pickup stop for shipment {rs.shipment_id}.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            pickup_seq_by_shp[rs.shipment_id] = rs.stop_sequence
        elif rs.stop_type == "delivery":
            if rs.shipment_id in delivery_seq_by_shp:
                raise AppError(
                    code="INVALID_ROUTE_STOPS",
                    message=f"Duplicate delivery stop for shipment {rs.shipment_id}.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            delivery_seq_by_shp[rs.shipment_id] = rs.stop_sequence
        else:
            raise AppError(
                code="INVALID_ROUTE_STOPS",
                message=f"Unsupported route stop_type '{rs.stop_type}'.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

    for sid in expected_shipment_ids:
        if sid not in pickup_seq_by_shp or sid not in delivery_seq_by_shp:
            raise AppError(
                code="INVALID_ROUTE_STOPS",
                message=f"Route plan is missing pickup or delivery stop for shipment {sid}.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if pickup_seq_by_shp[sid] >= delivery_seq_by_shp[sid]:
            raise AppError(
                code="INVALID_ROUTE_STOPS",
                message=f"Route plan violates pickup-before-delivery precedence for shipment {sid}.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

    # Group consecutive co-located stops deterministically
    groups: list[list[RouteStop]] = []
    for rs in vehicle_stops:
        if groups and _stops_can_coalesce(groups[-1][-1], rs):
            groups[-1].append(rs)
        else:
            groups.append([rs])

    trip_stops: list[TripStop] = []
    stop_shipments: list[TripStopShipment] = []
    for seq_idx, grp in enumerate(groups, start=1):
        first = grp[0]
        last = grp[-1]
        tw_starts = [g.time_window_start_min for g in grp if g.time_window_start_min is not None]
        tw_ends = [g.time_window_end_min for g in grp if g.time_window_end_min is not None]
        ts = TripStop(
            trip_id=trip_id,
            stop_sequence=seq_idx,
            location_name=first.location_name,
            lat=first.lat,
            lng=first.lng,
            planned_arrival_min=first.planned_arrival_min,
            planned_departure_min=last.planned_departure_min,
            service_duration_min=sum(g.service_duration_min for g in grp),
            time_window_start_min=max(tw_starts) if tw_starts else None,
            time_window_end_min=min(tw_ends) if tw_ends else None,
            status=TripStopStatus.PENDING.value,
        )
        for rs in grp:
            tss = TripStopShipment(
                trip_id=trip_id,
                route_stop_id=rs.id,
                shipment_id=rs.shipment_id,
                action_type=rs.stop_type,
            )
            ts.stop_shipments.append(tss)
            stop_shipments.append(tss)
        trip_stops.append(ts)

    return trip_stops, stop_shipments


def create_trip(
    db: Session,
    current_user: User,
    payload: CreateTripRequest,
    *,
    idempotency_key: str | None = None,
) -> TripResponse:
    trip_repo = TripRepository(db)
    request_hash = json.dumps({"booking_id": str(payload.booking_id)}, sort_keys=True)
    scope = f"trip_create:{payload.booking_id}"
    cached_id = _check_trip_idempotency(
        db, user_id=current_user.id, scope=scope, idempotency_key=idempotency_key, request_hash=request_hash
    )
    if cached_id is not None:
        existing = trip_repo.get_by_id(cached_id)
        if existing is not None:
            return _to_trip_response(existing)

    # Canonical lock order: Booking -> VehicleAssignment -> Vehicle -> DriverProfile
    booking = BookingRepository(db).get_by_id(payload.booking_id, for_update=True)
    if booking is None:
        raise AppError(code="BOOKING_NOT_FOUND", message="Booking not found.", status_code=404)

    if booking.status != BookingStatus.ASSIGNED.value:
        raise AppError(
            code="BOOKING_NOT_ASSIGNED",
            message=f"Trip can only be created from an 'assigned' booking (current='{booking.status}').",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    assign_stmt = select(VehicleAssignment).where(
        VehicleAssignment.booking_id == booking.id,
        VehicleAssignment.status == AssignmentStatus.ACTIVE.value,
    )
    if _is_postgres(db):
        assign_stmt = assign_stmt.with_for_update()
    assignment = db.scalars(assign_stmt).one_or_none()
    if assignment is None or assignment.driver_id is None:
        raise AppError(
            code="DRIVER_NOT_ASSIGNED",
            message="Booking must have an active vehicle and driver assignment before creating a trip.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    _ensure_driver_transporter_or_admin(
        db,
        current_user,
        transporter_id=booking.transporter_id,
        driver_id=assignment.driver_id,
    )

    if trip_repo.get_active_for_booking(booking.id) is not None:
        raise AppError(
            code="TRIP_ALREADY_ACTIVE",
            message="An active trip already exists for this booking.",
            status_code=status.HTTP_409_CONFLICT,
        )

    if booking.route_plan_id is None:
        raise AppError(
            code="ROUTE_PLAN_REQUIRED",
            message="Pooled booking is missing a valid route plan.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    route_plan: RoutePlan | None = RouteRepository(db).get_by_id(booking.route_plan_id)
    if (
        route_plan is None
        or not route_plan.is_valid
        or route_plan.proposal_id != booking.proposal_id
        or route_plan.proposal_version != booking.proposal_version
    ):
        raise AppError(
            code="STALE_ROUTE_PLAN",
            message="Associated route plan is missing, invalidated, or does not match booking proposal version.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    now = datetime.now(UTC)
    trip = Trip(
        trip_code=f"RF-TR-{secrets.token_hex(4).upper()}",
        booking_id=booking.id,
        route_plan_id=route_plan.id,
        vehicle_id=assignment.vehicle_id,
        driver_id=assignment.driver_id,
        transporter_id=booking.transporter_id,
        status=TripStatus.SCHEDULED.value,
        scheduled_at=now,
    )
    db.add(trip)
    db.flush()

    expected_shipments = {s.shipment_id for s in booking.shipment_snapshots}
    trip_stops, _ = _group_route_stops_into_trip_stops(
        trip_id=trip.id,
        route_stops=route_plan.stops,
        vehicle_id=assignment.vehicle_id,
        expected_shipment_ids=expected_shipments,
    )
    for ts in trip_stops:
        trip.stops.append(ts)

    try:
        db.flush()
        _save_trip_idempotency(
            db,
            user_id=current_user.id,
            scope=scope,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            trip_id=trip.id,
            status_code=201,
        )
        recipients = _resolve_business_recipients(db, _get_participating_business_ids(db, booking))
        drv = db.scalars(select(DriverProfile).where(DriverProfile.id == assignment.driver_id)).one()
        recipients.add(drv.user_id)
        _create_notifications(
            db,
            recipient_user_ids=recipients,
            notification_type="trip_scheduled",
            title="Trip Scheduled",
            message=f"Trip {trip.trip_code} has been scheduled for booking {booking.booking_code}.",
            entity_type="trip",
            entity_id=trip.id,
        )
        _log_audit(
            db,
            actor_user_id=current_user.id,
            action="trip_scheduled",
            entity_type="trip",
            entity_id=trip.id,
            details={
                "before": None,
                "after": {
                    "status": trip.status,
                    "booking_id": str(booking.id),
                    "stop_count": len(trip_stops),
                },
            },
        )
        db.commit()
    except IntegrityError as exc:
        if idempotency_key and "uq_idempotency_actor_endpoint_key" in str(exc.orig).lower():
            return _resolve_trip_idempotency_race(
                db, user_id=current_user.id, scope=scope, idempotency_key=idempotency_key, request_hash=request_hash
            )
        db.rollback()
        raise _handle_trip_integrity_error(exc) from exc

    db.refresh(trip)
    return _to_trip_response(trip)


def start_trip(
    db: Session,
    current_user: User,
    trip_id: UUID,
    *,
    idempotency_key: str | None = None,
) -> TripResponse:
    trip_repo = TripRepository(db)
    request_hash = json.dumps({"trip_id": str(trip_id), "action": "start"}, sort_keys=True)
    scope = f"trip_start:{trip_id}"
    cached_id = _check_trip_idempotency(
        db, user_id=current_user.id, scope=scope, idempotency_key=idempotency_key, request_hash=request_hash
    )
    if cached_id is not None:
        existing = trip_repo.get_by_id(cached_id)
        if existing is not None:
            return _to_trip_response(existing)

    # Canonical lock order: Trip -> Booking -> VehicleAssignment -> Vehicle -> DriverProfile
    trip = trip_repo.get_by_id(trip_id, for_update=True)
    if trip is None:
        raise AppError(code="TRIP_NOT_FOUND", message="Trip not found.", status_code=404)

    _ensure_driver_transporter_or_admin(db, current_user, transporter_id=trip.transporter_id, driver_id=trip.driver_id)

    if trip.status != TripStatus.SCHEDULED.value:
        raise AppError(
            code="INVALID_TRIP_TRANSITION",
            message=f"Cannot start trip from status '{trip.status}'.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    booking = BookingRepository(db).get_by_id(trip.booking_id, for_update=True)
    if booking is None or booking.status != BookingStatus.ASSIGNED.value:
        raise AppError(
            code="INVALID_BOOKING_STATE",
            message="Associated booking is not in 'assigned' state.",
            status_code=status.HTTP_409_CONFLICT,
        )

    assign_stmt = select(VehicleAssignment).where(
        VehicleAssignment.booking_id == booking.id,
        VehicleAssignment.status == AssignmentStatus.ACTIVE.value,
    )
    if _is_postgres(db):
        assign_stmt = assign_stmt.with_for_update()
    assignment = db.scalars(assign_stmt).one_or_none()
    if assignment is None or assignment.vehicle_id != trip.vehicle_id or assignment.driver_id != trip.driver_id:
        raise AppError(
            code="ASSIGNMENT_MISMATCH",
            message="Active vehicle/driver assignment does not match scheduled trip.",
            status_code=status.HTTP_409_CONFLICT,
        )

    v_stmt = select(Vehicle).where(Vehicle.id == trip.vehicle_id)
    d_stmt = select(DriverProfile).where(DriverProfile.id == trip.driver_id)
    if _is_postgres(db):
        v_stmt = v_stmt.with_for_update()
        d_stmt = d_stmt.with_for_update()
    vehicle = db.scalars(v_stmt).one()
    driver = db.scalars(d_stmt).one()
    if not vehicle.is_active or vehicle.status != VehicleStatus.ASSIGNED.value:
        raise AppError(
            code="RESOURCE_STATE_MISMATCH",
            message=f"Assigned vehicle is not in 'assigned' active state (status='{vehicle.status}').",
            status_code=status.HTTP_409_CONFLICT,
        )
    if driver.status != DriverStatus.ASSIGNED.value:
        raise AppError(
            code="RESOURCE_STATE_MISMATCH",
            message=f"Assigned driver is not in 'assigned' state (status='{driver.status}').",
            status_code=status.HTTP_409_CONFLICT,
        )

    now = datetime.now(UTC)
    prev_trip_status = trip.status
    trip.status = TripStatus.EN_ROUTE_TO_PICKUP.value
    trip.started_at = now
    booking.status = BookingStatus.IN_PROGRESS.value
    vehicle.status = VehicleStatus.IN_TRANSIT.value
    driver.status = DriverStatus.IN_TRANSIT.value

    trip.tracking_events.append(
        TrackingEvent(
            trip_id=trip.id,
            recorded_by_user_id=current_user.id,
            event_type="trip_started",
            source=TrackingSource.DRIVER_MANUAL.value,
            is_live_gps=False,
            recorded_at=now,
            received_at=now,
            notes=f"Trip {trip.trip_code} started.",
        )
    )

    try:
        _save_trip_idempotency(
            db,
            user_id=current_user.id,
            scope=scope,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            trip_id=trip.id,
            status_code=200,
        )
        recipients = _resolve_business_recipients(db, _get_participating_business_ids(db, booking))
        trans = db.scalars(select(TransporterProfile).where(TransporterProfile.id == trip.transporter_id)).one()
        recipients.add(trans.user_id)
        _create_notifications(
            db,
            recipient_user_ids=recipients,
            notification_type="trip_started",
            title="Trip Started",
            message=f"Trip {trip.trip_code} is now en route to pickup.",
            entity_type="trip",
            entity_id=trip.id,
        )
        _log_audit(
            db,
            actor_user_id=current_user.id,
            action="trip_started",
            entity_type="trip",
            entity_id=trip.id,
            details={
                "before": {"trip_status": prev_trip_status, "booking_status": BookingStatus.ASSIGNED.value},
                "after": {"trip_status": trip.status, "booking_status": booking.status},
            },
        )
        db.commit()
    except IntegrityError as exc:
        if idempotency_key and "uq_idempotency_actor_endpoint_key" in str(exc.orig).lower():
            return _resolve_trip_idempotency_race(
                db, user_id=current_user.id, scope=scope, idempotency_key=idempotency_key, request_hash=request_hash
            )
        db.rollback()
        raise _handle_trip_integrity_error(exc) from exc

    db.refresh(trip)
    return _to_trip_response(trip)


def cancel_scheduled_trip(
    db: Session,
    current_user: User,
    trip_id: UUID,
    payload: CancelTripRequest,
    *,
    idempotency_key: str | None = None,
) -> TripResponse:
    trip_repo = TripRepository(db)
    request_hash = json.dumps({"trip_id": str(trip_id), "action": "cancel", "reason": payload.reason}, sort_keys=True)
    scope = f"trip_cancel:{trip_id}"
    cached_id = _check_trip_idempotency(
        db, user_id=current_user.id, scope=scope, idempotency_key=idempotency_key, request_hash=request_hash
    )
    if cached_id is not None:
        existing = trip_repo.get_by_id(cached_id)
        if existing is not None:
            return _to_trip_response(existing)

    trip = trip_repo.get_by_id(trip_id, for_update=True)
    if trip is None:
        raise AppError(code="TRIP_NOT_FOUND", message="Trip not found.", status_code=404)

    _ensure_driver_transporter_or_admin(db, current_user, transporter_id=trip.transporter_id, driver_id=trip.driver_id)

    if trip.status != TripStatus.SCHEDULED.value:
        raise AppError(
            code="TRIP_ALREADY_STARTED",
            message=(
                f"Cannot use normal cancellation for trip in status '{trip.status}'; "
                "started trips must use emergency interruption and recovery."
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    now = datetime.now(UTC)
    prev_status = trip.status
    trip.status = TripStatus.CANCELLED.value
    trip.cancelled_at = now
    trip.cancellation_reason = payload.reason

    # Delegate booking/assignment/shipment restoration directly to Phase 6 cancel_booking in same tx
    cancel_booking(
        db,
        current_user,
        trip.booking_id,
        CancelBookingRequest(reason=payload.reason or f"Scheduled trip {trip.trip_code} cancelled."),
        _commit=False,
        _allow_assigned_driver=True,
    )

    try:
        _save_trip_idempotency(
            db,
            user_id=current_user.id,
            scope=scope,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            trip_id=trip.id,
            status_code=200,
        )
        _log_audit(
            db,
            actor_user_id=current_user.id,
            action="trip_cancelled",
            entity_type="trip",
            entity_id=trip.id,
            details={
                "before": {"status": prev_status},
                "after": {"status": trip.status, "reason": payload.reason},
            },
        )
        db.commit()
    except IntegrityError as exc:
        if idempotency_key and "uq_idempotency_actor_endpoint_key" in str(exc.orig).lower():
            return _resolve_trip_idempotency_race(
                db, user_id=current_user.id, scope=scope, idempotency_key=idempotency_key, request_hash=request_hash
            )
        db.rollback()
        raise _handle_trip_integrity_error(exc) from exc

    db.refresh(trip)
    return _to_trip_response(trip)


def record_tracking_event(
    db: Session,
    current_user: User,
    trip_id: UUID,
    payload: RecordTrackingRequest,
) -> TrackingEventOut:
    trip_repo = TripRepository(db)
    trip = trip_repo.get_by_id(trip_id, for_update=True)
    if trip is None:
        raise AppError(code="TRIP_NOT_FOUND", message="Trip not found.", status_code=404)

    _ensure_driver_transporter_or_admin(db, current_user, transporter_id=trip.transporter_id, driver_id=trip.driver_id)

    if trip.status not in {TripStatus.EN_ROUTE_TO_PICKUP.value, TripStatus.IN_TRANSIT.value}:
        raise AppError(
            code="INVALID_TRIP_STATE",
            message=f"Tracking events can only be recorded for active trips (current='{trip.status}').",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    now = datetime.now(UTC)
    recorded_at = _ensure_utc(payload.recorded_at) if payload.recorded_at is not None else now
    if recorded_at > now + timedelta(minutes=MAX_FUTURE_CLOCK_SKEW_MINUTES):
        raise AppError(
            code="INVALID_RECORDED_AT",
            message="Tracking event recorded_at cannot be more than 5 minutes in the future.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    # Driver/API requests always normalize through DriverManualTrackingProvider (is_live_gps=False)
    normalized = DriverManualTrackingProvider().normalize_event(
        TrackingLocationInput(
            lat=payload.lat,
            lng=payload.lng,
            recorded_at=recorded_at,
            accuracy_m=payload.accuracy_m,
            speed_kmh=payload.speed_kmh,
            heading_deg=payload.heading_deg,
            notes=payload.notes,
        )
    )

    # Per-(trip_id, source) rate limit under Trip row lock
    min_interval = get_settings().tracking_rate_limit_seconds
    latest_received = trip_repo.get_latest_tracking_received_at(trip.id, normalized.source.value)
    if latest_received is not None:
        elapsed = (now - _ensure_utc(latest_received)).total_seconds()
        if elapsed < min_interval:
            raise AppError(
                code="TRACKING_RATE_LIMITED",
                message=(
                    f"Tracking pings for source '{normalized.source.value}' "
                    f"are limited to 1 every {min_interval}s."
                ),
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            )

    event = TrackingEvent(
        trip_id=trip.id,
        recorded_by_user_id=current_user.id,
        event_type="location_ping",
        lat=normalized.lat,
        lng=normalized.lng,
        accuracy_m=normalized.accuracy_m,
        speed_kmh=normalized.speed_kmh,
        heading_deg=normalized.heading_deg,
        source=normalized.source.value,
        is_live_gps=normalized.is_live_gps,
        recorded_at=normalized.recorded_at,
        received_at=now,
        notes=normalized.notes,
    )
    db.add(event)

    # Out-of-order events are persisted without overwriting newer current location
    if trip.last_location_at is None or normalized.recorded_at >= _ensure_utc(trip.last_location_at):
        trip.current_lat = normalized.lat
        trip.current_lng = normalized.lng
        trip.last_location_at = normalized.recorded_at
        trip.last_tracking_source = normalized.source.value

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _handle_trip_integrity_error(exc) from exc

    db.refresh(event)
    return TrackingEventOut.model_validate(event)


def list_trips(
    db: Session,
    current_user: User,
    *,
    status_filter: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[TripResponse]:
    repo = TripRepository(db)
    if current_user.role == UserRole.ADMIN.value:
        rows = repo.list_trips(status_filter=status_filter, limit=limit, offset=offset)
    elif current_user.role == UserRole.TRANSPORTER.value:
        trans = db.scalars(
            select(TransporterProfile).where(TransporterProfile.user_id == current_user.id)
        ).one_or_none()
        if trans is None:
            return []
        rows = repo.list_trips(status_filter=status_filter, transporter_id=trans.id, limit=limit, offset=offset)
    elif current_user.role == UserRole.DRIVER.value:
        drv = db.scalars(select(DriverProfile).where(DriverProfile.user_id == current_user.id)).one_or_none()
        if drv is None:
            return []
        rows = repo.list_trips(status_filter=status_filter, driver_id=drv.id, limit=limit, offset=offset)
    else:
        from app.models.profile import Business, BusinessMember

        biz_ids = set(db.scalars(select(Business.id).where(Business.owner_user_id == current_user.id)).all())
        biz_ids.update(
            db.scalars(select(BusinessMember.business_id).where(BusinessMember.user_id == current_user.id)).all()
        )
        proposal_ids: list[UUID] = []
        pooling_repo = PoolingRepository(db)
        for bid in biz_ids:
            proposal_ids.extend(p.id for p in pooling_repo.list_for_business(bid))
        bookings = BookingRepository(db).list_bookings(proposal_ids=list(set(proposal_ids)), limit=1000)
        rows = repo.list_trips(
            status_filter=status_filter,
            booking_ids=[b.id for b in bookings],
            limit=limit,
            offset=offset,
        )
    return [_to_trip_response(t) for t in rows]


def get_trip(db: Session, current_user: User, trip_id: UUID) -> TripResponse:
    trip = TripRepository(db).get_by_id(trip_id)
    if trip is None:
        raise AppError(code="TRIP_NOT_FOUND", message="Trip not found.", status_code=404)
    booking = BookingRepository(db).get_by_id(trip.booking_id)
    if booking is None:
        raise AppError(code="BOOKING_NOT_FOUND", message="Associated booking not found.", status_code=404)
    _ensure_booking_read_access(db, current_user, booking)
    return _to_trip_response(trip)


def _get_stop_for_trip(trip: Trip, stop_id: UUID) -> TripStop:
    for stop in trip.stops:
        if stop.id == stop_id:
            return stop
    raise AppError(code="TRIP_STOP_NOT_FOUND", message="Trip stop not found.", status_code=404)


def mark_stop_arrived(
    db: Session,
    current_user: User,
    trip_id: UUID,
    stop_id: UUID,
) -> TripResponse:
    trip = TripRepository(db).get_by_id(trip_id, for_update=True)
    if trip is None:
        raise AppError(code="TRIP_NOT_FOUND", message="Trip not found.", status_code=404)
    _ensure_driver_transporter_or_admin(
        db, current_user, transporter_id=trip.transporter_id, driver_id=trip.driver_id
    )
    if trip.status not in (TripStatus.IN_TRANSIT.value, TripStatus.EN_ROUTE_TO_PICKUP.value):
        raise AppError(
            code="INVALID_TRIP_STATE",
            message=f"Trip must be active to mark stop arrival (current='{trip.status}').",
            status_code=status.HTTP_409_CONFLICT,
        )
    stop = _get_stop_for_trip(trip, stop_id)
    if stop.status == TripStopStatus.COMPLETED.value:
        return _to_trip_response(trip)
    stop.status = TripStopStatus.ARRIVED.value
    stop.arrived_at = stop.arrived_at or datetime.now(UTC)
    db.commit()
    db.refresh(trip)
    return _to_trip_response(trip)


def complete_trip_stop(
    db: Session,
    current_user: User,
    trip_id: UUID,
    stop_id: UUID,
    payload: CompleteStopRequest,
) -> TripResponse:
    trip = TripRepository(db).get_by_id(trip_id, for_update=True)
    if trip is None:
        raise AppError(code="TRIP_NOT_FOUND", message="Trip not found.", status_code=404)
    _ensure_driver_transporter_or_admin(
        db, current_user, transporter_id=trip.transporter_id, driver_id=trip.driver_id
    )
    if trip.status not in (TripStatus.IN_TRANSIT.value, TripStatus.EN_ROUTE_TO_PICKUP.value):
        raise AppError(
            code="INVALID_TRIP_STATE",
            message=f"Trip must be active to complete a stop (current='{trip.status}').",
            status_code=status.HTTP_409_CONFLICT,
        )
    stop = _get_stop_for_trip(trip, stop_id)
    now = datetime.now(UTC)
    if stop.status == TripStopStatus.COMPLETED.value:
        return _to_trip_response(trip)

    stop.status = TripStopStatus.COMPLETED.value
    stop.arrived_at = stop.arrived_at or now
    stop.completed_at = now
    if payload.notes:
        stop.notes = payload.notes

    for tss in stop.stop_shipments:
        tss.status = TripStopShipmentStatus.COMPLETED.value
        tss.completed_at = now
        shp = db.get(Shipment, tss.shipment_id)
        if shp is not None:
            if tss.action_type == "delivery":
                shp.status = ShipmentStatus.DELIVERED.value
                existing_pod = db.scalars(
                    select(DeliveryProof).where(
                        DeliveryProof.trip_stop_shipment_id == tss.id,
                        DeliveryProof.is_latest.is_(True),
                    )
                ).first()
                if existing_pod is None:
                    db.add(
                        DeliveryProof(
                            trip_id=trip.id,
                            trip_stop_shipment_id=tss.id,
                            shipment_id=tss.shipment_id,
                            revision_number=1,
                            is_latest=True,
                            recipient_name=payload.recipient_name or "Receiver",
                            recipient_phone=payload.recipient_phone,
                            otp_or_signature_ref=payload.otp_or_signature_ref,
                            verification_status=PodVerificationStatus.SUBMITTED.value,
                            submitted_by_user_id=current_user.id,
                            submitted_at=now,
                        )
                    )
            else:
                shp.status = ShipmentStatus.IN_TRANSIT.value

    if all(s.status == TripStopStatus.COMPLETED.value for s in trip.stops):
        trip.status = TripStatus.COMPLETED.value
        trip.completed_at = now
        booking = BookingRepository(db).get_by_id(trip.booking_id, for_update=True)
        if booking is not None:
            booking.status = BookingStatus.COMPLETED.value
            for bs in booking.shipment_snapshots:
                bs.is_active = False
            for asg in booking.assignments:
                if asg.status == AssignmentStatus.ACTIVE.value:
                    asg.status = AssignmentStatus.COMPLETED.value
                    asg.released_at = now
        vehicle = db.get(Vehicle, trip.vehicle_id)
        if vehicle is not None:
            vehicle.status = VehicleStatus.AVAILABLE.value
        driver = db.get(DriverProfile, trip.driver_id)
        if driver is not None:
            driver.status = DriverStatus.AVAILABLE.value

    db.commit()
    db.refresh(trip)
    return _to_trip_response(trip)


def report_stop_issue(
    db: Session,
    current_user: User,
    trip_id: UUID,
    stop_id: UUID,
    payload: ReportStopIssueRequest,
) -> TripResponse:
    trip = TripRepository(db).get_by_id(trip_id, for_update=True)
    if trip is None:
        raise AppError(code="TRIP_NOT_FOUND", message="Trip not found.", status_code=404)
    _ensure_driver_transporter_or_admin(
        db, current_user, transporter_id=trip.transporter_id, driver_id=trip.driver_id
    )
    stop = _get_stop_for_trip(trip, stop_id)
    now = datetime.now(UTC)
    db.add(
        TripException(
            trip_id=trip.id,
            trip_stop_id=stop.id,
            reason_code=payload.reason_code,
            severity=payload.severity,
            notes=payload.notes,
            reported_by_user_id=current_user.id,
            reported_at=now,
        )
    )
    stop.notes = payload.notes
    db.commit()
    db.refresh(trip)
    return _to_trip_response(trip)
