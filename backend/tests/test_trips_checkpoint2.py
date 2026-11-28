from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.integrations.tracking import (
    ExternalGpsTrackingProvider,
    SimulatedDriverTrackingProvider,
    TrackingLocationInput,
)
from app.main import app
from app.models.booking import Booking, BookingStatus
from app.models.logistics import Shipment, Vehicle, VehicleStatus
from app.models.profile import DriverProfile, TransporterProfile
from app.models.routing import RouteStop


@pytest.fixture()
def db_and_client() -> Generator[tuple[sessionmaker[Session], TestClient], None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield TestingSessionLocal, test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def _register(client: TestClient, *, role: str, email: str, phone: str, org: str) -> dict:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "accountType": role,
            "fullName": f"{role.title()} User",
            "email": email,
            "phone": phone,
            "password": "StrongPassword123!",
            "organizationOrVehicle": org,
            "town": "Guntur",
            "district": "Guntur",
            "pincode": "522001",
        },
    )
    assert res.status_code == 201
    return res.json()


def _create_shipment(
    client: TestClient,
    token: str,
    *,
    title: str,
    pickup_town: str,
    pickup_label: str,
    pickup_lat: float,
    pickup_lng: float,
    drop_label: str = "Vijayawada Hub",
    drop_lat: float = 16.5062,
    drop_lng: float = 80.648,
) -> dict:
    res = client.post(
        "/api/v1/shipments",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": title,
            "pickupLabel": pickup_label,
            "pickupAddress": f"Plot 10, {pickup_town}",
            "pickupTown": pickup_town,
            "pickupLat": pickup_lat,
            "pickupLng": pickup_lng,
            "dropLabel": drop_label,
            "dropAddress": "Autonagar, Vijayawada",
            "dropTown": "Vijayawada",
            "dropLat": drop_lat,
            "dropLng": drop_lng,
            "pickupWindowStart": "2026-11-29T07:00:00Z",
            "pickupWindowEnd": "2026-11-29T10:00:00Z",
            "deliveryDeadline": "2026-11-29T18:00:00Z",
            "priority": "normal",
            "submitImmediately": True,
            "cargo": {
                "description": title,
                "category": "agri_produce",
                "weightKg": 400,
                "lengthCm": 100,
                "widthCm": 100,
                "heightCm": 100,
                "packageCount": 10,
                "packageUnit": "bags",
                "isStackable": True,
                "requiresCoveredBody": True,
            },
        },
    )
    assert res.status_code == 201
    return res.json()


