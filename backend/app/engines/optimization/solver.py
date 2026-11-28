import math
import time
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from app.integrations.routing import DistanceTimeMatrix


class OptimizationStatus(StrEnum):
    OPTIMAL = "OPTIMAL"
    FEASIBLE = "FEASIBLE"
    NO_SOLUTION = "NO_SOLUTION"
    TIMEOUT = "TIMEOUT"
    INVALID_INPUT = "INVALID_INPUT"


@dataclass(frozen=True)
class SolverShipmentInput:
    shipment_id: UUID
    business_id: UUID
    pickup_node: int
    delivery_node: int
    weight_kg: float
    volume_m3: float
    pickup_window_start_min: int
    pickup_window_end_min: int
    delivery_deadline_min: int
    service_minutes: int = 15
    requires_covered_body: bool = True


@dataclass(frozen=True)
class SolverVehicleInput:
    vehicle_id: UUID
    registration_number: str
    depot_node: int
    max_weight_kg: float
    max_volume_m3: float
    is_covered: bool
    is_active: bool
    is_available: bool


@dataclass(frozen=True)
class SolvedStop:
    sequence_order: int
    node_index: int
    stop_type: str
    shipment_id: UUID | None
    vehicle_id: UUID
    arrival_min: int
    departure_min: int
    waiting_min: int
    service_min: int
    distance_from_prev_km: float


@dataclass(frozen=True)
class OptimizationResult:
    status: OptimizationStatus
    selected_vehicle_ids: list[UUID]
    stops: list[SolvedStop]
    total_distance_km: float
    total_duration_min: int
    total_waiting_min: int
    total_service_min: int
    weight_utilization_pct: float
    volume_utilization_pct: float
    execution_time_ms: int
    data_source: str
    is_approximate: bool
    retrieved_at: datetime
    constraint_notes: list[str]


def map_ortools_status(
    status_code: int,
    *,
    has_solution: bool,
    time_limit_seconds: int = 5,
) -> OptimizationStatus:
    """Map OR-Tools RoutingSearchStatus enum values to OptimizationStatus."""
    rss = routing_enums_pb2.RoutingSearchStatus
    if not has_solution:
        if status_code == rss.ROUTING_FAIL_TIMEOUT or time_limit_seconds == 0:
            return OptimizationStatus.TIMEOUT
        if status_code == rss.ROUTING_INVALID:
            return OptimizationStatus.INVALID_INPUT
        return OptimizationStatus.NO_SOLUTION

    if status_code == rss.ROUTING_OPTIMAL:
        return OptimizationStatus.OPTIMAL
    if status_code in (
        rss.ROUTING_SUCCESS,
        rss.ROUTING_PARTIAL_SUCCESS_LOCAL_OPTIMUM_NOT_REACHED,
    ):
        return OptimizationStatus.FEASIBLE
    if status_code == rss.ROUTING_FAIL_TIMEOUT:
        return OptimizationStatus.TIMEOUT
    if status_code == rss.ROUTING_INVALID:
        return OptimizationStatus.INVALID_INPUT
    return OptimizationStatus.NO_SOLUTION


