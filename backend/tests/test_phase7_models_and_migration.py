import importlib.util
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models.booking import Booking, BookingShipment, BookingStatus
from app.models.logistics import Shipment, ShipmentCargo, ShipmentStatus
from app.models.pooling import PoolingProposal, ProposalStatus
from app.models.profile import Business, DriverProfile, TransporterProfile
from app.models.routing import RoutePlan
from app.models.trip import (
    DeliveryProof,
    PodVerificationStatus,
    RecoveryAction,
    RecoveryRecordStatus,
    ShipmentCustodyRecovery,
    TrackingEvent,
    TrackingSource,
    Trip,
    TripStatus,
    TripStop,
    TripStopShipment,
)
from app.models.user import User, UserRole


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


def _seed_core_entities(db: Session) -> dict:
    now = datetime.now(UTC)
    biz_user = User(
        full_name="Biz Owner",
        email=f"biz_{uuid4().hex[:6]}@rf.in",
        phone=f"+919848{uuid4().int % 10**6:06d}",
        password_hash="hash",
        role=UserRole.BUSINESS.value,
    )
    trans_user = User(
        full_name="Trans Owner",
        email=f"tr_{uuid4().hex[:6]}@rf.in",
        phone=f"+919847{uuid4().int % 10**6:06d}",
        password_hash="hash",
        role=UserRole.TRANSPORTER.value,
    )
    drv_user = User(
        full_name="Driver User",
        email=f"dr_{uuid4().hex[:6]}@rf.in",
        phone=f"+919846{uuid4().int % 10**6:06d}",
        password_hash="hash",
        role=UserRole.DRIVER.value,
    )
    db.add_all([biz_user, trans_user, drv_user])
    db.flush()

    biz = Business(
        owner_user_id=biz_user.id,
        name="Mill A",
        address_line="Plot 1",
        town="Guntur",
        district="Guntur",
        pincode="522001",
    )
    trans = TransporterProfile(
        user_id=trans_user.id,
        company_name="Fleet A",
        base_town="Guntur",
    )
    db.add_all([biz, trans])
    db.flush()

    drv = DriverProfile(
        user_id=drv_user.id,
        transporter_id=trans.id,
        license_number="AP07DRV1",
        home_town="Guntur",
    )
    shp = Shipment(
        reference_code=f"SHP-{uuid4().hex[:6]}",
        business_id=biz.id,
        title="Chilli Bags",
        pickup_label="Guntur Yard",
        pickup_address="Market",
        pickup_town="Guntur",
        pickup_lat=16.3067,
        pickup_lng=80.4365,
        drop_label="Vijayawada Hub",
        drop_address="Autonagar",
        drop_town="Vijayawada",
        drop_lat=16.5062,
        drop_lng=80.6480,
        pickup_window_start=now,
        pickup_window_end=now + timedelta(hours=3),
        delivery_deadline=now + timedelta(hours=8),
        estimated_solo_cost_inr=1500.0,
        status=ShipmentStatus.BOOKED.value,
    )
    db.add_all([drv, shp])
    db.flush()

    db.add(
        ShipmentCargo(
            shipment_id=shp.id,
            description="Chilli",
            category="agri_produce",
            weight_kg=400,
            volume_m3=1.0,
            length_cm=100,
            width_cm=100,
            height_cm=100,
            package_count=10,
            package_unit="bags",
        )
    )
    prop = PoolingProposal(
        code=f"PP-{uuid4().hex[:6]}",
        corridor_name="Guntur-Vijayawada",
        created_by_user_id=biz_user.id,
        status=ProposalStatus.APPROVED.value,
        total_weight_kg=400,
        total_volume_m3=1.0,
        expires_at=now + timedelta(days=1),
    )
    db.add(prop)
    db.flush()

    route = RoutePlan(
        proposal_id=prop.id,
        proposal_version=1,
        created_by_user_id=biz_user.id,
        optimization_status="feasible",
        routing_provider_name="haversine",
        distance_source="geographical_approximation",
        total_distance_km=35.0,
        total_duration_min=60,
        total_pooled_cost_paise=120000,
    )
    db.add(route)
    db.flush()
    db.commit()
    return {
        "biz_user": biz_user,
        "trans_user": trans_user,
        "drv_user": drv_user,
        "trans": trans,
        "drv": drv,
        "shp": shp,
        "prop": prop,
        "route": route,
    }


