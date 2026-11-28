import json
from datetime import UTC, datetime
from uuid import UUID

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.engines.cost_allocation.allocator import (
    BusinessCostInput,
    allocate_pooled_cost,
    inr_to_paise,
)
from app.engines.optimization.solver import (
    OptimizationStatus,
    SolverShipmentInput,
    SolverVehicleInput,
    solve_vrptw_pickup_delivery,
)
from app.integrations.routing import (
    ExternalRoutingServiceProvider,
    HaversineEstimateRoutingProvider,
    RoutingPoint,
    RoutingProvider,
)
from app.models.logistics import Shipment, Vehicle, VehicleStatus
from app.models.pooling import IdempotencyRecord, PoolingProposal, ProposalStatus
from app.models.routing import CostAllocation, RoutePlan, RouteStop
from app.models.user import User, UserRole
from app.repositories.pooling_repository import PoolingRepository
from app.repositories.route_repository import RouteRepository
from app.repositories.vehicle_repository import VehicleRepository
from app.schemas.routing import (
    AllocateCostsRequest,
    CostAllocationResponse,
    OptimizeRouteRequest,
    ReorderStopsRequest,
    RoutePlanResponse,
    RouteStopResponse,
    UpdateStopRequest,
)
from app.services.pooling_service import _ensure_proposal_access, _log_audit

IDEMPOTENCY_TTL_HOURS = 24


def get_routing_provider() -> RoutingProvider:
    settings = get_settings()
    if settings.routing_provider == "external" and settings.routing_provider_url:
        return ExternalRoutingServiceProvider(base_url=settings.routing_provider_url)
    return HaversineEstimateRoutingProvider()


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _minutes_between(reference: datetime, target: datetime) -> int:
    delta = _ensure_utc(target) - _ensure_utc(reference)
    return max(0, int(round(delta.total_seconds() / 60.0)))


def _to_response(route_plan: RoutePlan) -> RoutePlanResponse:
    notes: list[str] = []
    if route_plan.solver_notes_json:
        try:
            loaded = json.loads(route_plan.solver_notes_json)
            if isinstance(loaded, list):
                notes = [str(item) for item in loaded]
        except json.JSONDecodeError:
            notes = [route_plan.solver_notes_json]

    sorted_stops = sorted(route_plan.stops, key=lambda s: (str(s.vehicle_id), s.stop_sequence))
    return RoutePlanResponse(
        id=route_plan.id,
        proposal_id=route_plan.proposal_id,
        proposal_version=route_plan.proposal_version,
        optimization_status=route_plan.optimization_status,
        routing_provider_name=route_plan.routing_provider_name,
        distance_source=route_plan.distance_source,
        is_approximate=route_plan.is_approximate,
        is_valid=route_plan.is_valid,
        invalidation_reason=route_plan.invalidation_reason,
        total_distance_km=route_plan.total_distance_km,
        total_duration_min=route_plan.total_duration_min,
        total_pooled_cost_paise=route_plan.total_pooled_cost_paise,
        estimated_total_cost_inr=round(route_plan.total_pooled_cost_paise / 100.0, 2),
        allocation_method=route_plan.allocation_method,
        is_manual_override=route_plan.is_manual_override,
        solver_notes=notes,
        stops=[RouteStopResponse.model_validate(s) for s in sorted_stops],
        cost_allocations=[
            CostAllocationResponse(
                id=c.id,
                business_id=c.business_id,
                allocation_method=c.allocation_method,
                weight_kg=c.weight_kg,
                volume_m3=c.volume_m3,
                distance_contribution_km=c.distance_contribution_km,
                share_ratio=c.share_ratio,
                allocated_cost_paise=c.allocated_cost_paise,
                allocated_cost_inr=round(c.allocated_cost_paise / 100.0, 2),
                is_estimate=c.is_estimate,
                explanation=c.explanation,
            )
            for c in sorted(route_plan.cost_allocations, key=lambda item: str(item.business_id))
        ],
        created_at=route_plan.created_at,
        updated_at=route_plan.updated_at,
    )


