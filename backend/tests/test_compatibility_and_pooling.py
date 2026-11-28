from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def _register(client: TestClient, *, role: str, email: str, phone: str, org: str) -> str:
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
    return str(res.json()["accessToken"])


def _create_shipment(
    client: TestClient,
    token: str,
    *,
    title: str,
    pickup_town: str,
    pickup_lat: float,
    pickup_lng: float,
    drop_town: str = "Vijayawada",
    drop_lat: float = 16.5062,
    drop_lng: float = 80.648,
    weight_kg: float = 400,
    category: str = "agri_produce",
    window_start: str = "2026-11-29T07:00:00Z",
    window_end: str = "2026-11-29T10:00:00Z",
    submit: bool = True,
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
            "dropLabel": f"{drop_town} Hub",
            "dropAddress": f"Autonagar, {drop_town}",
            "dropTown": drop_town,
            "dropLat": drop_lat,
            "dropLng": drop_lng,
            "pickupWindowStart": window_start,
            "pickupWindowEnd": window_end,
            "deliveryDeadline": "2026-11-29T18:00:00Z",
            "priority": "normal",
            "submitImmediately": submit,
            "cargo": {
                "description": title,
                "category": category,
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
        },
    )
    assert res.status_code == 201
    return res.json()


def test_compatibility_discovery_hard_constraints_and_privacy(client: TestClient) -> None:
    biz_a = _register(client, role="business", email="ca@rf.in", phone="+919848100001", org="Mill A")
    biz_b = _register(client, role="business", email="cb@rf.in", phone="+919848100002", org="Mill B")
    biz_c = _register(client, role="business", email="cc@rf.in", phone="+919848100003", org="Mill C")

    # Primary: Guntur -> Vijayawada
    s_a = _create_shipment(
        client, biz_a, title="Chilli Bags", pickup_town="Guntur", pickup_lat=16.3067, pickup_lng=80.4365
    )
    # Compatible: Tenali -> Vijayawada (~21 km away, overlapping window)
    s_b = _create_shipment(
        client, biz_b, title="Rice Sacks", pickup_town="Tenali", pickup_lat=16.2428, pickup_lng=80.6401
    )
    # Incompatible (Perishable conflict + far pickup >35km)
    _create_shipment(
        client,
        biz_c,
        title="Fresh Milk Cans",
        pickup_town="Narasaraopet",
        pickup_lat=16.2367,
        pickup_lng=80.054,
        category="perishable",
    )

    # Cross-business discovery blocked
    assert (
        client.get(
            f"/api/v1/compatibility/shipments/{s_a['id']}/matches",
            headers={"Authorization": f"Bearer {biz_b}"},
        ).status_code
        == 403
    )

    # Feasible discovery returns only s_b, without private address/cost fields
    matches = client.get(
        f"/api/v1/compatibility/shipments/{s_a['id']}/matches",
        headers={"Authorization": f"Bearer {biz_a}"},
    )
    assert matches.status_code == 200
    body = matches.json()
    assert body["total"] == 1
    item = body["items"][0]
    assert item["shipmentId"] == s_b["id"]
    assert item["isFeasible"] is True
    assert item["distanceSource"] == "haversine_geographical_approximation"
    assert "pickupAddress" not in item
    assert "estimatedSoloCostInr" not in item

    # Including infeasible matches shows why s_c was rejected
    all_matches = client.get(
        f"/api/v1/compatibility/shipments/{s_a['id']}/matches?onlyFeasible=false",
        headers={"Authorization": f"Bearer {biz_a}"},
    )
    assert all_matches.json()["total"] == 2
    infeasible = [m for m in all_matches.json()["items"] if not m["isFeasible"]][0]
    assert infeasible["category"] == "incompatible"
    assert len(infeasible["rejectionReasons"]) >= 1


