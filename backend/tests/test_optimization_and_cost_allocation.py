from collections.abc import Generator
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.exceptions import AppError
from app.db.base import Base
from app.db.session import get_db
from app.engines.cost_allocation.allocator import (
    AllocationMethod,
    BusinessCostInput,
    allocate_pooled_cost,
)
from app.engines.optimization.solver import (
    OptimizationStatus,
    SolverShipmentInput,
    SolverVehicleInput,
    map_ortools_status,
    solve_vrptw_pickup_delivery,
)
from app.integrations.routing import (
    DistanceTimeMatrix,
    ExternalRoutingServiceProvider,
    HaversineEstimateRoutingProvider,
    RoutingPoint,
)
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


def _create_vehicle(client: TestClient, token: str, *, reg: str, max_weight_kg: float = 1500) -> dict:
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
            "isCovered": True,
            "baseTown": "Guntur",
            "latitude": 16.3067,
            "longitude": 80.4365,
        },
    )
    assert res.status_code == 201
    return res.json()


@pytest.mark.parametrize(
    "method",
    [
        AllocationMethod.WEIGHT_BASED,
        AllocationMethod.VOLUME_BASED,
        AllocationMethod.DISTANCE_CONTRIBUTION,
        AllocationMethod.HYBRID,
    ],
)
def test_cost_allocation_methods_and_exact_reconciliation(method: AllocationMethod) -> None:
    b1, b2, b3 = uuid4(), uuid4(), uuid4()
    total = 1000.01
    res = allocate_pooled_cost(
        inputs=[
            BusinessCostInput(business_id=b1, weight_kg=500, volume_m3=2.0, distance_km=40, solo_baseline_inr=1800),
            BusinessCostInput(business_id=b2, weight_kg=300, volume_m3=1.5, distance_km=30, solo_baseline_inr=1400),
            BusinessCostInput(business_id=b1, weight_kg=200, volume_m3=0.5, distance_km=10, solo_baseline_inr=700),
            BusinessCostInput(business_id=b3, weight_kg=100, volume_m3=1.0, distance_km=20, solo_baseline_inr=900),
        ],
        total_pooled_cost_inr=total,
        method=method,
    )
    assert res.is_estimate is True
    assert len(res.shares) == 3  # grouped by business_id
    assert all(s.allocated_cost_inr >= 0 for s in res.shares)
    assert round(sum(s.allocated_cost_inr for s in res.shares), 2) == total


