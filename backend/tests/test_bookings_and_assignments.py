import json
from collections.abc import Generator
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.booking import Booking, BookingStatus
from app.models.logistics import Shipment, ShipmentStatus, ShipmentStatusHistory
from app.models.pooling import AuditLog
from app.models.profile import Business, BusinessMember, DriverProfile, TransporterProfile
from app.models.user import User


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
    pickup_lat: float,
    pickup_lng: float,
    weight_kg: float = 400,
) -> dict:
    res = client.post(
        "/api/v1/shipments",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": title,
            "pickupLabel": f"{pickup_town} Yard",
            "pickupAddress": f"Plot 10, {pickup_town} Market",
            "pickupTown": pickup_town,
            "pickupLat": pickup_lat,
            "pickupLng": pickup_lng,
            "dropLabel": "Vijayawada Hub",
            "dropAddress": "Autonagar, Vijayawada",
            "dropTown": "Vijayawada",
            "dropLat": 16.5062,
            "dropLng": 80.648,
            "pickupWindowStart": "2026-11-29T07:00:00Z",
            "pickupWindowEnd": "2026-11-29T10:00:00Z",
            "deliveryDeadline": "2026-11-29T18:00:00Z",
            "priority": "normal",
            "submitImmediately": True,
            "cargo": {
                "description": title,
                "category": "agri_produce",
                "weightKg": weight_kg,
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


def _create_vehicle(
    client: TestClient,
    token: str,
    *,
    reg: str,
    max_weight_kg: float = 1500,
    is_covered: bool = True,
) -> dict:
    res = client.post(
        "/api/v1/vehicles",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "registrationNumber": reg,
            "modelName": "Mahindra Bolero Pickup",
            "vehicleType": "pickup_1_5t",
            "maxWeightKg": max_weight_kg,
            "maxVolumeM3": 8.0,
            "deckLengthFt": 9.0,
            "deckWidthFt": 5.2,
            "isCovered": is_covered,
            "baseTown": "Guntur",
            "latitude": 16.3067,
            "longitude": 80.4365,
        },
    )
    assert res.status_code == 201
    return res.json()


def _setup_approved_route(
    client: TestClient,
    *,
    suffix: str,
) -> dict:
    biz_a = _register(
        client, role="business", email=f"ba_{suffix}@rf.in", phone=f"+9198483{suffix}01", org=f"Mill A {suffix}"
    )
    biz_b = _register(
        client, role="business", email=f"bb_{suffix}@rf.in", phone=f"+9198483{suffix}02", org=f"Mill B {suffix}"
    )
    trans = _register(
        client, role="transporter", email=f"tr_{suffix}@rf.in", phone=f"+9198483{suffix}03", org=f"Fleet {suffix}"
    )
    drv = _register(client, role="driver", email=f"dr_{suffix}@rf.in", phone=f"+9198483{suffix}04", org=f"DRV-{suffix}")

    tok_a = biz_a["accessToken"]
    tok_b = biz_b["accessToken"]
    tok_t = trans["accessToken"]
    tok_d = drv["accessToken"]

    s_a = _create_shipment(
        client, tok_a, title=f"Chilli {suffix}", pickup_town="Guntur", pickup_lat=16.3067, pickup_lng=80.4365
    )
    s_b = _create_shipment(
        client, tok_b, title=f"Cotton {suffix}", pickup_town="Tenali", pickup_lat=16.2428, pickup_lng=80.6401
    )
    veh = _create_vehicle(client, tok_t, reg=f"AP07BK{suffix}1")

    prop = client.post(
        "/api/v1/pooling",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={
            "corridorName": f"Corridor-{suffix}",
            "shipmentIds": [s_a["id"], s_b["id"]],
            "vehicleId": veh["id"],
        },
    )
    assert prop.status_code == 201
    proposal_id = prop.json()["id"]

    for tok in (tok_a, tok_b):
        app_res = client.post(
            f"/api/v1/pooling/{proposal_id}/approve",
            headers={"Authorization": f"Bearer {tok}"},
            json={"proposalVersion": 1},
        )
        assert app_res.status_code == 200

    route_res = client.post(
        "/api/v1/routes/optimize",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"proposal_id": proposal_id},
    )
    assert route_res.status_code == 201
    return {
        "tok_a": tok_a,
        "tok_b": tok_b,
        "tok_t": tok_t,
        "tok_d": tok_d,
        "user_a": UUID(biz_a["user"]["id"]),
        "user_b": UUID(biz_b["user"]["id"]),
        "user_t": UUID(trans["user"]["id"]),
        "user_d": UUID(drv["user"]["id"]),
        "s_a": s_a,
        "s_b": s_b,
        "veh": veh,
        "proposal_id": proposal_id,
        "route_id": route_res.json()["id"],
    }