def test_pooling_versioning_invalidation_and_idempotency(client: TestClient) -> None:
    biz_a = _register(client, role="business", email="pa@rf.in", phone="+919848110001", org="Pool A")
    biz_b = _register(client, role="business", email="pb@rf.in", phone="+919848110002", org="Pool B")
    biz_c = _register(client, role="business", email="pc@rf.in", phone="+919848110003", org="Pool C")
    trn = _register(client, role="transporter", email="pt@rf.in", phone="+919848110004", org="Fleet P")

    s_a = _create_shipment(
        client, biz_a, title="Load A", pickup_town="Guntur", pickup_lat=16.3067, pickup_lng=80.4365, weight_kg=450
    )
    s_b = _create_shipment(
        client, biz_b, title="Load B", pickup_town="Tenali", pickup_lat=16.2428, pickup_lng=80.6401, weight_kg=500
    )
    s_c = _create_shipment(
        client, biz_c, title="Load C", pickup_town="Mangalagiri", pickup_lat=16.4307, pickup_lng=80.568, weight_kg=300
    )
    s_draft = _create_shipment(
        client, biz_a, title="Draft Load", pickup_town="Guntur", pickup_lat=16.3067, pickup_lng=80.4365, submit=False
    )

    veh_small = _create_vehicle(client, trn, reg="AP-07-SM-0001", max_weight_kg=800)
    veh_fit = _create_vehicle(client, trn, reg="AP-07-LG-0002", max_weight_kg=1500)

    # Duplicate shipment rejected
    assert (
        client.post(
            "/api/v1/pooling",
            headers={"Authorization": f"Bearer {biz_a}"},
            json={"corridorName": "GNT-VJA", "shipmentIds": [s_a["id"], s_a["id"]]},
        ).status_code
        == 400
    )

    # Ineligible draft shipment rejected
    assert (
        client.post(
            "/api/v1/pooling",
            headers={"Authorization": f"Bearer {biz_a}"},
            json={"corridorName": "GNT-VJA", "shipmentIds": [s_draft["id"]]},
        ).status_code
        == 400
    )

    # Undersized vehicle rejected
    assert (
        client.post(
            "/api/v1/pooling",
            headers={"Authorization": f"Bearer {biz_a}"},
            json={
                "corridorName": "GNT-VJA",
                "shipmentIds": [s_a["id"], s_b["id"]],
                "vehicleId": veh_small["id"],
            },
        ).status_code
        == 400
    )

    # Create valid proposal v1
    created = client.post(
        "/api/v1/pooling",
        headers={"Authorization": f"Bearer {biz_a}"},
        json={
            "corridorName": "Tenali-Guntur-Vijayawada",
            "shipmentIds": [s_a["id"], s_b["id"]],
            "vehicleId": veh_fit["id"],
        },
    )
    assert created.status_code == 201
    prop_id = created.json()["id"]
    assert created.json()["version"] == 1
    assert created.json()["status"] == "proposed"

    # Non-participating Business C cannot view proposal
    assert (
        client.get(
            f"/api/v1/pooling/{prop_id}",
            headers={"Authorization": f"Bearer {biz_c}"},
        ).status_code
        == 403
    )

    # Conflicting exclusive membership rejected
    assert (
        client.post(
            "/api/v1/pooling",
            headers={"Authorization": f"Bearer {biz_b}"},
            json={"corridorName": "Dup Pool", "shipmentIds": [s_b["id"]]},
        ).status_code
        == 409
    )

    # Business A approves v1 (with Idempotency-Key)
    app_a1 = client.post(
        f"/api/v1/pooling/{prop_id}/approve",
        headers={"Authorization": f"Bearer {biz_a}", "Idempotency-Key": "idem-a-v1"},
        json={"remarks": "Looks good"},
    )
    assert app_a1.status_code == 200
    assert app_a1.json()["status"] == "proposed"

    # Retrying with same Idempotency-Key returns same response cleanly
    app_a_retry = client.post(
        f"/api/v1/pooling/{prop_id}/approve",
        headers={"Authorization": f"Bearer {biz_a}", "Idempotency-Key": "idem-a-v1"},
        json={"remarks": "Looks good"},
    )
    assert app_a_retry.status_code == 200
    assert len(app_a_retry.json()["approvals"]) == 1

    # Business B approves v1 -> proposal becomes approved
    app_b1 = client.post(
        f"/api/v1/pooling/{prop_id}/approve",
        headers={"Authorization": f"Bearer {biz_b}"},
    )
    assert app_b1.status_code == 200
    assert app_b1.json()["status"] == "approved"

    # Material change (adding shipment C) bumps version to 2, invalidates v1 approvals, resets status to proposed
    added = client.post(
        f"/api/v1/pooling/{prop_id}/shipments",
        headers={"Authorization": f"Bearer {biz_a}"},
        json={"shipmentId": s_c["id"]},
    )
    assert added.status_code == 200
    assert added.json()["version"] == 2
    assert added.json()["status"] == "proposed"
    assert all(a["isValid"] is False for a in added.json()["approvals"])

    # Business C rejects v2 -> proposal becomes rejected
    rej = client.post(
        f"/api/v1/pooling/{prop_id}/reject",
        headers={"Authorization": f"Bearer {biz_c}"},
        json={"remarks": "Timing mismatch"},
    )
    assert rej.status_code == 200
    assert rej.json()["status"] == "rejected"