def _setup_assigned_booking(
    db_factory: sessionmaker[Session],
    client: TestClient,
    *,
    suffix: str,
    same_pickup: bool = False,
) -> dict:
    biz_a = _register(
        client, role="business", email=f"tba_{suffix}@rf.in", phone=f"+9198490{suffix}01", org=f"Mill A {suffix}"
    )
    biz_b = _register(
        client, role="business", email=f"tbb_{suffix}@rf.in", phone=f"+9198490{suffix}02", org=f"Mill B {suffix}"
    )
    trans = _register(
        client, role="transporter", email=f"ttr_{suffix}@rf.in", phone=f"+9198490{suffix}03", org=f"Fleet {suffix}"
    )
    drv = _register(
        client, role="driver", email=f"tdr_{suffix}@rf.in", phone=f"+9198490{suffix}04", org=f"DRV-{suffix}"
    )

    tok_a, tok_b, tok_t, tok_d = (
        biz_a["accessToken"],
        biz_b["accessToken"],
        trans["accessToken"],
        drv["accessToken"],
    )
    s_a = _create_shipment(
        client,
        tok_a,
        title=f"Chilli {suffix}",
        pickup_town="Guntur",
        pickup_label="Guntur Market",
        pickup_lat=16.3067,
        pickup_lng=80.4365,
    )
    s_b = _create_shipment(
        client,
        tok_b,
        title=f"Cotton {suffix}",
        pickup_town="Guntur" if same_pickup else "Tenali",
        pickup_label="Guntur Market" if same_pickup else "Tenali Yard",
        pickup_lat=16.3067 if same_pickup else 16.2428,
        pickup_lng=80.4365 if same_pickup else 80.6401,
    )
    veh = client.post(
        "/api/v1/vehicles",
        headers={"Authorization": f"Bearer {tok_t}"},
        json={
            "registrationNumber": f"AP07TR{suffix}1",
            "modelName": "Bolero",
            "vehicleType": "pickup_1_5t",
            "maxWeightKg": 1500,
            "maxVolumeM3": 8.0,
            "deckLengthFt": 9.0,
            "deckWidthFt": 5.2,
            "isCovered": True,
            "baseTown": "Guntur",
            "latitude": 16.3067,
            "longitude": 80.4365,
        },
    ).json()

    prop = client.post(
        "/api/v1/pooling",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"corridorName": f"Cor-{suffix}", "shipmentIds": [s_a["id"], s_b["id"]], "vehicleId": veh["id"]},
    ).json()
    for tok in (tok_a, tok_b):
        client.post(
            f"/api/v1/pooling/{prop['id']}/approve",
            headers={"Authorization": f"Bearer {tok}"},
            json={"proposalVersion": 1},
        )
    route = client.post(
        "/api/v1/routes/optimize", headers={"Authorization": f"Bearer {tok_a}"}, json={"proposal_id": prop["id"]}
    ).json()

    with db_factory() as db:
        t_prof = db.scalars(
            select(TransporterProfile).where(TransporterProfile.user_id == UUID(trans["user"]["id"]))
        ).one()
        d_prof = db.scalars(select(DriverProfile).where(DriverProfile.user_id == UUID(drv["user"]["id"]))).one()
        d_prof.transporter_id = t_prof.id
        db.commit()
        t_id, d_id = t_prof.id, d_prof.id

    bk = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"proposal_id": prop["id"], "route_plan_id": route["id"], "transporter_id": str(t_id)},
    ).json()
    client.post(f"/api/v1/bookings/{bk['id']}/accept", headers={"Authorization": f"Bearer {tok_t}"})
    client.post(
        f"/api/v1/bookings/{bk['id']}/assign",
        headers={"Authorization": f"Bearer {tok_t}"},
        json={"vehicle_id": veh["id"], "driver_id": str(d_id)},
    )
    return {
        "tok_a": tok_a,
        "tok_b": tok_b,
        "tok_t": tok_t,
        "tok_d": tok_d,
        "bk_id": bk["id"],
        "veh_id": veh["id"],
        "d_id": str(d_id),
        "s_a": s_a,
        "s_b": s_b,
        "route_id": route["id"],
    }