def _check_idempotency(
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
    payload = json.loads(existing.response_body)
    if payload.get("request_hash") != request_hash:
        raise AppError(
            code="IDEMPOTENCY_CONFLICT",
            message="Idempotency-Key was already used with a different request payload.",
            status_code=status.HTTP_409_CONFLICT,
        )
    return UUID(str(payload["route_plan_id"]))


def _save_idempotency(
    db: Session,
    *,
    user_id: UUID,
    scope: str,
    idempotency_key: str | None,
    request_hash: str,
    route_plan_id: UUID,
) -> None:
    if not idempotency_key:
        return
    record = IdempotencyRecord(
        actor_user_id=user_id,
        endpoint=scope,
        idempotency_key=idempotency_key,
        response_status=201,
        response_body=json.dumps({"request_hash": request_hash, "route_plan_id": str(route_plan_id)}),
    )
    db.add(record)


def _build_cost_allocations(
    *,
    shipments: list[Shipment],
    direct_distances_km: dict[UUID, float],
    total_cost_paise: int,
    method_value: str,
) -> list[CostAllocation]:
    from app.engines.cost_allocation.allocator import AllocationMethod

    method = AllocationMethod(method_value)
    by_business: dict[UUID, dict[str, float]] = {}
    for shipment in shipments:
        entry = by_business.setdefault(
            shipment.business_id,
            {"weight_kg": 0.0, "volume_m3": 0.0, "distance_km": 0.0, "solo_inr": 0.0},
        )
        entry["weight_kg"] += shipment.cargo.weight_kg
        entry["volume_m3"] += shipment.cargo.volume_m3
        entry["distance_km"] += direct_distances_km.get(shipment.id, 0.0)
        entry["solo_inr"] += shipment.estimated_solo_cost_inr

    cost_inputs = [
        BusinessCostInput(
            business_id=biz_id,
            weight_kg=vals["weight_kg"],
            volume_m3=vals["volume_m3"],
            distance_km=vals["distance_km"],
            solo_baseline_inr=vals["solo_inr"],
        )
        for biz_id, vals in by_business.items()
    ]
    alloc_result = allocate_pooled_cost(
        inputs=cost_inputs,
        total_pooled_cost_paise=total_cost_paise,
        method=method,
    )
    rows: list[CostAllocation] = []
    for share in alloc_result.shares:
        vals = by_business[share.business_id]
        explanation = (
            f"Method={alloc_result.method.value}; share={share.allocation_pct:.2f}% "
            f"(weight={share.weight_share_pct:.2f}%, volume={share.volume_share_pct:.2f}%, "
            f"distance={share.distance_share_pct:.2f}%); "
            f"solo_baseline=INR {share.solo_baseline_inr:.2f}; "
            f"estimated_savings=INR {share.estimated_savings_inr:.2f}. "
            f"{alloc_result.methodology_note}"
        )
        rows.append(
            CostAllocation(
                business_id=share.business_id,
                allocation_method=alloc_result.method.value,
                weight_kg=round(vals["weight_kg"], 3),
                volume_m3=round(vals["volume_m3"], 3),
                distance_contribution_km=round(vals["distance_km"], 2),
                share_ratio=round(share.allocation_pct / 100.0, 6),
                allocated_cost_paise=share.allocated_cost_paise,
                is_estimate=alloc_result.is_estimate,
                explanation=explanation,
            )
        )
    return rows


def _load_proposal_shipments(db: Session, proposal: PoolingProposal) -> list[Shipment]:
    shipment_ids = [item.shipment_id for item in proposal.shipments]
    if not shipment_ids:
        return []
    stmt = (
        select(Shipment)
        .where(Shipment.id.in_(shipment_ids))
        .options(joinedload(Shipment.cargo))
    )
    by_id = {s.id: s for s in db.scalars(stmt).unique().all()}
    return [by_id[sid] for sid in shipment_ids if sid in by_id]


def optimize_proposal_route(
    db: Session,
    current_user: User,
    payload: OptimizeRouteRequest,
    *,
    idempotency_key: str | None = None,
    provider: RoutingProvider | None = None,
) -> RoutePlanResponse:
    route_repo = RouteRepository(db)
    request_hash = json.dumps(
        {
            "proposal_id": str(payload.proposal_id),
            "vehicle_ids": [str(v) for v in (payload.vehicle_ids or [])],
            "allocation_method": payload.allocation_method.value,
            "estimated_total_cost_inr": payload.estimated_total_cost_inr,
            "total_pooled_cost_paise": payload.total_pooled_cost_paise,
            "max_route_duration_min": payload.max_route_duration_min,
        },
        sort_keys=True,
    )
    cached_id = _check_idempotency(
        db,
        user_id=current_user.id,
        scope="route_optimize",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
    )
    if cached_id is not None:
        existing_plan = route_repo.get_by_id(cached_id)
        if existing_plan is not None:
            return _to_response(existing_plan)

    proposal_repo = PoolingRepository(db)
    proposal = proposal_repo.get_by_id(payload.proposal_id)
    if proposal is None:
        raise AppError(
            code="PROPOSAL_NOT_FOUND",
            message="Pooling proposal not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _ensure_proposal_access(db, proposal, current_user)

    if proposal.status != ProposalStatus.APPROVED.value:
        raise AppError(
            code="PROPOSAL_NOT_APPROVED",
            message="Only approved pooling proposals can be route-optimized.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if not proposal.shipments:
        raise AppError(
            code="EMPTY_PROPOSAL",
            message="Proposal contains no shipments to optimize.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    vehicle_ids = payload.vehicle_ids or ([proposal.vehicle_id] if proposal.vehicle_id else [])
    if not vehicle_ids:
        raise AppError(
            code="NO_VEHICLE_ASSIGNED",
            message="Assign a vehicle to the proposal or pass vehicle_ids to optimize.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    vehicle_repo = VehicleRepository(db)
    vehicles: list[Vehicle] = []
    for vid in vehicle_ids:
        vehicle = vehicle_repo.get_by_id(vid)
        if vehicle is None:
            raise AppError(
                code="VEHICLE_NOT_FOUND",
                message=f"Vehicle {vid} not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if not vehicle.is_active or vehicle.status != VehicleStatus.AVAILABLE.value:
            raise AppError(
                code="VEHICLE_UNAVAILABLE",
                message=f"Vehicle {vehicle.registration_number} is inactive or unavailable.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        vehicles.append(vehicle)

    shipments = _load_proposal_shipments(db, proposal)
    for shipment in shipments:
        if (
            shipment.pickup_lat is None
            or shipment.pickup_lng is None
            or shipment.drop_lat is None
            or shipment.drop_lng is None
        ):
            raise AppError(
                code="MISSING_COORDINATES",
                message=f"Shipment {shipment.reference_code} is missing pickup or drop coordinates.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

    # Build routing points: vehicle depots first, then each shipment's pickup and delivery.
    first_shipment = shipments[0]
    points: list[RoutingPoint] = []
    vehicle_depot_node: dict[UUID, int] = {}
    for vehicle in vehicles:
        idx = len(points)
        vehicle_depot_node[vehicle.id] = idx
        lat = vehicle.latitude if vehicle.latitude is not None else first_shipment.pickup_lat
        lng = vehicle.longitude if vehicle.longitude is not None else first_shipment.pickup_lng
        points.append(RoutingPoint(label=f"depot:{vehicle.registration_number}", lat=lat, lng=lng))

    reference_time = min(_ensure_utc(s.pickup_window_start) for s in shipments)
    shipment_nodes: dict[UUID, tuple[int, int]] = {}
    solver_shipments: list[SolverShipmentInput] = []
    shipment_by_id: dict[UUID, Shipment] = {}

    for shipment in shipments:
        shipment_by_id[shipment.id] = shipment
        pickup_idx = len(points)
        points.append(
            RoutingPoint(
                label=f"pickup:{shipment.reference_code}",
                lat=shipment.pickup_lat,
                lng=shipment.pickup_lng,
            )
        )
        delivery_idx = len(points)
        points.append(
            RoutingPoint(
                label=f"delivery:{shipment.reference_code}",
                lat=shipment.drop_lat,
                lng=shipment.drop_lng,
            )
        )
        shipment_nodes[shipment.id] = (pickup_idx, delivery_idx)
        solver_shipments.append(
            SolverShipmentInput(
                shipment_id=shipment.id,
                business_id=shipment.business_id,
                pickup_node=pickup_idx,
                delivery_node=delivery_idx,
                weight_kg=shipment.cargo.weight_kg,
                volume_m3=shipment.cargo.volume_m3,
                pickup_window_start_min=_minutes_between(reference_time, shipment.pickup_window_start),
                pickup_window_end_min=_minutes_between(reference_time, shipment.pickup_window_end),
                delivery_deadline_min=_minutes_between(reference_time, shipment.delivery_deadline),
                service_minutes=15,
                requires_covered_body=shipment.cargo.requires_covered_body,
            )
        )

    solver_vehicles = [
        SolverVehicleInput(
            vehicle_id=v.id,
            registration_number=v.registration_number,
            depot_node=vehicle_depot_node[v.id],
            max_weight_kg=v.available_weight_kg,
            max_volume_m3=v.available_volume_m3,
            is_covered=v.is_covered,
            is_active=v.is_active,
            is_available=(v.status == VehicleStatus.AVAILABLE.value),
        )
        for v in vehicles
    ]

    active_provider = provider or get_routing_provider()
    matrix = active_provider.get_matrix(points)

    result = solve_vrptw_pickup_delivery(
        matrix=matrix,
        shipments=solver_shipments,
        vehicles=solver_vehicles,
        max_route_duration_min=payload.max_route_duration_min,
        time_limit_seconds=payload.time_limit_seconds,
    )

    if result.status == OptimizationStatus.TIMEOUT:
        raise AppError(
            code="OPTIMIZATION_TIMEOUT",
            message="Route optimization timed out before finding a feasible solution.",
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
        )
    if result.status in {OptimizationStatus.NO_SOLUTION, OptimizationStatus.INVALID_INPUT}:
        raise AppError(
            code="OPTIMIZATION_INFEASIBLE",
            message=(
                f"No feasible route found ({result.status.value}) under vehicle capacity, "
                "suitability, and time-window constraints."
            ),
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    # Mark any prior valid route plans for this proposal as superseded/invalid.
    for old_plan in route_repo.list_for_proposal(proposal.id):
        if old_plan.is_valid:
            old_plan.is_valid = False
            old_plan.invalidation_reason = "Superseded by newer route optimization."

    if payload.total_pooled_cost_paise is not None:
        total_cost_paise = payload.total_pooled_cost_paise
    elif payload.estimated_total_cost_inr is not None:
        total_cost_paise = inr_to_paise(payload.estimated_total_cost_inr)
    else:
        estimated_inr = max(500.0, round(result.total_distance_km * 32.0 + result.total_duration_min * 1.5, 2))
        total_cost_paise = inr_to_paise(estimated_inr)

    direct_distances_km = {
        s.id: matrix.distances_km[shipment_nodes[s.id][0]][shipment_nodes[s.id][1]]
        for s in shipments
    }
    allocations = _build_cost_allocations(
        shipments=shipments,
        direct_distances_km=direct_distances_km,
        total_cost_paise=total_cost_paise,
        method_value=payload.allocation_method.value,
    )

    solver_notes = [
        f"Solver status: {result.status.value} in {result.execution_time_ms} ms.",
        (
            f"Weight utilization: {result.weight_utilization_pct:.1f}%, "
            f"Volume utilization: {result.volume_utilization_pct:.1f}%."
        ),
    ]
    if result.is_approximate:
        solver_notes.append(
            f"Distance/duration source is '{result.data_source}' (geographical approximation, not live road network)."
        )

    route_plan = RoutePlan(
        proposal_id=proposal.id,
        proposal_version=proposal.version,
        created_by_user_id=current_user.id,
        optimization_status=result.status.value.lower(),
        routing_provider_name=matrix.provider_name,
        distance_source=matrix.data_source,
        is_approximate=matrix.is_approximate,
        is_valid=True,
        total_distance_km=result.total_distance_km,
        total_duration_min=result.total_duration_min,
        total_pooled_cost_paise=total_cost_paise,
        allocation_method=payload.allocation_method.value,
        is_manual_override=False,
        solver_notes_json=json.dumps(solver_notes),
    )

    # Persist pickup/delivery stops with cumulative vehicle load tracking
    running_weight: dict[UUID, float] = {}
    running_volume: dict[UUID, float] = {}
    seq_by_vehicle: dict[UUID, int] = {}

    for solved_stop in result.stops:
        if solved_stop.shipment_id is None:
            continue
        shipment = shipment_by_id[solved_stop.shipment_id]
        vid = solved_stop.vehicle_id
        seq_by_vehicle[vid] = seq_by_vehicle.get(vid, 0) + 1
        wt = running_weight.get(vid, 0.0)
        vol = running_volume.get(vid, 0.0)
        if solved_stop.stop_type == "pickup":
            wt += shipment.cargo.weight_kg
            vol += shipment.cargo.volume_m3
            loc_name = f"{shipment.pickup_label} ({shipment.pickup_town})"
            lat = shipment.pickup_lat or 0.0
            lng = shipment.pickup_lng or 0.0
            tw_start = _minutes_between(reference_time, shipment.pickup_window_start)
            tw_end = _minutes_between(reference_time, shipment.pickup_window_end)
        else:
            wt = max(0.0, wt - shipment.cargo.weight_kg)
            vol = max(0.0, vol - shipment.cargo.volume_m3)
            loc_name = f"{shipment.drop_label} ({shipment.drop_town})"
            lat = shipment.drop_lat or 0.0
            lng = shipment.drop_lng or 0.0
            tw_start = 0
            tw_end = _minutes_between(reference_time, shipment.delivery_deadline)
        running_weight[vid] = wt
        running_volume[vid] = vol

        route_plan.stops.append(
            RouteStop(
                vehicle_id=vid,
                shipment_id=shipment.id,
                stop_sequence=seq_by_vehicle[vid],
                stop_type=solved_stop.stop_type,
                location_name=loc_name,
                lat=lat,
                lng=lng,
                planned_arrival_min=solved_stop.arrival_min,
                planned_departure_min=solved_stop.departure_min,
                service_duration_min=solved_stop.service_min,
                cumulative_load_kg=round(wt, 3),
                cumulative_volume_m3=round(vol, 3),
                time_window_start_min=tw_start,
                time_window_end_min=tw_end,
                is_constraint_valid=True,
            )
        )

    for alloc in allocations:
        route_plan.cost_allocations.append(alloc)

    route_repo.create(route_plan)
    _save_idempotency(
        db,
        user_id=current_user.id,
        scope="route_optimize",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        route_plan_id=route_plan.id,
    )
    _log_audit(
        db,
        actor_user_id=current_user.id,
        action="route_optimized",
        entity_type="route_plan",
        entity_id=route_plan.id,
        details={
            "proposal_id": str(proposal.id),
            "proposal_version": proposal.version,
            "status": route_plan.optimization_status,
            "total_distance_km": route_plan.total_distance_km,
            "is_approximate": route_plan.is_approximate,
        },
    )
    db.commit()
    db.refresh(route_plan)
    return _to_response(route_plan)


def _load_accessible_route_plan(
    db: Session, current_user: User, route_plan_id: UUID
) -> tuple[RoutePlan, PoolingProposal]:
    route_plan = RouteRepository(db).get_by_id(route_plan_id)
    if route_plan is None:
        raise AppError(
            code="ROUTE_PLAN_NOT_FOUND",
            message="Route plan not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    proposal = PoolingRepository(db).get_by_id(route_plan.proposal_id)
    if proposal is None:
        raise AppError(
            code="PROPOSAL_NOT_FOUND",
            message="Associated pooling proposal not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _ensure_proposal_access(db, proposal, current_user)
    return route_plan, proposal


def get_route_plan(db: Session, current_user: User, route_plan_id: UUID) -> RoutePlanResponse:
    route_plan, _ = _load_accessible_route_plan(db, current_user, route_plan_id)
    return _to_response(route_plan)


def get_route_plan_by_proposal(db: Session, current_user: User, proposal_id: UUID) -> RoutePlanResponse:
    proposal = PoolingRepository(db).get_by_id(proposal_id)
    if proposal is None:
        raise AppError(
            code="PROPOSAL_NOT_FOUND",
            message="Pooling proposal not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _ensure_proposal_access(db, proposal, current_user)
    route_plan = RouteRepository(db).get_latest_for_proposal(proposal_id)
    if route_plan is None:
        raise AppError(
            code="ROUTE_PLAN_NOT_FOUND",
            message="No route plan found for this proposal.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return _to_response(route_plan)


def reorder_route_stops(
    db: Session,
    current_user: User,
    route_plan_id: UUID,
    payload: ReorderStopsRequest,
    *,
    provider: RoutingProvider | None = None,
) -> RoutePlanResponse:
    if current_user.role not in {UserRole.BUSINESS.value, UserRole.TRANSPORTER.value, UserRole.ADMIN.value}:
        raise AppError(
            code="FORBIDDEN",
            message="Insufficient permissions to reorder route stops.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    route_plan, proposal = _load_accessible_route_plan(db, current_user, route_plan_id)
    if not route_plan.is_valid or route_plan.proposal_version != proposal.version:
        raise AppError(
            code="STALE_ROUTE_PLAN",
            message="Route plan is stale or invalidated; re-optimize the proposal first.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    vehicle_ids_in_plan = {s.vehicle_id for s in route_plan.stops}
    target_vehicle_id = payload.vehicle_id
    if target_vehicle_id is None:
        if len(vehicle_ids_in_plan) != 1:
            raise AppError(
                code="VEHICLE_ID_REQUIRED",
                message="Specify vehicle_id when reordering stops in a multi-vehicle route plan.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        target_vehicle_id = next(iter(vehicle_ids_in_plan))

    target_stops = [s for s in route_plan.stops if s.vehicle_id == target_vehicle_id]
    stop_by_id = {s.id: s for s in target_stops}
    if len(payload.stop_ids) != len(target_stops) or set(payload.stop_ids) != set(stop_by_id.keys()):
        raise AppError(
            code="INVALID_STOP_PERMUTATION",
            message="stop_ids must be an exact permutation of the target vehicle's stops.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    reordered = [stop_by_id[sid] for sid in payload.stop_ids]

    # Revalidate pickup-before-delivery precedence
    seen_pickups: set[UUID] = set()
    for stop in reordered:
        if stop.stop_type == "pickup":
            seen_pickups.add(stop.shipment_id)
        elif stop.stop_type == "delivery" and stop.shipment_id not in seen_pickups:
            raise AppError(
                code="PRECEDENCE_VIOLATION",
                message=f"Invalid stop order: delivery for shipment {stop.shipment_id} precedes its pickup.",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

    vehicle = VehicleRepository(db).get_by_id(target_vehicle_id)
    if vehicle is None:
        raise AppError(code="VEHICLE_NOT_FOUND", message="Vehicle not found.", status_code=status.HTTP_404_NOT_FOUND)

    shipment_by_id = {s.id: s for s in _load_proposal_shipments(db, proposal)}

    # Recompute distances, arrival/departure times, cumulative loads, and capacity/window checks
    active_provider = provider or get_routing_provider()
    points = [RoutingPoint(label=s.location_name, lat=s.lat, lng=s.lng) for s in reordered]
    matrix = active_provider.get_matrix(points)

    running_wt = 0.0
    running_vol = 0.0
    current_time = reordered[0].planned_arrival_min
    total_dist = 0.0

    # Temporarily shift stop_sequence to avoid unique constraint collision on flush
    for idx, stop in enumerate(reordered):
        stop.stop_sequence = -(idx + 1)
    db.flush()

    for idx, stop in enumerate(reordered):
        if idx > 0:
            leg_dist = matrix.distances_km[idx - 1][idx]
            leg_dur = matrix.durations_min[idx - 1][idx]
            total_dist += leg_dist
            current_time += leg_dur

        shipment = shipment_by_id[stop.shipment_id]
        if stop.stop_type == "pickup":
            running_wt += shipment.cargo.weight_kg
            running_vol += shipment.cargo.volume_m3
        else:
            running_wt = max(0.0, running_wt - shipment.cargo.weight_kg)
            running_vol = max(0.0, running_vol - shipment.cargo.volume_m3)

        if running_wt > vehicle.available_weight_kg + 1e-6 or running_vol > vehicle.available_volume_m3 + 1e-6:
            raise AppError(
                code="CAPACITY_EXCEEDED",
                message=f"Reordered sequence exceeds vehicle capacity at stop {idx + 1} ({stop.location_name}).",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        arrival = current_time
        if stop.time_window_start_min is not None and arrival < stop.time_window_start_min:
            arrival = stop.time_window_start_min

        is_valid_tw = True
        note = None
        if stop.time_window_end_min is not None and arrival > stop.time_window_end_min:
            is_valid_tw = False
            note = f"Estimated arrival ({arrival} min) exceeds time window end ({stop.time_window_end_min} min)."

        stop.stop_sequence = idx + 1
        stop.planned_arrival_min = arrival
        stop.planned_departure_min = arrival + stop.service_duration_min
        stop.cumulative_load_kg = round(running_wt, 3)
        stop.cumulative_volume_m3 = round(running_vol, 3)
        stop.is_constraint_valid = is_valid_tw
        stop.validation_note = note
        current_time = stop.planned_departure_min

    route_plan.total_distance_km = round(total_dist, 2)
    route_plan.total_duration_min = max(0, current_time - reordered[0].planned_arrival_min)
    route_plan.is_manual_override = True
    route_plan.optimization_status = "manual_edited"
    route_plan.routing_provider_name = matrix.provider_name
    route_plan.distance_source = matrix.data_source
    route_plan.is_approximate = matrix.is_approximate

    _log_audit(
        db,
        actor_user_id=current_user.id,
        action="route_stops_reordered",
        entity_type="route_plan",
        entity_id=route_plan.id,
        details={"vehicle_id": str(target_vehicle_id), "stop_count": len(reordered)},
    )
    db.commit()
    db.refresh(route_plan)
    return _to_response(route_plan)


def update_route_stop(
    db: Session,
    current_user: User,
    route_plan_id: UUID,
    stop_id: UUID,
    payload: UpdateStopRequest,
) -> RoutePlanResponse:
    route_plan, proposal = _load_accessible_route_plan(db, current_user, route_plan_id)
    if not route_plan.is_valid or route_plan.proposal_version != proposal.version:
        raise AppError(
            code="STALE_ROUTE_PLAN",
            message="Route plan is stale or invalidated; re-optimize the proposal first.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    stop = RouteRepository(db).get_stop(route_plan_id, stop_id)
    if stop is None:
        raise AppError(
            code="ROUTE_STOP_NOT_FOUND",
            message="Route stop not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    if payload.service_duration_min is not None:
        stop.service_duration_min = payload.service_duration_min
    if payload.planned_arrival_min is not None:
        stop.planned_arrival_min = payload.planned_arrival_min
    if payload.planned_departure_min is not None:
        if payload.planned_departure_min < stop.planned_arrival_min:
            raise AppError(
                code="INVALID_STOP_TIMES",
                message="Departure time cannot be earlier than arrival time.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        stop.planned_departure_min = payload.planned_departure_min
    else:
        stop.planned_departure_min = stop.planned_arrival_min + stop.service_duration_min

    if stop.time_window_end_min is not None and stop.planned_arrival_min > stop.time_window_end_min:
        stop.is_constraint_valid = False
        stop.validation_note = (
            f"Manual arrival ({stop.planned_arrival_min} min) exceeds time window end ({stop.time_window_end_min} min)."
        )
    else:
        stop.is_constraint_valid = True
        stop.validation_note = None

    route_plan.is_manual_override = True
    route_plan.optimization_status = "manual_edited"
    _log_audit(
        db,
        actor_user_id=current_user.id,
        action="route_stop_updated",
        entity_type="route_stop",
        entity_id=stop.id,
        details={"route_plan_id": str(route_plan.id)},
    )
    db.commit()
    db.refresh(route_plan)
    return _to_response(route_plan)


def reallocate_route_costs(
    db: Session,
    current_user: User,
    route_plan_id: UUID,
    payload: AllocateCostsRequest,
    *,
    idempotency_key: str | None = None,
    provider: RoutingProvider | None = None,
) -> RoutePlanResponse:
    request_hash = json.dumps(
        {
            "route_plan_id": str(route_plan_id),
            "allocation_method": payload.allocation_method.value,
            "estimated_total_cost_inr": payload.estimated_total_cost_inr,
            "total_pooled_cost_paise": payload.total_pooled_cost_paise,
        },
        sort_keys=True,
    )
    cached_id = _check_idempotency(
        db,
        user_id=current_user.id,
        scope=f"route_allocate_costs:{route_plan_id}",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
    )
    if cached_id is not None:
        existing_plan = RouteRepository(db).get_by_id(cached_id)
        if existing_plan is not None:
            return _to_response(existing_plan)

    route_plan, proposal = _load_accessible_route_plan(db, current_user, route_plan_id)
    if not route_plan.is_valid or route_plan.proposal_version != proposal.version:
        raise AppError(
            code="STALE_ROUTE_PLAN",
            message="Route plan is stale or invalidated; re-optimize the proposal first.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    shipments = _load_proposal_shipments(db, proposal)
    active_provider = provider or get_routing_provider()
    direct_distances_km: dict[UUID, float] = {}
    for shipment in shipments:
        p = [
            RoutingPoint(label="pickup", lat=shipment.pickup_lat, lng=shipment.pickup_lng),
            RoutingPoint(label="drop", lat=shipment.drop_lat, lng=shipment.drop_lng),
        ]
        m = active_provider.get_matrix(p)
        direct_distances_km[shipment.id] = m.distances_km[0][1]

    if payload.total_pooled_cost_paise is not None:
        total_cost_paise = payload.total_pooled_cost_paise
    elif payload.estimated_total_cost_inr is not None:
        total_cost_paise = inr_to_paise(payload.estimated_total_cost_inr)
    else:
        total_cost_paise = route_plan.total_pooled_cost_paise

    new_allocations = _build_cost_allocations(
        shipments=shipments,
        direct_distances_km=direct_distances_km,
        total_cost_paise=total_cost_paise,
        method_value=payload.allocation_method.value,
    )
    RouteRepository(db).replace_cost_allocations(route_plan, new_allocations)
    route_plan.allocation_method = payload.allocation_method.value
    route_plan.total_pooled_cost_paise = total_cost_paise

    _save_idempotency(
        db,
        user_id=current_user.id,
        scope=f"route_allocate_costs:{route_plan_id}",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        route_plan_id=route_plan.id,
    )
    _log_audit(
        db,
        actor_user_id=current_user.id,
        action="route_costs_allocated",
        entity_type="route_plan",
        entity_id=route_plan.id,
        details={"method": payload.allocation_method.value, "total_pooled_cost_paise": total_cost_paise},
    )
    db.commit()
    db.refresh(route_plan)
    return _to_response(route_plan)