def _link_driver_to_transporter(
    db_factory: sessionmaker[Session], driver_user_id: UUID, transporter_user_id: UUID
) -> tuple[UUID, UUID]:
    with db_factory() as db:
        trans = db.scalars(select(TransporterProfile).where(TransporterProfile.user_id == transporter_user_id)).one()
        drv = db.scalars(select(DriverProfile).where(DriverProfile.user_id == driver_user_id)).one()
        drv.transporter_id = trans.id
        db.commit()
        return trans.id, drv.id


def test_booking_creation_preconditions_and_in_progress_uniqueness(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    db_factory, client = db_and_client
    ctx = _setup_approved_route(client, suffix="01")
    trans2 = _register(client, role="transporter", email="tr2_01@rf.in", phone="+919848399001", org="Fleet 2")

    with db_factory() as db:
        t1 = db.scalars(select(TransporterProfile).where(TransporterProfile.user_id == ctx["user_t"])).one()
        t2 = db.scalars(
            select(TransporterProfile).where(TransporterProfile.user_id == UUID(trans2["user"]["id"]))
        ).one()
        t1_id, t2_id = t1.id, t2.id

    # Create booking for t1
    bk_res = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_a']}"},
        json={
            "proposal_id": ctx["proposal_id"],
            "route_plan_id": ctx["route_id"],
            "transporter_id": str(t1_id),
        },
    )
    assert bk_res.status_code == 201
    bk_id = bk_res.json()["id"]
    assert bk_res.json()["status"] == "pending_acceptance"

    # Second active booking for same proposal -> 409
    dup_res = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_b']}"},
        json={
            "proposal_id": ctx["proposal_id"],
            "route_plan_id": ctx["route_id"],
            "transporter_id": str(t2_id),
        },
    )
    assert dup_res.status_code == 409
    assert dup_res.json()["code"] == "BOOKING_ALREADY_ACTIVE"

    # Reject first booking -> terminal, allows booking t2
    rej_res = client.post(
        f"/api/v1/bookings/{bk_id}/reject",
        headers={"Authorization": f"Bearer {ctx['tok_t']}"},
        json={"reason": "Fleet unavailable"},
    )
    assert rej_res.status_code == 200
    assert rej_res.json()["status"] == "rejected"

    bk2_res = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_a']}"},
        json={
            "proposal_id": ctx["proposal_id"],
            "route_plan_id": ctx["route_id"],
            "transporter_id": str(t2_id),
        },
    )
    assert bk2_res.status_code == 201
    bk2_id = bk2_res.json()["id"]

    # Future-proof: in_progress booking blocks creating another active booking for same proposal
    with db_factory() as db:
        bk2 = db.scalars(select(Booking).where(Booking.id == UUID(bk2_id))).one()
        bk2.status = BookingStatus.IN_PROGRESS.value
        db.commit()

    blocked_res = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_a']}"},
        json={
            "proposal_id": ctx["proposal_id"],
            "route_plan_id": ctx["route_id"],
            "transporter_id": str(t1_id),
        },
    )
    assert blocked_res.status_code == 409
    assert blocked_res.json()["code"] == "BOOKING_ALREADY_ACTIVE"