def test_separate_trip_creation_and_start_and_idempotency(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    db_factory, client = db_and_client
    ctx = _setup_assigned_booking(db_factory, client, suffix="01")

    # Business cannot create trip (403)
    forbidden = client.post(
        "/api/v1/trips",
        headers={"Authorization": f"Bearer {ctx['tok_a']}"},
        json={"booking_id": ctx["bk_id"]},
    )
    assert forbidden.status_code == 403

    # Driver creates scheduled trip with Idempotency-Key
    t_res = client.post(
        "/api/v1/trips",
        headers={"Authorization": f"Bearer {ctx['tok_d']}", "Idempotency-Key": "tr-cr-1"},
        json={"booking_id": ctx["bk_id"]},
    )
    assert t_res.status_code == 201
    trip = t_res.json()
    assert trip["status"] == "scheduled"
    assert trip["tracking_events"] == []

    # Idempotent replay
    t_rep = client.post(
        "/api/v1/trips",
        headers={"Authorization": f"Bearer {ctx['tok_d']}", "Idempotency-Key": "tr-cr-1"},
        json={"booking_id": ctx["bk_id"]},
    )
    assert t_rep.status_code == 201
    assert t_rep.json()["id"] == trip["id"]

    # Verify Booking, Vehicle, and DriverProfile are NOT in_progress / in_transit yet
    with db_factory() as db:
        bk = db.scalars(select(Booking).where(Booking.id == UUID(ctx["bk_id"]))).one()
        veh = db.scalars(select(Vehicle).where(Vehicle.id == UUID(ctx["veh_id"]))).one()
        drv = db.scalars(select(DriverProfile).where(DriverProfile.id == UUID(ctx["d_id"]))).one()
        assert bk.status == BookingStatus.ASSIGNED.value
        assert veh.status == VehicleStatus.ASSIGNED.value
        assert drv.status == "assigned"

    # Start trip -> atomic transition to en_route_to_pickup, Booking=in_progress, Vehicle/Driver=in_transit
    s_res = client.post(
        f"/api/v1/trips/{trip['id']}/start",
        headers={"Authorization": f"Bearer {ctx['tok_d']}", "Idempotency-Key": "tr-st-1"},
    )
    assert s_res.status_code == 200
    started = s_res.json()
    assert started["status"] == "en_route_to_pickup"
    assert len(started["tracking_events"]) == 1
    assert started["tracking_events"][0]["event_type"] == "trip_started"
    assert started["tracking_events"][0]["source"] == "driver_manual"
    assert started["tracking_events"][0]["is_live_gps"] is False

    with db_factory() as db:
        bk = db.scalars(select(Booking).where(Booking.id == UUID(ctx["bk_id"]))).one()
        veh = db.scalars(select(Vehicle).where(Vehicle.id == UUID(ctx["veh_id"]))).one()
        drv = db.scalars(select(DriverProfile).where(DriverProfile.id == UUID(ctx["d_id"]))).one()
        assert bk.status == BookingStatus.IN_PROGRESS.value
        assert veh.status == VehicleStatus.IN_TRANSIT.value
        assert drv.status == "in_transit"


def test_scheduled_trip_cancellation_and_started_trip_rejection(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    db_factory, client = db_and_client
    ctx = _setup_assigned_booking(db_factory, client, suffix="02")

    trip = client.post(
        "/api/v1/trips",
        headers={"Authorization": f"Bearer {ctx['tok_t']}"},
        json={"booking_id": ctx["bk_id"]},
    ).json()

    # Cancel scheduled trip -> cancels booking, releases vehicle/driver, restores shipments
    can = client.post(
        f"/api/v1/trips/{trip['id']}/cancel",
        headers={"Authorization": f"Bearer {ctx['tok_t']}"},
        json={"reason": "Vehicle maintenance needed"},
    )
    assert can.status_code == 200
    assert can.json()["status"] == "cancelled"

    with db_factory() as db:
        bk = db.scalars(select(Booking).where(Booking.id == UUID(ctx["bk_id"]))).one()
        veh = db.scalars(select(Vehicle).where(Vehicle.id == UUID(ctx["veh_id"]))).one()
        drv = db.scalars(select(DriverProfile).where(DriverProfile.id == UUID(ctx["d_id"]))).one()
        sa = db.scalars(select(Shipment).where(Shipment.id == UUID(ctx["s_a"]["id"]))).one()
        assert bk.status == BookingStatus.CANCELLED.value
        assert veh.status == VehicleStatus.AVAILABLE.value
        assert drv.status == "available"
        assert sa.status == "submitted"

    # Started trip cannot use normal /cancel
    ctx2 = _setup_assigned_booking(db_factory, client, suffix="03")
    trip2 = client.post(
        "/api/v1/trips",
        headers={"Authorization": f"Bearer {ctx2['tok_d']}"},
        json={"booking_id": ctx2["bk_id"]},
    ).json()
    client.post(f"/api/v1/trips/{trip2['id']}/start", headers={"Authorization": f"Bearer {ctx2['tok_d']}"})
    bad_cancel = client.post(
        f"/api/v1/trips/{trip2['id']}/cancel",
        headers={"Authorization": f"Bearer {ctx2['tok_t']}"},
        json={"reason": "Should fail"},
    )
    assert bad_cancel.status_code == 400
    assert bad_cancel.json()["code"] == "TRIP_ALREADY_STARTED"


def test_deterministic_stop_grouping_and_coalescing(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    db_factory, client = db_and_client
    ctx = _setup_assigned_booking(db_factory, client, suffix="04", same_pickup=True)

    # Reorder route stops so both pickups are consecutive (1, 2) and both deliveries are consecutive (3, 4)
    with db_factory() as db:
        r_stops = db.scalars(select(RouteStop).where(RouteStop.route_plan_id == UUID(ctx["route_id"]))).all()
        pickups = [s for s in r_stops if s.stop_type == "pickup"]
        deliveries = [s for s in r_stops if s.stop_type == "delivery"]
        for idx, s in enumerate([*pickups, *deliveries], start=1):
            s.stop_sequence = -(idx)
        db.flush()
        for idx, s in enumerate([*pickups, *deliveries], start=1):
            s.stop_sequence = idx
        db.commit()

    trip = client.post(
        "/api/v1/trips",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"booking_id": ctx["bk_id"]},
    ).json()

    # 2 pickups at same Guntur Market + 2 deliveries at same Vijayawada Hub -> 2 physical TripStops!
    assert len(trip["stops"]) == 2
    assert trip["stops"][0]["stop_sequence"] == 1
    assert len(trip["stops"][0]["stop_shipments"]) == 2
    assert {ss["action_type"] for ss in trip["stops"][0]["stop_shipments"]} == {"pickup"}
    assert trip["stops"][1]["stop_sequence"] == 2
    assert len(trip["stops"][1]["stop_shipments"]) == 2
    assert {ss["action_type"] for ss in trip["stops"][1]["stop_shipments"]} == {"delivery"}


def test_tracking_provenance_rate_limit_dedup_and_out_of_order(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    db_factory, client = db_and_client
    ctx = _setup_assigned_booking(db_factory, client, suffix="05")
    trip = client.post(
        "/api/v1/trips",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"booking_id": ctx["bk_id"]},
    ).json()
    client.post(f"/api/v1/trips/{trip['id']}/start", headers={"Authorization": f"Bearer {ctx['tok_d']}"})

    t_now = datetime.now(UTC)
    t_newer = (t_now - timedelta(seconds=10)).isoformat()
    t_older = (t_now - timedelta(minutes=5)).isoformat()

    # Provider abstractions: only ExternalGpsTrackingProvider sets is_live_gps=True
    sim_res = SimulatedDriverTrackingProvider().normalize_event(
        TrackingLocationInput(lat=16.31, lng=80.44, recorded_at=t_now)
    )
    assert sim_res.source.value == "simulated" and sim_res.is_live_gps is False
    gps_res = ExternalGpsTrackingProvider().normalize_event(
        TrackingLocationInput(lat=16.31, lng=80.44, recorded_at=t_now)
    )
    assert gps_res.source.value == "gps_provider" and gps_res.is_live_gps is True

    # Newer ping via driver API -> source=driver_manual, is_live_gps=False
    p1 = client.post(
        f"/api/v1/trips/{trip['id']}/tracking",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"lat": 16.40, "lng": 80.50, "recorded_at": t_newer},
    )
    assert p1.status_code == 201
    assert p1.json()["source"] == "driver_manual"
    assert p1.json()["is_live_gps"] is False

    # Immediate second ping within rate-limit window -> 429
    p_rate = client.post(
        f"/api/v1/trips/{trip['id']}/tracking",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"lat": 16.41, "lng": 80.51, "recorded_at": t_now.isoformat()},
    )
    assert p_rate.status_code == 429
    assert p_rate.json()["code"] == "TRACKING_RATE_LIMITED"

    # Backdate p1.received_at to bypass rate limit and test duplicate & out-of-order
    from app.models.trip import TrackingEvent

    with db_factory() as db:
        ev = db.scalars(select(TrackingEvent).where(TrackingEvent.id == UUID(p1.json()["id"]))).one()
        ev.received_at = t_now - timedelta(seconds=30)
        db.commit()

    # Exact duplicate (trip_id, event_type, recorded_at, source) -> 409
    p_dup = client.post(
        f"/api/v1/trips/{trip['id']}/tracking",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"lat": 16.40, "lng": 80.50, "recorded_at": t_newer},
    )
    assert p_dup.status_code == 409
    assert p_dup.json()["code"] == "DUPLICATE_TRACKING_EVENT"

    # Out-of-order older ping -> persisted, but Trip.current_lat stays at newer 16.40
    p_old = client.post(
        f"/api/v1/trips/{trip['id']}/tracking",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"lat": 16.32, "lng": 80.45, "recorded_at": t_older},
    )
    assert p_old.status_code == 201
    fetched = client.get(f"/api/v1/trips/{trip['id']}", headers={"Authorization": f"Bearer {ctx['tok_a']}"}).json()
    assert fetched["current_lat"] == 16.40
    assert fetched["current_lng"] == 80.50


