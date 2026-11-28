from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from uuid import UUID

from fastapi import status

from app.core.exceptions import AppError


class AllocationMethod(StrEnum):
    WEIGHT_BASED = "weight_based"
    VOLUME_BASED = "volume_based"
    DISTANCE_CONTRIBUTION = "distance_contribution"
    HYBRID = "hybrid"


@dataclass(frozen=True)
class BusinessCostInput:
    business_id: UUID
    weight_kg: float
    volume_m3: float
    distance_km: float
    solo_baseline_inr: float


@dataclass(frozen=True)
class BusinessCostShare:
    business_id: UUID
    weight_share_pct: float
    volume_share_pct: float
    distance_share_pct: float
    allocation_pct: float
    allocated_cost_paise: int
    allocated_cost_inr: float
    solo_baseline_inr: float
    estimated_savings_inr: float


@dataclass(frozen=True)
class CostAllocationResult:
    method: AllocationMethod
    total_pooled_cost_paise: int
    total_pooled_cost_inr: float
    shares: list[BusinessCostShare]
    is_estimate: bool
    methodology_note: str


def inr_to_paise(amount_inr: float) -> int:
    return int((Decimal(str(amount_inr)) * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def allocate_pooled_cost(
    *,
    inputs: list[BusinessCostInput],
    total_pooled_cost_inr: float | None = None,
    total_pooled_cost_paise: int | None = None,
    method: AllocationMethod = AllocationMethod.HYBRID,
    hybrid_weights: tuple[float, float, float] = (0.40, 0.30, 0.30),
) -> CostAllocationResult:
    if not inputs:
        raise AppError(
            code="EMPTY_COST_INPUTS",
            message="At least one business cost input is required.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if total_pooled_cost_paise is None:
        if total_pooled_cost_inr is None:
            raise AppError(
                code="INVALID_POOLED_COST",
                message="Either total_pooled_cost_inr or total_pooled_cost_paise is required.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if total_pooled_cost_inr < 0:
            raise AppError(
                code="INVALID_POOLED_COST",
                message="Pooled cost cannot be negative.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        total_paise = inr_to_paise(total_pooled_cost_inr)
    else:
        if total_pooled_cost_paise < 0:
            raise AppError(
                code="INVALID_POOLED_COST",
                message="Pooled cost cannot be negative.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        total_paise = int(total_pooled_cost_paise)

    # Aggregate by business_id so each participating business appears exactly once
    grouped: dict[UUID, BusinessCostInput] = {}
    for item in inputs:
        if item.weight_kg < 0 or item.volume_m3 < 0 or item.distance_km < 0:
            raise AppError(
                code="INVALID_COST_INPUT",
                message="Weight, volume, and distance contributions must be non-negative.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if item.business_id in grouped:
            prev = grouped[item.business_id]
            grouped[item.business_id] = BusinessCostInput(
                business_id=item.business_id,
                weight_kg=prev.weight_kg + item.weight_kg,
                volume_m3=prev.volume_m3 + item.volume_m3,
                distance_km=prev.distance_km + item.distance_km,
                solo_baseline_inr=prev.solo_baseline_inr + item.solo_baseline_inr,
            )
        else:
            grouped[item.business_id] = item

    hw_w, hw_v, hw_d = hybrid_weights
    if hw_w < 0 or hw_v < 0 or hw_d < 0 or (hw_w + hw_v + hw_d) <= 0:
        raise AppError(
            code="INVALID_HYBRID_WEIGHTS",
            message="Hybrid allocation weights must be non-negative and sum to > 0.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    hw_sum = hw_w + hw_v + hw_d
    nw_w, nw_v, nw_d = hw_w / hw_sum, hw_v / hw_sum, hw_d / hw_sum

    biz_list = sorted(grouped.values(), key=lambda b: str(b.business_id))
    n = len(biz_list)
    sum_w = sum(b.weight_kg for b in biz_list)
    sum_v = sum(b.volume_m3 for b in biz_list)
    sum_d = sum(b.distance_km for b in biz_list)

    raw_weights: list[tuple[BusinessCostInput, float, float, float, float]] = []
    for b in biz_list:
        w_ratio = (b.weight_kg / sum_w) if sum_w > 0 else (1.0 / n)
        v_ratio = (b.volume_m3 / sum_v) if sum_v > 0 else (1.0 / n)
        d_ratio = (b.distance_km / sum_d) if sum_d > 0 else (1.0 / n)

        if method == AllocationMethod.WEIGHT_BASED:
            ratio = w_ratio
        elif method == AllocationMethod.VOLUME_BASED:
            ratio = v_ratio
        elif method == AllocationMethod.DISTANCE_CONTRIBUTION:
            ratio = d_ratio
        else:
            ratio = (nw_w * w_ratio) + (nw_v * v_ratio) + (nw_d * d_ratio)

        raw_weights.append((b, w_ratio, v_ratio, d_ratio, ratio))

    total_ratio = sum(r[4] for r in raw_weights) or 1.0

    paise_allocs: list[int] = []
    for _, _, _, _, r in raw_weights:
        norm_r = r / total_ratio
        paise_allocs.append(int(round(total_paise * norm_r)))

    # Deterministic rounding remainder assignment to the largest-share business
    remainder = total_paise - sum(paise_allocs)
    if remainder != 0 and paise_allocs:
        largest_idx = max(range(len(raw_weights)), key=lambda i: raw_weights[i][4])
        paise_allocs[largest_idx] = max(0, paise_allocs[largest_idx] + remainder)

    shares: list[BusinessCostShare] = []
    for idx, (b, w_r, v_r, d_r, r) in enumerate(raw_weights):
        norm_pct = round((r / total_ratio) * 100, 2)
        alloc_paise = paise_allocs[idx]
        alloc_inr = round(alloc_paise / 100.0, 2)
        shares.append(
            BusinessCostShare(
                business_id=b.business_id,
                weight_share_pct=round(w_r * 100, 2),
                volume_share_pct=round(v_r * 100, 2),
                distance_share_pct=round(d_r * 100, 2),
                allocation_pct=norm_pct,
                allocated_cost_paise=alloc_paise,
                allocated_cost_inr=alloc_inr,
                solo_baseline_inr=round(b.solo_baseline_inr, 2),
                estimated_savings_inr=round(max(0.0, b.solo_baseline_inr - alloc_inr), 2),
            )
        )

    return CostAllocationResult(
        method=method,
        total_pooled_cost_paise=total_paise,
        total_pooled_cost_inr=round(total_paise / 100.0, 2),
        shares=shares,
        is_estimate=True,
        methodology_note=(
            f"Estimated allocation using '{method.value}' strategy. "
            "Rounding remainder assigned deterministically to largest share."
        ),
    )