def test_solver_precedence_capacity_suitability_and_time_windows() -> None:
    provider = HaversineEstimateRoutingProvider()
    points = [
        RoutingPoint(label="depot", lat=16.3067, lng=80.4365),
        RoutingPoint(label="p1", lat=16.3067, lng=80.4365),
        RoutingPoint(label="d1", lat=16.5062, lng=80.6480),
        RoutingPoint(label="p2", lat=16.2428, lng=80.6401),
        RoutingPoint(label="d2", lat=16.5062, lng=80.6480),
    ]
    matrix = provider.get_matrix(points)
    assert matrix.is_approximate is True
    assert matrix.data_source == "geographical_approximation"

    s1, s2 = uuid4(), uuid4()
    b1, b2 = uuid4(), uuid4()
    v1 = uuid4()

    shipments = [
        SolverShipmentInput(
            shipment_id=s1,
            business_id=b1,
            pickup_node=1,
            delivery_node=2,
            weight_kg=400,
            volume_m3=1.5,
            pickup_window_start_min=0,
            pickup_window_end_min=180,
            delivery_deadline_min=480,
        ),
        SolverShipmentInput(
            shipment_id=s2,
            business_id=b2,
            pickup_node=3,
            delivery_node=4,
            weight_kg=450,
            volume_m3=1.5,
            pickup_window_start_min=0,
            pickup_window_end_min=180,
            delivery_deadline_min=480,
        ),
    ]
    vehicle = SolverVehicleInput(
        vehicle_id=v1,
        registration_number="AP07AB1234",
        depot_node=0,
        max_weight_kg=1500,
        max_volume_m3=8.0,
        is_covered=True,
        is_active=True,
        is_available=True,
    )

    ok_res = solve_vrptw_pickup_delivery(matrix=matrix, shipments=shipments, vehicles=[vehicle])
    assert ok_res.status in {OptimizationStatus.OPTIMAL, OptimizationStatus.FEASIBLE}
    assert ok_res.is_approximate is True
    # Verify pickup precedes delivery for each shipment
    seq_map: dict[tuple[str, object], int] = {}
    for stop in ok_res.stops:
        if stop.shipment_id is not None:
            seq_map[(stop.stop_type, stop.shipment_id)] = stop.sequence_order
    assert seq_map[("pickup", s1)] < seq_map[("delivery", s1)]
    assert seq_map[("pickup", s2)] < seq_map[("delivery", s2)]

    # Over-capacity vehicle (single shipment > max_weight_kg) -> NO_SOLUTION / INVALID_INPUT
    small_vehicle = SolverVehicleInput(
        vehicle_id=v1,
        registration_number="AP07SMALL1",
        depot_node=0,
        max_weight_kg=350,
        max_volume_m3=8.0,
        is_covered=True,
        is_active=True,
        is_available=True,
    )
    infeasible_cap = solve_vrptw_pickup_delivery(matrix=matrix, shipments=shipments, vehicles=[small_vehicle])
    assert infeasible_cap.status in {OptimizationStatus.NO_SOLUTION, OptimizationStatus.INVALID_INPUT}

    # Uncovered vehicle when cargo requires covered body -> INVALID_INPUT / NO_SOLUTION
    open_vehicle = SolverVehicleInput(
        vehicle_id=v1,
        registration_number="AP07OPEN01",
        depot_node=0,
        max_weight_kg=2000,
        max_volume_m3=10.0,
        is_covered=False,
        is_active=True,
        is_available=True,
    )
    infeasible_cov = solve_vrptw_pickup_delivery(matrix=matrix, shipments=shipments, vehicles=[open_vehicle])
    assert infeasible_cov.status in {OptimizationStatus.NO_SOLUTION, OptimizationStatus.INVALID_INPUT}

    # Impossible delivery deadline -> NO_SOLUTION
    tight_shipments = [
        SolverShipmentInput(
            shipment_id=s1,
            business_id=b1,
            pickup_node=1,
            delivery_node=2,
            weight_kg=400,
            volume_m3=1.5,
            pickup_window_start_min=0,
            pickup_window_end_min=10,
            delivery_deadline_min=5,
        )
    ]
    infeasible_tw = solve_vrptw_pickup_delivery(matrix=matrix, shipments=tight_shipments, vehicles=[vehicle])
    assert infeasible_tw.status in {OptimizationStatus.NO_SOLUTION, OptimizationStatus.INVALID_INPUT}


def test_external_routing_provider_failure_raises_clean_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def failing_get(*args: object, **kwargs: object) -> httpx.Response:
        raise httpx.ConnectError("Routing engine unreachable")

    monkeypatch.setattr(httpx, "get", failing_get)
    provider = ExternalRoutingServiceProvider(base_url="http://localhost:5999")
    with pytest.raises(AppError) as exc_info:
        provider.get_matrix(
            [
                RoutingPoint(label="a", lat=16.3, lng=80.4),
                RoutingPoint(label="b", lat=16.5, lng=80.6),
            ]
        )
    assert exc_info.value.code == "ROUTING_PROVIDER_FAILED"

    class _FakeResp:
        def __init__(self, data: dict) -> None:
            self._data = data

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return self._data

    monkeypatch.setattr(
        httpx,
        "get",
        lambda *a, **kw: _FakeResp({"distances": [[0, None], [1000, 0]], "durations": [[0, 60], [60, 0]]}),
    )
    with pytest.raises(AppError) as exc_unreach:
        provider.get_matrix(
            [
                RoutingPoint(label="a", lat=16.3, lng=80.4),
                RoutingPoint(label="b", lat=16.5, lng=80.6),
            ]
        )
    assert exc_unreach.value.code == "UNREACHABLE_ROUTE"

    monkeypatch.setattr(
        httpx,
        "get",
        lambda *a, **kw: _FakeResp({"distances": [[0]], "durations": [[0]]}),
    )
    with pytest.raises(AppError) as exc_shape:
        provider.get_matrix(
            [
                RoutingPoint(label="a", lat=16.3, lng=80.4),
                RoutingPoint(label="b", lat=16.5, lng=80.6),
            ]
        )
    assert exc_shape.value.code == "INVALID_ROUTING_RESPONSE"