def test_booking_type_and_ref_check_constraints(db_session: Session) -> None:
    ctx = _seed_core_entities(db_session)

    # Invalid booking_type rejected
    bad_type = Booking(
        booking_code="RF-BAD-1",
        booking_type="invalid_type",
        proposal_id=ctx["prop"].id,
        route_plan_id=ctx["route"].id,
        transporter_id=ctx["trans"].id,
        created_by_user_id=ctx["biz_user"].id,
        total_pooled_cost_paise=1000,
    )
    db_session.add(bad_type)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Pooled booking missing route_plan_id rejected
    bad_pooled = Booking(
        booking_code="RF-BAD-2",
        booking_type="pooled",
        proposal_id=ctx["prop"].id,
        route_plan_id=None,
        transporter_id=ctx["trans"].id,
        created_by_user_id=ctx["biz_user"].id,
        total_pooled_cost_paise=1000,
    )
    db_session.add(bad_pooled)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Recovery booking with proposal_id set rejected
    bad_recovery = Booking(
        booking_code="RF-BAD-3",
        booking_type="recovery",
        proposal_id=ctx["prop"].id,
        route_plan_id=None,
        source_recovery_id=uuid4(),
        transporter_id=ctx["trans"].id,
        created_by_user_id=ctx["trans_user"].id,
        total_pooled_cost_paise=0,
    )
    db_session.add(bad_recovery)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_active_booking_per_shipment_partial_unique_index(db_session: Session) -> None:
    ctx = _seed_core_entities(db_session)
    bk1 = Booking(
        booking_code="RF-ACT-1",
        booking_type="pooled",
        proposal_id=ctx["prop"].id,
        route_plan_id=ctx["route"].id,
        transporter_id=ctx["trans"].id,
        created_by_user_id=ctx["biz_user"].id,
        status=BookingStatus.CANCELLED.value,
        total_pooled_cost_paise=1000,
    )
    bk2 = Booking(
        booking_code="RF-ACT-2",
        booking_type="pooled",
        proposal_id=ctx["prop"].id,
        route_plan_id=ctx["route"].id,
        transporter_id=ctx["trans"].id,
        created_by_user_id=ctx["biz_user"].id,
        status=BookingStatus.ACCEPTED.value,
        total_pooled_cost_paise=1000,
    )
    bk3 = Booking(
        booking_code="RF-ACT-3",
        booking_type="pooled",
        proposal_id=ctx["prop"].id,
        route_plan_id=ctx["route"].id,
        transporter_id=ctx["trans"].id,
        created_by_user_id=ctx["biz_user"].id,
        status=BookingStatus.REJECTED.value,
        total_pooled_cost_paise=1000,
    )
    db_session.add_all([bk1, bk2, bk3])
    db_session.flush()

    # Inactive historical + one active row allowed
    db_session.add_all(
        [
            BookingShipment(booking_id=bk1.id, shipment_id=ctx["shp"].id, is_active=False),
            BookingShipment(booking_id=bk2.id, shipment_id=ctx["shp"].id, is_active=True),
        ]
    )
    db_session.flush()

    # Second is_active=True for same shipment_id rejected by uq_active_booking_per_shipment
    db_session.add(BookingShipment(booking_id=bk3.id, shipment_id=ctx["shp"].id, is_active=True))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_recovery_pod_and_tracking_unique_constraints(db_session: Session) -> None:
    from app.models.logistics import Vehicle

    ctx = _seed_core_entities(db_session)
    now = datetime.now(UTC)
    veh = Vehicle(
        transporter_id=ctx["trans"].id,
        registration_number="AP07P7001",
        model_name="Bolero",
        vehicle_type="pickup_1_5t",
        max_weight_kg=1500,
        max_volume_m3=8.0,
        available_weight_kg=1500,
        available_volume_m3=8.0,
        deck_length_ft=9.0,
        deck_width_ft=5.2,
        base_town="Guntur",
    )
    bk = Booking(
        booking_code="RF-BK-P7",
        booking_type="pooled",
        proposal_id=ctx["prop"].id,
        route_plan_id=ctx["route"].id,
        transporter_id=ctx["trans"].id,
        created_by_user_id=ctx["biz_user"].id,
        status=BookingStatus.INTERRUPTED.value,
        total_pooled_cost_paise=1000,
    )
    db_session.add_all([veh, bk])
    db_session.flush()

    trip = Trip(
        trip_code="RF-TR-001",
        booking_id=bk.id,
        route_plan_id=ctx["route"].id,
        vehicle_id=veh.id,
        driver_id=ctx["drv"].id,
        transporter_id=ctx["trans"].id,
        status=TripStatus.INTERRUPTED.value,
        scheduled_at=now,
    )
    db_session.add(trip)
    db_session.flush()

    stop = TripStop(
        trip_id=trip.id,
        stop_sequence=1,
        location_name="Vijayawada Hub",
        lat=16.5062,
        lng=80.6480,
        planned_arrival_min=60,
        planned_departure_min=75,
        service_duration_min=15,
    )
    db_session.add(stop)
    db_session.flush()

    tss = TripStopShipment(
        trip_id=trip.id,
        trip_stop_id=stop.id,
        shipment_id=ctx["shp"].id,
        action_type="delivery",
    )
    db_session.add(tss)
    db_session.flush()

    # POD revisions: rev 1 (is_latest=False) + rev 2 (is_latest=True) allowed; two is_latest=True blocked
    pod1 = DeliveryProof(
        trip_id=trip.id,
        trip_stop_shipment_id=tss.id,
        shipment_id=ctx["shp"].id,
        revision_number=1,
        is_latest=False,
        recipient_name="Receiver 1",
        verification_status=PodVerificationStatus.REJECTED.value,
        submitted_by_user_id=ctx["drv_user"].id,
        submitted_at=now,
    )
    pod2 = DeliveryProof(
        trip_id=trip.id,
        trip_stop_shipment_id=tss.id,
        shipment_id=ctx["shp"].id,
        revision_number=2,
        is_latest=True,
        recipient_name="Receiver 2",
        verification_status=PodVerificationStatus.SUBMITTED.value,
        submitted_by_user_id=ctx["drv_user"].id,
        submitted_at=now,
    )
    db_session.add_all([pod1, pod2])
    db_session.flush()

    pod3_conflict = DeliveryProof(
        trip_id=trip.id,
        trip_stop_shipment_id=tss.id,
        shipment_id=ctx["shp"].id,
        revision_number=3,
        is_latest=True,
        recipient_name="Receiver 3",
        submitted_by_user_id=ctx["drv_user"].id,
        submitted_at=now,
    )
    db_session.add(pod3_conflict)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Tracking dedup: duplicate (trip_id, event_type, recorded_at, source) blocked
    ev1 = TrackingEvent(
        trip_id=trip.id,
        recorded_by_user_id=ctx["drv_user"].id,
        event_type="location_ping",
        lat=16.4,
        lng=80.5,
        source=TrackingSource.DRIVER_MANUAL.value,
        is_live_gps=False,
        recorded_at=now,
        received_at=now,
    )
    db_session.add(ev1)
    db_session.flush()
    ev_dup = TrackingEvent(
        trip_id=trip.id,
        recorded_by_user_id=ctx["drv_user"].id,
        event_type="location_ping",
        lat=16.4,
        lng=80.5,
        source=TrackingSource.DRIVER_MANUAL.value,
        is_live_gps=False,
        recorded_at=now,
        received_at=now + timedelta(seconds=1),
    )
    db_session.add(ev_dup)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Recovery attempts: rejected attempt 1 preserved, followed by accepted attempt 2; second finalized blocked
    rec1 = ShipmentCustodyRecovery(
        trip_id=trip.id,
        shipment_id=ctx["shp"].id,
        attempt_number=1,
        recovery_action=RecoveryAction.TRANSFERRED_TO_TRANSPORTER.value,
        recovery_status=RecoveryRecordStatus.REJECTED.value,
        previous_shipment_status="in_transit",
        resulting_shipment_status="in_transit",
        actor_user_id=ctx["trans_user"].id,
        receiving_transporter_id=ctx["trans"].id,
        notes="Rejected attempt 1",
        reconciled_at=now,
    )
    rec2 = ShipmentCustodyRecovery(
        trip_id=trip.id,
        shipment_id=ctx["shp"].id,
        attempt_number=2,
        recovery_action=RecoveryAction.RETURNED_TO_ORIGIN.value,
        recovery_status=RecoveryRecordStatus.FINALIZED.value,
        previous_shipment_status="in_transit",
        resulting_shipment_status="returned",
        actor_user_id=ctx["trans_user"].id,
        notes="Returned on attempt 2",
        reconciled_at=now,
    )
    db_session.add_all([rec1, rec2])
    db_session.flush()

    rec3_conflict = ShipmentCustodyRecovery(
        trip_id=trip.id,
        shipment_id=ctx["shp"].id,
        attempt_number=3,
        recovery_action=RecoveryAction.RETURNED_TO_ORIGIN.value,
        recovery_status=RecoveryRecordStatus.FINALIZED.value,
        previous_shipment_status="in_transit",
        resulting_shipment_status="returned",
        actor_user_id=ctx["trans_user"].id,
        notes="Duplicate finalized",
        reconciled_at=now,
    )
    db_session.add(rec3_conflict)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_migration_0009_preflight_and_downgrade_safeguards() -> None:
    mig_path = (
        Path(__file__).resolve().parents[1] / "migrations" / "versions" / "20261128_0009_trips_tracking_and_pod.py"
    )
    spec = importlib.util.spec_from_file_location("mig_0009", mig_path)
    assert spec is not None and spec.loader is not None
    mig_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mig_mod)

    engine = create_engine("sqlite+pysqlite:///:memory:")
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE bookings ("
                "id TEXT PRIMARY KEY, booking_code TEXT, booking_type TEXT, "
                "proposal_id TEXT, route_plan_id TEXT, status TEXT, created_at TEXT)"
            )
        )
        conn.execute(
            text(
                "CREATE TABLE booking_shipments ("
                "id TEXT PRIMARY KEY, booking_id TEXT, shipment_id TEXT, is_active BOOLEAN)"
            )
        )

        # Clean data: 1 active + 1 cancelled(is_active=False) for S001
        conn.execute(
            text(
                "INSERT INTO bookings VALUES "
                "('B001', 'RF-B001', 'pooled', 'P1', 'R1', 'accepted', '2026-11-28'), "
                "('B002', 'RF-B002', 'pooled', 'P2', 'R2', 'cancelled', '2026-11-28')"
            )
        )
        conn.execute(
            text("INSERT INTO booking_shipments VALUES ('BS1', 'B001', 'S001', 1), ('BS2', 'B002', 'S001', 0)")
        )

        ctx = MigrationContext.configure(conn)
        with Operations.context(ctx):
            mig_mod._run_active_shipment_preflight_check()
            mig_mod._run_downgrade_recovery_booking_check()

        # Conflicting legacy data: B002 also active for S001
        conn.execute(text("UPDATE bookings SET status = 'assigned' WHERE id = 'B002'"))
        conn.execute(text("UPDATE booking_shipments SET is_active = 1 WHERE id = 'BS2'"))

        with Operations.context(ctx):
            with pytest.raises(RuntimeError) as exc_pre:
                mig_mod._run_active_shipment_preflight_check()
        msg = str(exc_pre.value)
        assert "S001" in msg
        assert "B001" in msg and "B002" in msg

        # Verify historical rows were NOT modified or deleted
        count = conn.execute(
            text("SELECT COUNT(*) FROM booking_shipments WHERE is_active = 1 AND shipment_id = 'S001'")
        ).scalar()
        assert count == 2

        # Downgrade safeguard: recovery booking present -> RuntimeError
        conn.execute(
            text("INSERT INTO bookings VALUES ('B_REC', 'RF-REC-1', 'recovery', NULL, NULL, 'accepted', '2026-11-28')")
        )
        with Operations.context(ctx):
            with pytest.raises(RuntimeError) as exc_down:
                mig_mod._run_downgrade_recovery_booking_check()
        assert "RF-REC-1" in str(exc_down.value)