def test_driver_scheduled_trip_cancellation_and_booking_cancel_isolation(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    db_factory, client = db_and_client
    ctx = _setup_assigned_booking(db_factory, client, suffix="06")

    # Driver cannot cancel booking directly
    drv_bk_cancel = client.post(
        f"/api/v1/bookings/{ctx['bk_id']}/cancel",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"reason": "Direct booking cancel"},
    )
    assert drv_bk_cancel.status_code == 403

    trip = client.post(
        "/api/v1/trips",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"booking_id": ctx["bk_id"]},
    ).json()

    # Assigned driver cancels scheduled trip -> succeeds and releases resources
    can = client.post(
        f"/api/v1/trips/{trip['id']}/cancel",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"reason": "Driver unavailable"},
    )
    assert can.status_code == 200
    assert can.json()["status"] == "cancelled"

    with db_factory() as db:
        bk = db.scalars(select(Booking).where(Booking.id == UUID(ctx["bk_id"]))).one()
        assert bk.status == BookingStatus.CANCELLED.value
        assert all(not s.is_active for s in bk.shipment_snapshots)


def test_non_consecutive_colocated_stops_and_invalid_route_rejection(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    db_factory, client = db_and_client
    ctx = _setup_assigned_booking(db_factory, client, suffix="07")

    # Make s_a's delivery co-located with s_a's pickup, separated by s_b's pickup/delivery:
    # [s_a pickup @ Guntur Market, s_b pickup @ Tenali Yard, s_a delivery @ Guntur Market, s_b delivery @ Hub]
    with db_factory() as db:
        r_stops = db.scalars(select(RouteStop).where(RouteStop.route_plan_id == UUID(ctx["route_id"]))).all()
        sa_pick = next(s for s in r_stops if str(s.shipment_id) == ctx["s_a"]["id"] and s.stop_type == "pickup")
        sb_pick = next(s for s in r_stops if str(s.shipment_id) == ctx["s_b"]["id"] and s.stop_type == "pickup")
        sa_drop = next(s for s in r_stops if str(s.shipment_id) == ctx["s_a"]["id"] and s.stop_type == "delivery")
        sb_drop = next(s for s in r_stops if str(s.shipment_id) == ctx["s_b"]["id"] and s.stop_type == "delivery")
        sa_drop.location_name = sa_pick.location_name
        sa_drop.lat = sa_pick.lat
        sa_drop.lng = sa_pick.lng
        ordered = [sa_pick, sb_pick, sa_drop, sb_drop]
        for idx, s in enumerate(ordered, start=1):
            s.stop_sequence = -idx
        db.flush()
        for idx, s in enumerate(ordered, start=1):
            s.stop_sequence = idx
        db.commit()

    trip = client.post(
        "/api/v1/trips",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"booking_id": ctx["bk_id"]},
    ).json()
    # Non-consecutive co-located stops must NOT be merged -> 4 distinct TripStops
    assert len(trip["stops"]) == 4

    # RoutePlan with mismatched proposal_version rejected
    ctx2 = _setup_assigned_booking(db_factory, client, suffix="08")
    from app.models.routing import RoutePlan

    with db_factory() as db:
        rp = db.scalars(select(RoutePlan).where(RoutePlan.id == UUID(ctx2["route_id"]))).one()
        rp.proposal_version = 99
        db.commit()

    bad_rp = client.post(
        "/api/v1/trips",
        headers={"Authorization": f"Bearer {ctx2['tok_d']}"},
        json={"booking_id": ctx2["bk_id"]},
    )
    assert bad_rp.status_code == 400
    assert bad_rp.json()["code"] == "STALE_ROUTE_PLAN"