def test_end_to_end_route_optimization_reorder_reallocation_and_invalidation(client: TestClient) -> None:
    biz_a = _register(client, role="business", email="opt_a@rf.in", phone="+919848200001", org="Opt Mill A")
    biz_b = _register(client, role="business", email="opt_b@rf.in", phone="+919848200002", org="Opt Mill B")
    trans = _register(client, role="transporter", email="opt_t@rf.in", phone="+919848200003", org="Opt Fleet")

    s_a = _create_shipment(
        client, biz_a, title="Chilli Sacks", pickup_town="Guntur", pickup_lat=16.3067, pickup_lng=80.4365, weight_kg=400
    )
    s_b = _create_shipment(
        client, biz_b, title="Cotton Bales", pickup_town="Tenali", pickup_lat=16.2428, pickup_lng=80.6401, weight_kg=600
    )
    veh = _create_vehicle(client, trans, reg="AP07OPT101", max_weight_kg=1500)

    prop_res = client.post(
        "/api/v1/pooling",
        headers={"Authorization": f"Bearer {biz_a}"},
        json={
            "corridorName": "Guntur-Tenali-Vijayawada",
            "shipmentIds": [s_a["id"], s_b["id"]],
            "vehicleId": veh["id"],
        },
    )
    assert prop_res.status_code == 201
    proposal_id = prop_res.json()["id"]

    # Cannot optimize before approval
    unapproved_res = client.post(
        "/api/v1/routes/optimize",
        headers={"Authorization": f"Bearer {biz_a}"},
        json={"proposal_id": proposal_id},
    )
    assert unapproved_res.status_code == 400
    assert unapproved_res.json()["code"] == "PROPOSAL_NOT_APPROVED"

    # Both businesses approve
    for tok in (biz_a, biz_b):
        dec = client.post(
            f"/api/v1/pooling/{proposal_id}/approve",
            headers={"Authorization": f"Bearer {tok}"},
            json={"proposalVersion": 1, "comment": "Ready for optimization"},
        )
        assert dec.status_code == 200
    assert dec.json()["status"] == "approved"

    # Optimize with Idempotency-Key
    opt_res = client.post(
        "/api/v1/routes/optimize",
        headers={"Authorization": f"Bearer {biz_a}", "Idempotency-Key": "opt-key-1"},
        json={"proposal_id": proposal_id, "allocation_method": "hybrid"},
    )
    assert opt_res.status_code == 201
    plan = opt_res.json()
    assert plan["proposal_id"] == proposal_id
    assert plan["proposal_version"] == 1
    assert plan["is_approximate"] is True
    assert plan["distance_source"] == "geographical_approximation"
    assert plan["is_valid"] is True
    assert len(plan["stops"]) == 4
    assert len(plan["cost_allocations"]) == 2
    assert round(sum(a["allocated_cost_inr"] for a in plan["cost_allocations"]), 2) == round(
        plan["estimated_total_cost_inr"], 2
    )

    # Idempotent replay returns same route plan id
    replay_res = client.post(
        "/api/v1/routes/optimize",
        headers={"Authorization": f"Bearer {biz_a}", "Idempotency-Key": "opt-key-1"},
        json={"proposal_id": proposal_id, "allocation_method": "hybrid"},
    )
    assert replay_res.status_code == 201
    assert replay_res.json()["id"] == plan["id"]

    # Idempotency conflict with different payload -> 409
    conflict_res = client.post(
        "/api/v1/routes/optimize",
        headers={"Authorization": f"Bearer {biz_a}", "Idempotency-Key": "opt-key-1"},
        json={"proposal_id": proposal_id, "allocation_method": "weight_based"},
    )
    assert conflict_res.status_code == 409

    # Re-allocate costs using weight_based with fractional ₹10.01 & idempotency
    realloc_res = client.post(
        f"/api/v1/routes/{plan['id']}/allocate-costs",
        headers={"Authorization": f"Bearer {biz_a}", "Idempotency-Key": "alloc-key-1"},
        json={"allocation_method": "weight_based", "estimated_total_cost_inr": 10.01},
    )
    assert realloc_res.status_code == 200
    realloc = realloc_res.json()
    assert realloc["allocation_method"] == "weight_based"
    assert realloc["total_pooled_cost_paise"] == 1001
    assert realloc["estimated_total_cost_inr"] == 10.01
    assert sum(a["allocated_cost_paise"] for a in realloc["cost_allocations"]) == 1001
    assert round(sum(a["allocated_cost_inr"] for a in realloc["cost_allocations"]), 2) == 10.01

    # Idempotent replay returns identical allocation
    alloc_replay = client.post(
        f"/api/v1/routes/{plan['id']}/allocate-costs",
        headers={"Authorization": f"Bearer {biz_a}", "Idempotency-Key": "alloc-key-1"},
        json={"allocation_method": "weight_based", "estimated_total_cost_inr": 10.01},
    )
    assert alloc_replay.status_code == 200
    assert alloc_replay.json()["total_pooled_cost_paise"] == 1001
    assert alloc_replay.json()["cost_allocations"] == realloc["cost_allocations"]

    # Fractional ₹99.99 allocation + zero-cost allocation via API
    frac_9999 = client.post(
        f"/api/v1/routes/{plan['id']}/allocate-costs",
        headers={"Authorization": f"Bearer {biz_a}"},
        json={"allocation_method": "hybrid", "estimated_total_cost_inr": 99.99},
    )
    assert frac_9999.status_code == 200
    assert frac_9999.json()["total_pooled_cost_paise"] == 9999
    assert frac_9999.json()["estimated_total_cost_inr"] == 99.99
    assert sum(a["allocated_cost_paise"] for a in frac_9999.json()["cost_allocations"]) == 9999

    zero_api = client.post(
        f"/api/v1/routes/{plan['id']}/allocate-costs",
        headers={"Authorization": f"Bearer {biz_a}"},
        json={"allocation_method": "weight_based", "estimated_total_cost_inr": 0.0},
    )
    assert zero_api.status_code == 200
    assert zero_api.json()["total_pooled_cost_paise"] == 0
    assert zero_api.json()["estimated_total_cost_inr"] == 0.0
    assert all(a["allocated_cost_paise"] == 0 for a in zero_api.json()["cost_allocations"])

    # Reorder stops: putting a delivery first violates precedence -> 422
    pickups = [s for s in plan["stops"] if s["stop_type"] == "pickup"]
    deliveries = [s for s in plan["stops"] if s["stop_type"] == "delivery"]
    bad_order = [deliveries[0]["id"], pickups[0]["id"], pickups[1]["id"], deliveries[1]["id"]]
    bad_reorder = client.patch(
        f"/api/v1/routes/{plan['id']}/stops/reorder",
        headers={"Authorization": f"Bearer {trans}"},
        json={"stop_ids": bad_order},
    )
    assert bad_reorder.status_code == 422
    assert bad_reorder.json()["code"] == "PRECEDENCE_VIOLATION"

    # Valid reorder: all pickups then all deliveries
    good_order = [pickups[0]["id"], pickups[1]["id"], deliveries[0]["id"], deliveries[1]["id"]]
    good_reorder = client.patch(
        f"/api/v1/routes/{plan['id']}/stops/reorder",
        headers={"Authorization": f"Bearer {trans}"},
        json={"stop_ids": good_order},
    )
    assert good_reorder.status_code == 200
    reordered_plan = good_reorder.json()
    assert reordered_plan["is_manual_override"] is True
    assert reordered_plan["optimization_status"] == "manual_edited"
    assert [s["id"] for s in reordered_plan["stops"]] == good_order

    # Material proposal change (remove one shipment) invalidates route plan
    rm_res = client.delete(
        f"/api/v1/pooling/{proposal_id}/shipments/{s_b['id']}",
        headers={"Authorization": f"Bearer {biz_a}"},
    )
    assert rm_res.status_code == 200

    fetched = client.get(
        f"/api/v1/routes/{plan['id']}",
        headers={"Authorization": f"Bearer {biz_a}"},
    )
    assert fetched.status_code == 200
    assert fetched.json()["is_valid"] is False
    assert fetched.json()["invalidation_reason"] is not None

    # Cannot reorder stale route plan
    stale_reorder = client.patch(
        f"/api/v1/routes/{plan['id']}/stops/reorder",
        headers={"Authorization": f"Bearer {trans}"},
        json={"stop_ids": good_order},
    )
    assert stale_reorder.status_code == 400
    assert stale_reorder.json()["code"] == "STALE_ROUTE_PLAN"

    # Cannot re-allocate costs on stale route plan
    stale_alloc = client.post(
        f"/api/v1/routes/{plan['id']}/allocate-costs",
        headers={"Authorization": f"Bearer {biz_a}"},
        json={"allocation_method": "hybrid"},
    )
    assert stale_alloc.status_code == 400
    assert stale_alloc.json()["code"] == "STALE_ROUTE_PLAN"