def test_concurrent_vehicle_and_driver_assignment_conflicts(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    db_factory, client = db_and_client
    ctx1 = _setup_approved_route(client, suffix="02")
    ctx2 = _setup_approved_route(client, suffix="03")
    t1_id, d1_id = _link_driver_to_transporter(db_factory, ctx1["user_d"], ctx1["user_t"])
    _, d2_id = _link_driver_to_transporter(db_factory, ctx2["user_d"], ctx1["user_t"])
    veh_other_trans = _create_vehicle(client, ctx2["tok_t"], reg="AP07OTHER2")
    veh_open = _create_vehicle(client, ctx1["tok_t"], reg="AP07OPEN02", is_covered=False)
    veh2_t1 = _create_vehicle(client, ctx1["tok_t"], reg="AP07T1V202")

    bk1 = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx1['tok_a']}"},
        json={"proposal_id": ctx1["proposal_id"], "route_plan_id": ctx1["route_id"], "transporter_id": str(t1_id)},
    ).json()
    bk2 = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx2['tok_a']}"},
        json={"proposal_id": ctx2["proposal_id"], "route_plan_id": ctx2["route_id"], "transporter_id": str(t1_id)},
    ).json()

    assert (
        client.post(
            f"/api/v1/bookings/{bk1['id']}/accept", headers={"Authorization": f"Bearer {ctx1['tok_t']}"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/bookings/{bk2['id']}/accept", headers={"Authorization": f"Bearer {ctx1['tok_t']}"}
        ).status_code
        == 200
    )

    # Cross-transporter vehicle rejected
    cross_veh = client.post(
        f"/api/v1/bookings/{bk1['id']}/assign",
        headers={"Authorization": f"Bearer {ctx1['tok_t']}"},
        json={"vehicle_id": veh_other_trans["id"], "driver_id": str(d1_id)},
    )
    assert cross_veh.status_code == 403
    assert cross_veh.json()["code"] == "TRANSPORTER_VEHICLE_MISMATCH"

    # Uncovered vehicle rejected
    uncovered = client.post(
        f"/api/v1/bookings/{bk1['id']}/assign",
        headers={"Authorization": f"Bearer {ctx1['tok_t']}"},
        json={"vehicle_id": veh_open["id"], "driver_id": str(d1_id)},
    )
    assert uncovered.status_code == 400
    assert uncovered.json()["code"] == "COVERED_BODY_REQUIRED"

    # Assign veh1 + d1 to bk1
    assign1 = client.post(
        f"/api/v1/bookings/{bk1['id']}/assign",
        headers={"Authorization": f"Bearer {ctx1['tok_t']}"},
        json={"vehicle_id": ctx1["veh"]["id"], "driver_id": str(d1_id)},
    )
    assert assign1.status_code == 200
    assert assign1.json()["status"] == "assigned"

    # Attempt to assign same vehicle to bk2 -> 409
    dup_veh = client.post(
        f"/api/v1/bookings/{bk2['id']}/assign",
        headers={"Authorization": f"Bearer {ctx1['tok_t']}"},
        json={"vehicle_id": ctx1["veh"]["id"], "driver_id": str(d2_id)},
    )
    assert dup_veh.status_code == 409
    assert dup_veh.json()["code"] == "VEHICLE_ALREADY_ASSIGNED"

    # Attempt to assign same driver to bk2 with a different vehicle -> 409
    dup_drv = client.post(
        f"/api/v1/bookings/{bk2['id']}/assign",
        headers={"Authorization": f"Bearer {ctx1['tok_t']}"},
        json={"vehicle_id": veh2_t1["id"], "driver_id": str(d1_id)},
    )
    assert dup_drv.status_code == 409
    assert dup_drv.json()["code"] == "DRIVER_ALREADY_ASSIGNED"


def test_reassignment_rollback_and_resource_restoration(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    db_factory, client = db_and_client
    ctx1 = _setup_approved_route(client, suffix="04")
    ctx2 = _setup_approved_route(client, suffix="05")
    t1_id, d1_id = _link_driver_to_transporter(db_factory, ctx1["user_d"], ctx1["user_t"])
    _, d2_id = _link_driver_to_transporter(db_factory, ctx2["user_d"], ctx1["user_t"])
    veh_b = _create_vehicle(client, ctx1["tok_t"], reg="AP07REAS01")
    veh_c = _create_vehicle(client, ctx1["tok_t"], reg="AP07REAS02")

    bk1 = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx1['tok_a']}"},
        json={"proposal_id": ctx1["proposal_id"], "route_plan_id": ctx1["route_id"], "transporter_id": str(t1_id)},
    ).json()
    bk2 = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx2['tok_a']}"},
        json={"proposal_id": ctx2["proposal_id"], "route_plan_id": ctx2["route_id"], "transporter_id": str(t1_id)},
    ).json()
    client.post(f"/api/v1/bookings/{bk1['id']}/accept", headers={"Authorization": f"Bearer {ctx1['tok_t']}"})
    client.post(f"/api/v1/bookings/{bk2['id']}/accept", headers={"Authorization": f"Bearer {ctx1['tok_t']}"})

    # Assign veh1 + d1 to bk1, veh_b + d2 to bk2
    assert (
        client.post(
            f"/api/v1/bookings/{bk1['id']}/assign",
            headers={"Authorization": f"Bearer {ctx1['tok_t']}"},
            json={"vehicle_id": ctx1["veh"]["id"], "driver_id": str(d1_id)},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/bookings/{bk2['id']}/assign",
            headers={"Authorization": f"Bearer {ctx1['tok_t']}"},
            json={"vehicle_id": veh_b["id"], "driver_id": str(d2_id)},
        ).status_code
        == 200
    )

    # Failed reassignment on bk1 (d2 is already assigned to bk2) must NOT release veh1/d1
    failed_reassign = client.post(
        f"/api/v1/bookings/{bk1['id']}/assign",
        headers={"Authorization": f"Bearer {ctx1['tok_t']}"},
        json={"vehicle_id": veh_c["id"], "driver_id": str(d2_id)},
    )
    assert failed_reassign.status_code == 409
    fetched_bk1 = client.get(
        f"/api/v1/bookings/{bk1['id']}", headers={"Authorization": f"Bearer {ctx1['tok_t']}"}
    ).json()
    active = [a for a in fetched_bk1["assignments"] if a["status"] == "active"]
    assert len(active) == 1
    assert active[0]["vehicle_id"] == ctx1["veh"]["id"]
    assert active[0]["driver_id"] == str(d1_id)

    # Successful reassignment of bk1 to veh_c + no driver restores veh1 & d1 to available
    ok_reassign = client.post(
        f"/api/v1/bookings/{bk1['id']}/assign",
        headers={"Authorization": f"Bearer {ctx1['tok_t']}"},
        json={"vehicle_id": veh_c["id"], "driver_id": None},
    )
    assert ok_reassign.status_code == 200
    with db_factory() as db:
        d1 = db.scalars(select(DriverProfile).where(DriverProfile.id == d1_id)).one()
        assert d1.status == "available"