def test_missing_coords_stale_version_and_cross_version_idempotency(
    client: TestClient,
) -> None:
    biz_a = _register(client, role="business", email="ma@rf.in", phone="+919848120001", org="Missing A")
    biz_b = _register(client, role="business", email="mb@rf.in", phone="+919848120002", org="Missing B")
    trn = _register(client, role="transporter", email="mt@rf.in", phone="+919848120003", org="Fleet M")

    # Shipments without coordinates in same towns
    s1 = client.post(
        "/api/v1/shipments",
        headers={"Authorization": f"Bearer {biz_a}"},
        json={
            "title": "No Coord 1",
            "pickupLabel": "Guntur Yard",
            "pickupAddress": "Plot 1, Guntur",
            "pickupTown": "Guntur",
            "dropLabel": "Vijayawada Hub",
            "dropAddress": "Autonagar, Vijayawada",
            "dropTown": "Vijayawada",
            "pickupWindowStart": "2026-11-29T07:00:00Z",
            "pickupWindowEnd": "2026-11-29T10:00:00Z",
            "deliveryDeadline": "2026-11-29T18:00:00Z",
            "priority": "normal",
            "submitImmediately": True,
            "cargo": {
                "description": "Bags",
                "category": "agri_produce",
                "weightKg": 300,
                "lengthCm": 100,
                "widthCm": 100,
                "heightCm": 100,
                "packageCount": 5,
                "packageUnit": "bags",
            },
        },
    ).json()
    s2 = client.post(
        "/api/v1/shipments",
        headers={"Authorization": f"Bearer {biz_b}"},
        json={
            "title": "No Coord 2",
            "pickupLabel": "Guntur Yard",
            "pickupAddress": "Plot 2, Guntur",
            "pickupTown": "Guntur",
            "dropLabel": "Vijayawada Hub",
            "dropAddress": "Autonagar, Vijayawada",
            "dropTown": "Vijayawada",
            "pickupWindowStart": "2026-11-29T07:00:00Z",
            "pickupWindowEnd": "2026-11-29T10:00:00Z",
            "deliveryDeadline": "2026-11-29T18:00:00Z",
            "priority": "normal",
            "submitImmediately": True,
            "cargo": {
                "description": "Bags",
                "category": "agri_produce",
                "weightKg": 350,
                "lengthCm": 100,
                "widthCm": 100,
                "heightCm": 100,
                "packageCount": 6,
                "packageUnit": "bags",
            },
        },
    ).json()

    disc = client.get(
        f"/api/v1/compatibility/shipments/{s1['id']}/matches",
        headers={"Authorization": f"Bearer {biz_a}"},
    ).json()
    assert disc["items"][0]["distanceSource"] == "town_fallback_coordinates_missing"
    assert "Heuristic" in disc["items"][0]["scoringNote"]

    veh1 = _create_vehicle(client, trn, reg="AP-07-MV-1001", max_weight_kg=1000)
    veh2 = _create_vehicle(client, trn, reg="AP-07-MV-1002", max_weight_kg=1500)

    prop = client.post(
        "/api/v1/pooling",
        headers={"Authorization": f"Bearer {biz_a}"},
        json={"corridorName": "GNT-VJA", "shipmentIds": [s1["id"], s2["id"]], "vehicleId": veh1["id"]},
    ).json()
    prop_id = prop["id"]

    # Approve v1 with Idempotency-Key "shared-key"
    client.post(
        f"/api/v1/pooling/{prop_id}/approve",
        headers={"Authorization": f"Bearer {biz_a}", "Idempotency-Key": "shared-key"},
        json={"expectedVersion": 1},
    )

    # Material change: reassign vehicle -> bumps to v2 & invalidates v1 approval
    reassigned = client.patch(
        f"/api/v1/pooling/{prop_id}/vehicle",
        headers={"Authorization": f"Bearer {biz_a}"},
        json={"vehicleId": veh2["id"]},
    )
    assert reassigned.status_code == 200
    assert reassigned.json()["version"] == 2
    assert all(a["isValid"] is False for a in reassigned.json()["approvals"])

    # Stale expectedVersion=1 rejected on v2
    stale = client.post(
        f"/api/v1/pooling/{prop_id}/approve",
        headers={"Authorization": f"Bearer {biz_b}"},
        json={"expectedVersion": 1},
    )
    assert stale.status_code == 409
    assert stale.json()["code"] == "STALE_PROPOSAL_VERSION"

    # Reusing "shared-key" on v2 records a fresh v2 approval (does NOT replay v1)
    reapproved_v2 = client.post(
        f"/api/v1/pooling/{prop_id}/approve",
        headers={"Authorization": f"Bearer {biz_a}", "Idempotency-Key": "shared-key"},
        json={"expectedVersion": 2},
    )
    assert reapproved_v2.status_code == 200
    valid_approvals = [a for a in reapproved_v2.json()["approvals"] if a["isValid"]]
    assert len(valid_approvals) == 1
    assert valid_approvals[0]["proposalVersion"] == 2