def test_cost_allocation_zero_weights_zero_cost_and_hybrid_weights() -> None:
    b1, b2 = uuid4(), uuid4()
    zero_metrics = allocate_pooled_cost(
        inputs=[
            BusinessCostInput(business_id=b1, weight_kg=0.0, volume_m3=0.0, distance_km=0.0, solo_baseline_inr=500),
            BusinessCostInput(business_id=b2, weight_kg=0.0, volume_m3=0.0, distance_km=0.0, solo_baseline_inr=500),
        ],
        total_pooled_cost_inr=100.0,
        method=AllocationMethod.HYBRID,
    )
    assert [s.allocated_cost_inr for s in zero_metrics.shares] == [50.0, 50.0]

    zero_cost = allocate_pooled_cost(
        inputs=[
            BusinessCostInput(business_id=b1, weight_kg=100, volume_m3=1.0, distance_km=10, solo_baseline_inr=500),
            BusinessCostInput(business_id=b2, weight_kg=200, volume_m3=2.0, distance_km=20, solo_baseline_inr=700),
        ],
        total_pooled_cost_inr=0.0,
        method=AllocationMethod.WEIGHT_BASED,
    )
    assert all(s.allocated_cost_inr == 0.0 for s in zero_cost.shares)

    # Verify exact paise reconciliation on fractional INR amounts (₹10.01 and ₹99.99)
    for fractional_inr, expected_paise in ((10.01, 1001), (99.99, 9999)):
        frac_res = allocate_pooled_cost(
            inputs=[
                BusinessCostInput(business_id=b1, weight_kg=100, volume_m3=1.0, distance_km=10, solo_baseline_inr=50),
                BusinessCostInput(business_id=b2, weight_kg=100, volume_m3=1.0, distance_km=10, solo_baseline_inr=50),
                BusinessCostInput(
                    business_id=uuid4(), weight_kg=100, volume_m3=1.0, distance_km=10, solo_baseline_inr=50
                ),
            ],
            total_pooled_cost_inr=fractional_inr,
            method=AllocationMethod.HYBRID,
        )
        assert frac_res.total_pooled_cost_paise == expected_paise
        assert sum(s.allocated_cost_paise for s in frac_res.shares) == expected_paise
        assert round(sum(s.allocated_cost_inr for s in frac_res.shares), 2) == fractional_inr

    with pytest.raises(AppError) as exc_hw:
        allocate_pooled_cost(
            inputs=[
                BusinessCostInput(
                    business_id=b1, weight_kg=10, volume_m3=1.0, distance_km=5, solo_baseline_inr=100
                )
            ],
            total_pooled_cost_inr=100.0,
            method=AllocationMethod.HYBRID,
            hybrid_weights=(0.0, 0.0, 0.0),
        )
    assert exc_hw.value.code == "INVALID_HYBRID_WEIGHTS"