def test_exact_shipment_status_restoration_and_repeated_cancellation(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    db_factory, client = db_and_client
    ctx = _setup_approved_route(client, suffix="06")
    t1_id, d1_id = _link_driver_to_transporter(db_factory, ctx["user_d"], ctx["user_t"])

    # Set s_a to 'pooled' while s_b remains 'submitted'
    with db_factory() as db:
        sa_row = db.scalars(select(Shipment).where(Shipment.id == UUID(ctx["s_a"]["id"]))).one()
        sa_row.status = ShipmentStatus.POOLED.value
        db.commit()

    bk = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_a']}"},
        json={"proposal_id": ctx["proposal_id"], "route_plan_id": ctx["route_id"], "transporter_id": str(t1_id)},
    ).json()

    acc = client.post(
        f"/api/v1/bookings/{bk['id']}/accept",
        headers={"Authorization": f"Bearer {ctx['tok_t']}"},
    )
    assert acc.status_code == 200
    assert (
        client.post(
            f"/api/v1/bookings/{bk['id']}/assign",
            headers={"Authorization": f"Bearer {ctx['tok_t']}"},
            json={"vehicle_id": ctx["veh"]["id"], "driver_id": str(d1_id)},
        ).status_code
        == 200
    )

    # Cancel booking -> s_a restored to 'pooled', s_b restored to 'submitted'
    can = client.post(
        f"/api/v1/bookings/{bk['id']}/cancel",
        headers={"Authorization": f"Bearer {ctx['tok_a']}"},
        json={"reason": "Schedule changed"},
    )
    assert can.status_code == 200
    assert can.json()["status"] == "cancelled"

    with db_factory() as db:
        sa_row = db.scalars(select(Shipment).where(Shipment.id == UUID(ctx["s_a"]["id"]))).one()
        sb_row = db.scalars(select(Shipment).where(Shipment.id == UUID(ctx["s_b"]["id"]))).one()
        assert sa_row.status == ShipmentStatus.POOLED.value
        assert sb_row.status == ShipmentStatus.SUBMITTED.value
        d1 = db.scalars(select(DriverProfile).where(DriverProfile.id == d1_id)).one()
        assert d1.status == "available"
        hist_a = db.scalars(select(ShipmentStatusHistory).where(ShipmentStatusHistory.shipment_id == sa_row.id)).all()
        assert [h.new_status for h in hist_a][-2:] == ["booked", "pooled"]

    # Repeated cancellation rejected
    can2 = client.post(
        f"/api/v1/bookings/{bk['id']}/cancel",
        headers={"Authorization": f"Bearer {ctx['tok_a']}"},
        json={"reason": "Duplicate cancel"},
    )
    assert can2.status_code == 400
    assert can2.json()["code"] == "INVALID_BOOKING_TRANSITION"