def test_trip_cross_actor_isolation_spoofing_and_validation(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    db_factory, client = db_and_client
    ctx = _setup_assigned_booking(db_factory, client, suffix="09")
    other_drv = _register(client, role="driver", email="odrv_09@rf.in", phone="+919849009991", org="ODRV")
    other_biz = _register(client, role="business", email="obiz_09@rf.in", phone="+919849009992", org="OBiz")

    trip = client.post(
        "/api/v1/trips",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"booking_id": ctx["bk_id"]},
    ).json()

    # Duplicate active trip for same booking -> 409
    dup_trip = client.post(
        "/api/v1/trips",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"booking_id": ctx["bk_id"]},
    )
    assert dup_trip.status_code == 409
    assert dup_trip.json()["code"] == "TRIP_ALREADY_ACTIVE"

    # Unrelated driver and unrelated business cannot view or start trip
    assert (
        client.get(
            f"/api/v1/trips/{trip['id']}", headers={"Authorization": f"Bearer {other_drv['accessToken']}"}
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/trips/{trip['id']}", headers={"Authorization": f"Bearer {other_biz['accessToken']}"}
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/trips/{trip['id']}/start", headers={"Authorization": f"Bearer {other_drv['accessToken']}"}
        ).status_code
        == 403
    )

    # Start trip + idempotent replay (no duplicate trip_started event)
    st1 = client.post(
        f"/api/v1/trips/{trip['id']}/start",
        headers={"Authorization": f"Bearer {ctx['tok_d']}", "Idempotency-Key": "st-iso-1"},
    )
    st2 = client.post(
        f"/api/v1/trips/{trip['id']}/start",
        headers={"Authorization": f"Bearer {ctx['tok_d']}", "Idempotency-Key": "st-iso-1"},
    )
    assert st1.status_code == 200 and st2.status_code == 200
    assert len(st2.json()["tracking_events"]) == 1

    # Client cannot spoof source or is_live_gps
    spoof = client.post(
        f"/api/v1/trips/{trip['id']}/tracking",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"lat": 16.4, "lng": 80.5, "source": "gps_provider", "is_live_gps": True},
    )
    assert spoof.status_code == 201
    assert spoof.json()["source"] == "driver_manual"
    assert spoof.json()["is_live_gps"] is False

    # Future recorded_at (>5 min) rejected -> 400; invalid lat -> 422
    future_ts = (datetime.now(UTC) + timedelta(minutes=10)).isoformat()
    bad_ts = client.post(
        f"/api/v1/trips/{trip['id']}/tracking",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"lat": 16.4, "lng": 80.5, "recorded_at": future_ts},
    )
    assert bad_ts.status_code == 400
    assert bad_ts.json()["code"] == "INVALID_RECORDED_AT"

    bad_lat = client.post(
        f"/api/v1/trips/{trip['id']}/tracking",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
        json={"lat": 95.0, "lng": 80.5},
    )
    assert bad_lat.status_code == 422