def test_solver_multi_vehicle_timeout_status_and_invalid_matrices() -> None:
    from datetime import UTC, datetime

    provider = HaversineEstimateRoutingProvider()
    points = [
        RoutingPoint(label="d1", lat=16.3067, lng=80.4365),
        RoutingPoint(label="d2", lat=16.2428, lng=80.6401),
        RoutingPoint(label="p1", lat=16.3067, lng=80.4365),
        RoutingPoint(label="drop1", lat=16.5062, lng=80.6480),
        RoutingPoint(label="p2", lat=16.2428, lng=80.6401),
        RoutingPoint(label="drop2", lat=16.5062, lng=80.6480),
    ]
    matrix = provider.get_matrix(points)

    s1, s2 = uuid4(), uuid4()
    b1, b2 = uuid4(), uuid4()
    v1_id, v2_id = uuid4(), uuid4()

    shipments = [
        SolverShipmentInput(
            shipment_id=s1,
            business_id=b1,
            pickup_node=2,
            delivery_node=3,
            weight_kg=800,
            volume_m3=3.0,
            pickup_window_start_min=0,
            pickup_window_end_min=60,
            delivery_deadline_min=180,
        ),
        SolverShipmentInput(
            shipment_id=s2,
            business_id=b2,
            pickup_node=4,
            delivery_node=5,
            weight_kg=800,
            volume_m3=3.0,
            pickup_window_start_min=0,
            pickup_window_end_min=60,
            delivery_deadline_min=180,
        ),
    ]
    vehicles = [
        SolverVehicleInput(
            vehicle_id=v1_id,
            registration_number="AP07M1",
            depot_node=0,
            max_weight_kg=900,
            max_volume_m3=5.0,
            is_covered=True,
            is_active=True,
            is_available=True,
        ),
        SolverVehicleInput(
            vehicle_id=v2_id,
            registration_number="AP07M2",
            depot_node=1,
            max_weight_kg=900,
            max_volume_m3=5.0,
            is_covered=True,
            is_active=True,
            is_available=True,
        ),
    ]

    multi_res = solve_vrptw_pickup_delivery(matrix=matrix, shipments=shipments, vehicles=vehicles)
    assert multi_res.status in {OptimizationStatus.OPTIMAL, OptimizationStatus.FEASIBLE}
    assert len(multi_res.selected_vehicle_ids) == 2
    # Each shipment's pickup and delivery must be on the same vehicle
    veh_by_stop = {(st.stop_type, st.shipment_id): st.vehicle_id for st in multi_res.stops if st.shipment_id}
    assert veh_by_stop[("pickup", s1)] == veh_by_stop[("delivery", s1)]
    assert veh_by_stop[("pickup", s2)] == veh_by_stop[("delivery", s2)]

    # Timeout mapping
    timeout_res = solve_vrptw_pickup_delivery(
        matrix=matrix, shipments=shipments, vehicles=vehicles, time_limit_seconds=0
    )
    assert timeout_res.status == OptimizationStatus.TIMEOUT

    # Invalid routing matrix (non-square / negative)
    bad_matrix = DistanceTimeMatrix(
        distances_km=[[0.0, -5.0], [5.0, 0.0]],
        durations_min=[[0, 10], [10, 0]],
        provider_name="bad",
        data_source="test",
        is_approximate=True,
        retrieved_at=datetime.now(UTC),
    )
    invalid_res = solve_vrptw_pickup_delivery(matrix=bad_matrix, shipments=shipments[:1], vehicles=vehicles[:1])
    assert invalid_res.status == OptimizationStatus.INVALID_INPUT