def test_notifications_business_members_deduplication_and_isolation(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    db_factory, client = db_and_client
    ctx = _setup_approved_route(client, suffix="07")
    t1_id, d1_id = _link_driver_to_transporter(db_factory, ctx["user_d"], ctx["user_t"])

    op_user = _register(client, role="business", email="op_07@rf.in", phone="+91984830791", org="Op Member")
    viewer_user = _register(client, role="business", email="vw_07@rf.in", phone="+91984830792", org="Viewer Member")
    inactive_user = _register(client, role="business", email="in_07@rf.in", phone="+91984830793", org="Inactive Member")
    unrelated_user = _register(client, role="business", email="un_07@rf.in", phone="+91984830794", org="Unrelated Biz")

    with db_factory() as db:
        biz_a = db.scalars(select(Business).where(Business.owner_user_id == ctx["user_a"])).one()
        biz_b = db.scalars(select(Business).where(Business.owner_user_id == ctx["user_b"])).one()
        # Owner is already in both Business.owner_user_id and BusinessMember;
        # also add op_user to both biz_a and biz_b to verify cross-business deduplication.
        db.add(BusinessMember(business_id=biz_a.id, user_id=UUID(op_user["user"]["id"]), member_role="operator"))
        db.add(BusinessMember(business_id=biz_b.id, user_id=UUID(op_user["user"]["id"]), member_role="operator"))
        db.add(BusinessMember(business_id=biz_a.id, user_id=UUID(viewer_user["user"]["id"]), member_role="viewer"))
        db.add(BusinessMember(business_id=biz_a.id, user_id=UUID(inactive_user["user"]["id"]), member_role="operator"))
        inact = db.scalars(select(User).where(User.id == UUID(inactive_user["user"]["id"]))).one()
        inact.is_active = False
        db.commit()

    bk = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_a']}"},
        json={"proposal_id": ctx["proposal_id"], "route_plan_id": ctx["route_id"], "transporter_id": str(t1_id)},
    ).json()
    client.post(f"/api/v1/bookings/{bk['id']}/accept", headers={"Authorization": f"Bearer {ctx['tok_t']}"})
    client.post(
        f"/api/v1/bookings/{bk['id']}/assign",
        headers={"Authorization": f"Bearer {ctx['tok_t']}"},
        json={"vehicle_id": ctx["veh"]["id"], "driver_id": str(d1_id)},
    )

    # Owner gets exactly 1 booking_accepted and 1 booking_assigned (deduplicated)
    owner_notifs = client.get("/api/v1/notifications", headers={"Authorization": f"Bearer {ctx['tok_a']}"}).json()
    assert [n["notification_type"] for n in owner_notifs].count("booking_accepted") == 1
    assert [n["notification_type"] for n in owner_notifs].count("booking_assigned") == 1

    # Operational member receives notifications; viewer & unrelated do not
    op_notifs = client.get(
        "/api/v1/notifications", headers={"Authorization": f"Bearer {op_user['accessToken']}"}
    ).json()
    assert len(op_notifs) == 2
    vw_notifs = client.get(
        "/api/v1/notifications", headers={"Authorization": f"Bearer {viewer_user['accessToken']}"}
    ).json()
    assert vw_notifs == []
    un_notifs = client.get(
        "/api/v1/notifications", headers={"Authorization": f"Bearer {unrelated_user['accessToken']}"}
    ).json()
    assert un_notifs == []

    # Driver receives assignment notification and cannot mark owner's notification read
    drv_notifs = client.get("/api/v1/notifications", headers={"Authorization": f"Bearer {ctx['tok_d']}"}).json()
    assert len(drv_notifs) == 1
    cross_read = client.patch(
        f"/api/v1/notifications/{owner_notifs[0]['id']}/read",
        headers={"Authorization": f"Bearer {ctx['tok_d']}"},
    )
    assert cross_read.status_code == 404