def solve_vrptw_pickup_delivery(
    *,
    matrix: DistanceTimeMatrix,
    shipments: list[SolverShipmentInput],
    vehicles: list[SolverVehicleInput],
    max_route_duration_min: int = 720,
    time_limit_seconds: int = 5,
) -> OptimizationResult:
    start_ts = time.perf_counter()
    notes: list[str] = []

    def _invalid(msg: str) -> OptimizationResult:
        return OptimizationResult(
            status=OptimizationStatus.INVALID_INPUT,
            selected_vehicle_ids=[],
            stops=[],
            total_distance_km=0.0,
            total_duration_min=0,
            total_waiting_min=0,
            total_service_min=0,
            weight_utilization_pct=0.0,
            volume_utilization_pct=0.0,
            execution_time_ms=int((time.perf_counter() - start_ts) * 1000),
            data_source=matrix.data_source,
            is_approximate=matrix.is_approximate,
            retrieved_at=matrix.retrieved_at,
            constraint_notes=[msg],
        )

    if not shipments or not vehicles:
        return _invalid("Shipments and vehicles must be non-empty.")

    num_nodes = len(matrix.distances_km)
    if num_nodes == 0 or len(matrix.durations_min) != num_nodes:
        return _invalid("Routing matrix must be non-empty and have matching distance/duration dimensions.")
    for row_idx in range(num_nodes):
        if len(matrix.distances_km[row_idx]) != num_nodes or len(matrix.durations_min[row_idx]) != num_nodes:
            return _invalid("Routing matrix must be square (N x N).")
        for col_idx in range(num_nodes):
            d_val = matrix.distances_km[row_idx][col_idx]
            t_val = matrix.durations_min[row_idx][col_idx]
            if not math.isfinite(d_val) or d_val < 0 or t_val < 0:
                return _invalid("Routing matrix contains negative or non-finite values.")

    for v in vehicles:
        if v.depot_node < 0 or v.depot_node >= num_nodes:
            return _invalid(f"Vehicle {v.registration_number} has out-of-bounds depot node.")
        if v.max_weight_kg <= 0 or v.max_volume_m3 <= 0:
            return _invalid(f"Vehicle {v.registration_number} must have positive weight and volume capacity.")

    for s in shipments:
        if s.weight_kg <= 0 or s.volume_m3 <= 0:
            return _invalid(f"Shipment {s.shipment_id} must have positive weight and volume.")
        if (
            s.pickup_node < 0
            or s.pickup_node >= num_nodes
            or s.delivery_node < 0
            or s.delivery_node >= num_nodes
            or s.pickup_node == s.delivery_node
        ):
            return _invalid(f"Shipment {s.shipment_id} has invalid or identical pickup/delivery nodes.")
        if s.pickup_window_end_min < max(0, s.pickup_window_start_min):
            return _invalid(f"Shipment {s.shipment_id} has pickup_window_end_min < pickup_window_start_min.")
        if s.delivery_deadline_min < max(0, s.pickup_window_start_min):
            return _invalid(f"Shipment {s.shipment_id} has delivery_deadline_min < pickup_window_start_min.")

    eligible_vehicles = [v for v in vehicles if v.is_active and v.is_available]
    if any(s.requires_covered_body for s in shipments):
        eligible_vehicles = [v for v in eligible_vehicles if v.is_covered]

    if not eligible_vehicles:
        return OptimizationResult(
            status=OptimizationStatus.NO_SOLUTION,
            selected_vehicle_ids=[],
            stops=[],
            total_distance_km=0.0,
            total_duration_min=0,
            total_waiting_min=0,
            total_service_min=0,
            weight_utilization_pct=0.0,
            volume_utilization_pct=0.0,
            execution_time_ms=int((time.perf_counter() - start_ts) * 1000),
            data_source=matrix.data_source,
            is_approximate=matrix.is_approximate,
            retrieved_at=matrix.retrieved_at,
            constraint_notes=["No active, available, body-compatible vehicles."],
        )

    num_nodes = len(matrix.distances_km)
    num_vehicles = len(eligible_vehicles)
    starts = [v.depot_node for v in eligible_vehicles]
    ends = [v.depot_node for v in eligible_vehicles]

    manager = pywrapcp.RoutingIndexManager(num_nodes, num_vehicles, starts, ends)
    routing = pywrapcp.RoutingModel(manager)

    # Distance & cost callback (meters for integer precision)
    def distance_cb(from_index: int, to_index: int) -> int:
        u = manager.IndexToNode(from_index)
        v = manager.IndexToNode(to_index)
        return int(round(matrix.distances_km[u][v] * 1000))

    dist_cb_idx = routing.RegisterTransitCallback(distance_cb)
    routing.SetArcCostEvaluatorOfAllVehicles(dist_cb_idx)

    # Time + service dimension
    service_by_node: dict[int, int] = {}
    for s in shipments:
        service_by_node[s.pickup_node] = s.service_minutes
        service_by_node[s.delivery_node] = s.service_minutes

    def time_cb(from_index: int, to_index: int) -> int:
        u = manager.IndexToNode(from_index)
        v = manager.IndexToNode(to_index)
        return int(matrix.durations_min[u][v] + service_by_node.get(u, 0))

    time_cb_idx = routing.RegisterTransitCallback(time_cb)
    routing.AddDimension(
        time_cb_idx,
        max_route_duration_min,  # allow waiting
        max_route_duration_min,
        False,
        "Time",
    )
    time_dim = routing.GetDimensionOrDie("Time")

    # Apply time windows to pickup and delivery nodes
    for s in shipments:
        p_idx = manager.NodeToIndex(s.pickup_node)
        d_idx = manager.NodeToIndex(s.delivery_node)
        p_start = max(0, s.pickup_window_start_min)
        p_end = max(p_start, s.pickup_window_end_min)
        d_end = max(p_start, s.delivery_deadline_min)
        time_dim.CumulVar(p_idx).SetRange(p_start, min(p_end, max_route_duration_min))
        time_dim.CumulVar(d_idx).SetRange(p_start, min(d_end, max_route_duration_min))

    # Weight dimension (grams/kg integer)
    weight_by_node: dict[int, int] = {}
    volume_by_node: dict[int, int] = {}
    for s in shipments:
        w_int = int(round(s.weight_kg))
        v_int = int(round(s.volume_m3 * 1000))
        weight_by_node[s.pickup_node] = w_int
        weight_by_node[s.delivery_node] = -w_int
        volume_by_node[s.pickup_node] = v_int
        volume_by_node[s.delivery_node] = -v_int

    def weight_cb(from_index: int) -> int:
        return weight_by_node.get(manager.IndexToNode(from_index), 0)

    def volume_cb(from_index: int) -> int:
        return volume_by_node.get(manager.IndexToNode(from_index), 0)

    w_cb_idx = routing.RegisterUnaryTransitCallback(weight_cb)
    v_cb_idx = routing.RegisterUnaryTransitCallback(volume_cb)

    routing.AddDimensionWithVehicleCapacity(
        w_cb_idx,
        0,
        [int(round(v.max_weight_kg)) for v in eligible_vehicles],
        True,
        "Weight",
    )
    routing.AddDimensionWithVehicleCapacity(
        v_cb_idx,
        0,
        [int(round(v.max_volume_m3 * 1000)) for v in eligible_vehicles],
        True,
        "Volume",
    )

    # Pickup & delivery precedence
    node_to_shipment: dict[int, tuple[str, UUID]] = {}
    for s in shipments:
        p_idx = manager.NodeToIndex(s.pickup_node)
        d_idx = manager.NodeToIndex(s.delivery_node)
        routing.AddPickupAndDelivery(p_idx, d_idx)
        routing.solver().Add(routing.VehicleVar(p_idx) == routing.VehicleVar(d_idx))
        routing.solver().Add(time_dim.CumulVar(p_idx) <= time_dim.CumulVar(d_idx))
        node_to_shipment[s.pickup_node] = ("pickup", s.shipment_id)
        node_to_shipment[s.delivery_node] = ("delivery", s.shipment_id)

    search_params = pywrapcp.DefaultRoutingSearchParameters()
    search_params.first_solution_strategy = (
        routing_enums_pb2.FirstSolutionStrategy.PARALLEL_CHEAPEST_INSERTION
    )
    search_params.local_search_metaheuristic = (
        routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    )
    search_params.time_limit.FromSeconds(max(0, time_limit_seconds))

    solution = routing.SolveWithParameters(search_params)
    elapsed_ms = int((time.perf_counter() - start_ts) * 1000)

    solver_status_code = routing.status()
    final_status = map_ortools_status(
        solver_status_code,
        has_solution=solution is not None,
        time_limit_seconds=time_limit_seconds,
    )
    if solution is None or final_status not in {
        OptimizationStatus.OPTIMAL,
        OptimizationStatus.FEASIBLE,
    }:
        notes.append(f"OR-Tools did not produce a valid route (status={solver_status_code}).")
        return OptimizationResult(
            status=final_status,
            selected_vehicle_ids=[],
            stops=[],
            total_distance_km=0.0,
            total_duration_min=0,
            total_waiting_min=0,
            total_service_min=0,
            weight_utilization_pct=0.0,
            volume_utilization_pct=0.0,
            execution_time_ms=elapsed_ms,
            data_source=matrix.data_source,
            is_approximate=matrix.is_approximate,
            retrieved_at=matrix.retrieved_at,
            constraint_notes=notes,
        )

    solved_stops: list[SolvedStop] = []
    selected_vehicles: list[UUID] = []
    total_dist_km = 0.0
    total_dur_min = 0
    total_wait_min = 0
    total_svc_min = 0
    seq = 1

    for v_idx, veh in enumerate(eligible_vehicles):
        idx = routing.Start(v_idx)
        next_idx = solution.Value(routing.NextVar(idx))
        if routing.IsEnd(next_idx):
            continue
        selected_vehicles.append(veh.vehicle_id)
        prev_node = manager.IndexToNode(idx)
        route_start_min = solution.Min(time_dim.CumulVar(idx))
        idx = next_idx

        while not routing.IsEnd(idx):
            node = manager.IndexToNode(idx)
            leg_km = matrix.distances_km[prev_node][node]
            total_dist_km += leg_km
            arrival = solution.Min(time_dim.CumulVar(idx))
            expected_arrival = solution.Min(time_dim.CumulVar(routing.Start(v_idx)))
            if solved_stops:
                expected_arrival = (
                    solved_stops[-1].departure_min + matrix.durations_min[prev_node][node]
                )
            wait_min = max(0, arrival - expected_arrival)
            svc_min = service_by_node.get(node, 0)
            stop_type, shp_id = node_to_shipment.get(node, ("hub", None))
            solved_stops.append(
                SolvedStop(
                    sequence_order=seq,
                    node_index=node,
                    stop_type=stop_type,
                    shipment_id=shp_id,
                    vehicle_id=veh.vehicle_id,
                    arrival_min=arrival,
                    departure_min=arrival + svc_min,
                    waiting_min=wait_min,
                    service_min=svc_min,
                    distance_from_prev_km=round(leg_km, 2),
                )
            )
            total_wait_min += wait_min
            total_svc_min += svc_min
            seq += 1
            prev_node = node
            idx = solution.Value(routing.NextVar(idx))

        end_min = solution.Min(time_dim.CumulVar(idx))
        total_dur_min += max(0, end_min - route_start_min)

    used_weight = sum(s.weight_kg for s in shipments)
    used_volume = sum(s.volume_m3 for s in shipments)
    cap_weight = sum(v.max_weight_kg for v in eligible_vehicles if v.vehicle_id in selected_vehicles)
    cap_volume = sum(v.max_volume_m3 for v in eligible_vehicles if v.vehicle_id in selected_vehicles)

    notes.append(f"OR-Tools solver completed with status={final_status.value}.")
    if matrix.is_approximate:
        notes.append("Distances and durations use geographical approximation (not road routing).")

    return OptimizationResult(
        status=final_status,
        selected_vehicle_ids=selected_vehicles,
        stops=solved_stops,
        total_distance_km=round(total_dist_km, 2),
        total_duration_min=total_dur_min,
        total_waiting_min=total_wait_min,
        total_service_min=total_svc_min,
        weight_utilization_pct=round((used_weight / cap_weight) * 100, 1) if cap_weight > 0 else 0.0,
        volume_utilization_pct=round((used_volume / cap_volume) * 100, 1) if cap_volume > 0 else 0.0,
        execution_time_ms=elapsed_ms,
        data_source=matrix.data_source,
        is_approximate=matrix.is_approximate,
        retrieved_at=matrix.retrieved_at,
        constraint_notes=notes,
    )