def test_ortools_status_enum_mapping_and_no_solution_safety(monkeypatch: pytest.MonkeyPatch) -> None:
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2

    rss = routing_enums_pb2.RoutingSearchStatus
    assert rss.ROUTING_NOT_SOLVED == 0
    assert rss.ROUTING_SUCCESS == 1
    assert rss.ROUTING_PARTIAL_SUCCESS_LOCAL_OPTIMUM_NOT_REACHED == 2
    assert rss.ROUTING_FAIL == 3
    assert rss.ROUTING_FAIL_TIMEOUT == 4
    assert rss.ROUTING_INVALID == 5
    assert rss.ROUTING_INFEASIBLE == 6
    assert rss.ROUTING_OPTIMAL == 7

    # Exact status mapping with solution present
    assert map_ortools_status(6, has_solution=True) == OptimizationStatus.NO_SOLUTION
    assert map_ortools_status(7, has_solution=True) == OptimizationStatus.OPTIMAL
    assert map_ortools_status(1, has_solution=True) == OptimizationStatus.FEASIBLE
    assert map_ortools_status(2, has_solution=True) == OptimizationStatus.FEASIBLE
    assert map_ortools_status(4, has_solution=True) == OptimizationStatus.TIMEOUT
    assert map_ortools_status(5, has_solution=True) == OptimizationStatus.INVALID_INPUT
    assert map_ortools_status(3, has_solution=True) == OptimizationStatus.NO_SOLUTION
    assert map_ortools_status(0, has_solution=True) == OptimizationStatus.NO_SOLUTION
    assert map_ortools_status(999, has_solution=True) == OptimizationStatus.NO_SOLUTION

    # Without a solution object, NEVER return OPTIMAL or FEASIBLE
    for code in (0, 1, 2, 3, 4, 5, 6, 7, 999):
        res_status = map_ortools_status(code, has_solution=False)
        assert res_status not in {OptimizationStatus.OPTIMAL, OptimizationStatus.FEASIBLE}

    # End-to-end solver check: when SolveWithParameters returns None and status() == 6 (ROUTING_INFEASIBLE)
    provider = HaversineEstimateRoutingProvider()
    matrix = provider.get_matrix(
        [
            RoutingPoint(label="d", lat=16.3067, lng=80.4365),
            RoutingPoint(label="p", lat=16.3067, lng=80.4365),
            RoutingPoint(label="drop", lat=16.5062, lng=80.6480),
        ]
    )
    shipment = SolverShipmentInput(
        shipment_id=uuid4(),
        business_id=uuid4(),
        pickup_node=1,
        delivery_node=2,
        weight_kg=100,
        volume_m3=1.0,
        pickup_window_start_min=0,
        pickup_window_end_min=60,
        delivery_deadline_min=180,
    )
    vehicle = SolverVehicleInput(
        vehicle_id=uuid4(),
        registration_number="AP07REG1",
        depot_node=0,
        max_weight_kg=500,
        max_volume_m3=5.0,
        is_covered=True,
        is_active=True,
        is_available=True,
    )

    monkeypatch.setattr(pywrapcp.RoutingModel, "SolveWithParameters", lambda self, params: None)
    monkeypatch.setattr(pywrapcp.RoutingModel, "status", lambda self: rss.ROUTING_INFEASIBLE)
    infeasible_res = solve_vrptw_pickup_delivery(matrix=matrix, shipments=[shipment], vehicles=[vehicle])
    assert infeasible_res.status == OptimizationStatus.NO_SOLUTION
    assert infeasible_res.stops == []

    # Even if status() reports 7 (ROUTING_OPTIMAL) with solution=None, never report OPTIMAL/FEASIBLE
    monkeypatch.setattr(pywrapcp.RoutingModel, "status", lambda self: rss.ROUTING_OPTIMAL)
    no_sol_res = solve_vrptw_pickup_delivery(matrix=matrix, shipments=[shipment], vehicles=[vehicle])
    assert no_sol_res.status == OptimizationStatus.NO_SOLUTION
    assert no_sol_res.stops == []