def test_booking_idempotency_and_audit_logs(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    db_factory, client = db_and_client
    ctx = _setup_approved_route(client, suffix="08")
    t1_id, _ = _link_driver_to_transporter(db_factory, ctx["user_d"], ctx["user_t"])

    r1 = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_a']}", "Idempotency-Key": "bk-create-1"},
        json={"proposal_id": ctx["proposal_id"], "route_plan_id": ctx["route_id"], "transporter_id": str(t1_id)},
    )
    r2 = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_a']}", "Idempotency-Key": "bk-create-1"},
        json={"proposal_id": ctx["proposal_id"], "route_plan_id": ctx["route_id"], "transporter_id": str(t1_id)},
    )
    assert r1.status_code == 201 and r2.status_code == 201
    assert r1.json()["id"] == r2.json()["id"]

    # Replay must not create duplicate notification for transporter
    t_notifs = client.get("/api/v1/notifications", headers={"Authorization": f"Bearer {ctx['tok_t']}"}).json()
    assert len(t_notifs) == 1

    # Conflicting payload with same key -> 409
    r_conflict = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_a']}", "Idempotency-Key": "bk-create-1"},
        json={
            "proposal_id": ctx["proposal_id"],
            "route_plan_id": ctx["route_id"],
            "transporter_id": str(ctx["user_t"]),
        },
    )
    assert r_conflict.status_code == 409
    assert r_conflict.json()["code"] == "IDEMPOTENCY_CONFLICT"

    # Audit log has before/after state
    with db_factory() as db:
        audits = db.scalars(
            select(AuditLog).where(AuditLog.entity_type == "booking", AuditLog.entity_id == r1.json()["id"])
        ).all()
        assert len(audits) == 1
        details = json.loads(audits[0].details_json or "{}")
        assert details["before"] is None
        assert details["after"]["status"] == "pending_acceptance"


def test_proposal_and_shipment_for_update_locking_queries(
    db_and_client: tuple[sessionmaker[Session], TestClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.repositories.pooling_repository import PoolingRepository
    from app.services import booking_service

    db_factory, client = db_and_client
    ctx = _setup_approved_route(client, suffix="09")
    t1_id, _ = _link_driver_to_transporter(db_factory, ctx["user_d"], ctx["user_t"])

    proposal_for_update_calls: list[bool] = []
    orig_get_by_id = PoolingRepository.get_by_id

    def spy_get_by_id(self: PoolingRepository, proposal_id: UUID, *, for_update: bool = False):  # type: ignore[no-untyped-def]
        proposal_for_update_calls.append(for_update)
        return orig_get_by_id(self, proposal_id, for_update=for_update)

    shipment_for_update_calls: list[tuple[bool, list[str]]] = []
    orig_load_shipments = booking_service._load_booking_shipments

    def spy_load_shipments(db: Session, booking: Booking, *, for_update: bool = False):  # type: ignore[no-untyped-def]
        rows = orig_load_shipments(db, booking, for_update=for_update)
        shipment_for_update_calls.append((for_update, [str(r.id) for r in rows]))
        return rows

    monkeypatch.setattr(PoolingRepository, "get_by_id", spy_get_by_id)
    monkeypatch.setattr(booking_service, "_load_booking_shipments", spy_load_shipments)

    bk = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_a']}"},
        json={"proposal_id": ctx["proposal_id"], "route_plan_id": ctx["route_id"], "transporter_id": str(t1_id)},
    )
    assert bk.status_code == 201
    assert True in proposal_for_update_calls

    bk_id = bk.json()["id"]
    assert (
        client.post(f"/api/v1/bookings/{bk_id}/accept", headers={"Authorization": f"Bearer {ctx['tok_t']}"}).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/bookings/{bk_id}/cancel",
            headers={"Authorization": f"Bearer {ctx['tok_a']}"},
            json={"reason": "Lock test"},
        ).status_code
        == 200
    )

    # Both accept_booking and cancel_booking must call _load_booking_shipments(..., for_update=True)
    # and return shipments deterministically ordered by UUID.
    for_update_flags = [flag for flag, _ in shipment_for_update_calls]
    assert for_update_flags.count(True) >= 2
    for _, ids in shipment_for_update_calls:
        assert ids == sorted(ids)


