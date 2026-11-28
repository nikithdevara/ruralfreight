import math
from dataclasses import dataclass
from datetime import UTC, datetime

from app.models.logistics import Shipment, ShipmentStatus, Vehicle, VehicleStatus


@dataclass(frozen=True)
class ConstraintCheckResult:
    name: str
    passed: bool
    is_hard: bool
    detail: str


@dataclass(frozen=True)
class CompatibilityWeights:
    pickup_proximity: int = 30
    delivery_proximity: int = 30
    time_window: int = 20
    stackability: int = 10
    cargo_synergy: int = 10


@dataclass(frozen=True)
class CompatibilityEvaluation:
    is_feasible: bool
    score: int
    category: str
    pickup_proximity_km: float | None
    delivery_proximity_km: float | None
    distance_source: str
    scoring_note: str
    checks: list[ConstraintCheckResult]
    compatibility_reasons: list[str]
    rejection_reasons: list[str]


def haversine_km(
    lat1: float | None,
    lng1: float | None,
    lat2: float | None,
    lng2: float | None,
) -> float | None:
    if lat1 is None or lng1 is None or lat2 is None or lng2 is None:
        return None
    r_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lng2 - lng1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2) ** 2
    )
    return round(2 * r_km * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def evaluate_shipment_compatibility(
    primary: Shipment,
    candidate: Shipment,
    *,
    vehicle: Vehicle | None = None,
    weights: CompatibilityWeights = CompatibilityWeights(),
    max_detour_km: float = 35.0,
    max_window_gap_minutes: int = 180,
) -> CompatibilityEvaluation:
    checks: list[ConstraintCheckResult] = []
    compat_reasons: list[str] = []
    reject_reasons: list[str] = []

    # 1. Hard: Shipment status eligibility
    both_submitted = (
        primary.status == ShipmentStatus.SUBMITTED.value
        and candidate.status == ShipmentStatus.SUBMITTED.value
    )
    checks.append(
        ConstraintCheckResult(
            name="shipment_eligibility",
            passed=both_submitted,
            is_hard=True,
            detail=(
                "Both shipments are in 'submitted' status."
                if both_submitted
                else f"Ineligible statuses: {primary.status} / {candidate.status}."
            ),
        )
    )

    # 2. Hard: Pickup proximity (geographical approximation)
    pickup_km = haversine_km(
        primary.pickup_lat,
        primary.pickup_lng,
        candidate.pickup_lat,
        candidate.pickup_lng,
    )
    if pickup_km is not None:
        pickup_ok = pickup_km <= max_detour_km
        pickup_detail = (
            f"Pickup geographical distance is {pickup_km} km (limit {max_detour_km} km)."
        )
    else:
        pickup_ok = primary.pickup_town.strip().lower() == candidate.pickup_town.strip().lower()
        pickup_detail = (
            "Pickup towns match (coordinates absent)."
            if pickup_ok
            else "Pickup coordinates missing and towns differ."
        )
    checks.append(
        ConstraintCheckResult(
            name="pickup_proximity",
            passed=pickup_ok,
            is_hard=True,
            detail=pickup_detail,
        )
    )

    # 3. Hard: Delivery proximity (geographical approximation)
    drop_km = haversine_km(
        primary.drop_lat,
        primary.drop_lng,
        candidate.drop_lat,
        candidate.drop_lng,
    )
    if drop_km is not None:
        drop_ok = drop_km <= max_detour_km
        drop_detail = (
            f"Delivery geographical distance is {drop_km} km (limit {max_detour_km} km)."
        )
    else:
        drop_ok = primary.drop_town.strip().lower() == candidate.drop_town.strip().lower()
        drop_detail = (
            "Delivery towns match (coordinates absent)."
            if drop_ok
            else "Delivery coordinates missing and towns differ."
        )
    checks.append(
        ConstraintCheckResult(
            name="delivery_proximity",
            passed=drop_ok,
            is_hard=True,
            detail=drop_detail,
        )
    )

    # 4. Hard: Time-window compatibility (pickup alignment + cross-deadline sanity)
    p1_start, p1_end = _as_utc(primary.pickup_window_start), _as_utc(primary.pickup_window_end)
    p2_start, p2_end = _as_utc(candidate.pickup_window_start), _as_utc(candidate.pickup_window_end)
    d1_end, d2_end = _as_utc(primary.delivery_deadline), _as_utc(candidate.delivery_deadline)
    overlap_start = max(p1_start, p2_start)
    overlap_end = min(p1_end, p2_end)
    gap_minutes = int((overlap_start - overlap_end).total_seconds() / 60)
    deadline_feasible = d1_end >= p2_start and d2_end >= p1_start
    time_ok = gap_minutes <= max_window_gap_minutes and deadline_feasible
    checks.append(
        ConstraintCheckResult(
            name="time_window_compatibility",
            passed=time_ok,
            is_hard=True,
            detail=(
                "Pickup windows and deadlines align (screening only; route verified in optimization)."
                if time_ok and gap_minutes <= 0
                else (
                    f"Pickup windows are {gap_minutes} min apart (limit {max_window_gap_minutes} min)."
                    if deadline_feasible
                    else "Delivery deadline precedes partner pickup window."
                )
            ),
        )
    )

    # 5. Hard: Cargo compatibility (perishables vs non-perishables)
    c1 = primary.cargo
    c2 = candidate.cargo
    perishable_conflict = (c1.category == "perishable") != (c2.category == "perishable")
    cargo_ok = not perishable_conflict
    checks.append(
        ConstraintCheckResult(
            name="cargo_compatibility",
            passed=cargo_ok,
            is_hard=True,
            detail=(
                "Cargo categories are mutually compatible."
                if cargo_ok
                else "Perishable cargo cannot be mixed with ambient non-perishable cargo."
            ),
        )
    )

    # 6. Soft: Stackability synergy
    stack_ok = c1.is_stackable and c2.is_stackable
    checks.append(
        ConstraintCheckResult(
            name="stackability_preference",
            passed=stack_ok,
            is_hard=False,
            detail=(
                "Both cargoes are stackable."
                if stack_ok
                else "At least one cargo is non-stackable; floor-only placement required."
            ),
        )
    )

    # 7. Hard (when vehicle provided): Vehicle capacity & covered-body suitability
    combined_weight = c1.weight_kg + c2.weight_kg
    combined_volume = c1.volume_m3 + c2.volume_m3
    if vehicle is not None:
        v_active = vehicle.is_active and vehicle.status == VehicleStatus.AVAILABLE.value
        wt_ok = combined_weight <= vehicle.available_weight_kg
        vol_ok = combined_volume <= vehicle.available_volume_m3
        needs_cover = c1.requires_covered_body or c2.requires_covered_body
        cover_ok = (not needs_cover) or vehicle.is_covered
        vehicle_ok = v_active and wt_ok and vol_ok and cover_ok
        checks.append(
            ConstraintCheckResult(
                name="vehicle_suitability",
                passed=vehicle_ok,
                is_hard=True,
                detail=(
                    f"Vehicle {vehicle.registration_number} fits {combined_weight} kg / {combined_volume:.2f} m³."
                    if vehicle_ok
                    else f"Vehicle {vehicle.registration_number} failed capacity/availability/body check."
                ),
            )
        )

    is_feasible = all(chk.passed for chk in checks if chk.is_hard)

    # Deterministic heuristic scoring (0-100) using configurable weights:
    p_score = (
        max(0, round(weights.pickup_proximity * (1 - (pickup_km / max_detour_km))))
        if pickup_km is not None
        else (round(weights.pickup_proximity * 0.5) if pickup_ok else 0)
    )
    d_score = (
        max(0, round(weights.delivery_proximity * (1 - (drop_km / max_detour_km))))
        if drop_km is not None
        else (round(weights.delivery_proximity * 0.5) if drop_ok else 0)
    )
    t_score = (
        weights.time_window
        if gap_minutes <= 0 and time_ok
        else (
            max(0, round(weights.time_window * (1 - gap_minutes / max_window_gap_minutes)))
            if time_ok
            else 0
        )
    )
    s_score = weights.stackability if stack_ok else round(weights.stackability * 0.4)
    c_score = weights.cargo_synergy if cargo_ok else 0
    total_score = max(0, min(100, p_score + d_score + t_score + s_score + c_score))

    for chk in checks:
        if chk.passed:
            compat_reasons.append(chk.detail)
        else:
            reject_reasons.append(chk.detail)

    if not is_feasible:
        category = "incompatible"
    elif total_score >= 80:
        category = "highly_compatible"
    elif total_score >= 60:
        category = "compatible"
    else:
        category = "marginal"

    distance_source = (
        "haversine_geographical_approximation"
        if (pickup_km is not None and drop_km is not None)
        else "town_fallback_coordinates_missing"
    )

    return CompatibilityEvaluation(
        is_feasible=is_feasible,
        score=total_score,
        category=category,
        pickup_proximity_km=pickup_km,
        delivery_proximity_km=drop_km,
        distance_source=distance_source,
        scoring_note=(
            "Heuristic compatibility screening score only; not a road-route feasibility or savings prediction."
        ),
        checks=checks,
        compatibility_reasons=compat_reasons,
        rejection_reasons=reject_reasons,
    )