def test_historical_fk_restrict_prevents_silent_cascade_delete(
    db_and_client: tuple[sessionmaker[Session], TestClient],
) -> None:
    from sqlalchemy import text as sql_text
    from sqlalchemy.exc import IntegrityError

    from app.models.pooling import PoolingProposal

    db_factory, client = db_and_client
    ctx = _setup_approved_route(client, suffix="10")
    t1_id, _ = _link_driver_to_transporter(db_factory, ctx["user_d"], ctx["user_t"])

    bk = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_a']}"},
        json={"proposal_id": ctx["proposal_id"], "route_plan_id": ctx["route_id"], "transporter_id": str(t1_id)},
    )
    assert bk.status_code == 201

    with db_factory() as db:
        db.execute(sql_text("PRAGMA foreign_keys = ON"))
        shp = db.scalars(select(Shipment).where(Shipment.id == UUID(ctx["s_a"]["id"]))).one()
        db.delete(shp)
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()

        db.execute(sql_text("PRAGMA foreign_keys = ON"))
        prop = db.scalars(select(PoolingProposal).where(PoolingProposal.id == UUID(ctx["proposal_id"]))).one()
        db.delete(prop)
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()


def test_concurrent_idempotency_race_same_and_different_payload(
    db_and_client: tuple[sessionmaker[Session], TestClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sqlalchemy.exc import IntegrityError

    from app.repositories.booking_repository import BookingRepository
    from app.services import booking_service

    db_factory, client = db_and_client
    ctx = _setup_approved_route(client, suffix="11")
    t1_id, _ = _link_driver_to_transporter(db_factory, ctx["user_d"], ctx["user_t"])
    trans2 = _register(client, role="transporter", email="tr2_11@rf.in", phone="+919848311999", org="Fleet 2")
    with db_factory() as db:
        t2_id = db.scalars(
            select(TransporterProfile.id).where(TransporterProfile.user_id == UUID(trans2["user"]["id"]))
        ).one()

    # First request commits booking + idempotency record
    r1 = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_a']}", "Idempotency-Key": "race-key-1"},
        json={"proposal_id": ctx["proposal_id"], "route_plan_id": ctx["route_id"], "transporter_id": str(t1_id)},
    )
    assert r1.status_code == 201

    # Simulate race: _check_idempotency initially misses (returns None), then commit raises
    # IntegrityError for uq_idempotency_actor_endpoint_key; _resolve_idempotency_race must
    # roll back and re-read the winning record.
    orig_check = booking_service._check_idempotency
    call_counter = {"n": 0}

    def racing_check(
        db: Session,
        *,
        user_id: UUID,
        scope: str,
        idempotency_key: str | None,
        request_hash: str,
    ) -> UUID | None:
        call_counter["n"] += 1
        if call_counter["n"] == 1:
            return None
        return orig_check(
            db,
            user_id=user_id,
            scope=scope,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
        )

    def raise_idem_integrity(
        db: Session,
        *,
        user_id: UUID,
        scope: str,
        idempotency_key: str | None,
        request_hash: str,
        booking_id: UUID,
        status_code: int,
    ) -> None:
        raise IntegrityError(
            "INSERT INTO idempotency_records",
            {},
            Exception("UNIQUE constraint failed: uq_idempotency_actor_endpoint_key"),
        )

    monkeypatch.setattr(booking_service, "_check_idempotency", racing_check)
    monkeypatch.setattr(booking_service, "_save_idempotency", raise_idem_integrity)
    monkeypatch.setattr(BookingRepository, "get_active_for_proposal", lambda self, proposal_id: None)
    monkeypatch.setattr(BookingRepository, "create", lambda self, booking: booking)

    # Same payload race -> returns original booking without duplicate notifications/audits
    r_same = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_a']}", "Idempotency-Key": "race-key-1"},
        json={"proposal_id": ctx["proposal_id"], "route_plan_id": ctx["route_id"], "transporter_id": str(t1_id)},
    )
    assert r_same.status_code == 201
    assert r_same.json()["id"] == r1.json()["id"]

    t_notifs = client.get("/api/v1/notifications", headers={"Authorization": f"Bearer {ctx['tok_t']}"}).json()
    assert len(t_notifs) == 1

    # Different payload race -> 409 IDEMPOTENCY_CONFLICT
    call_counter["n"] = 0
    r_diff = client.post(
        "/api/v1/bookings",
        headers={"Authorization": f"Bearer {ctx['tok_a']}", "Idempotency-Key": "race-key-1"},
        json={
            "proposal_id": ctx["proposal_id"],
            "route_plan_id": ctx["route_id"],
            "transporter_id": str(t2_id),
        },
    )
    assert r_diff.status_code == 409
    assert r_diff.json()["code"] == "IDEMPOTENCY_CONFLICT"
