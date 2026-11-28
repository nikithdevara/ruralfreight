from uuid import UUID

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.orm import Session

from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.routing import (
    AllocateCostsRequest,
    OptimizeRouteRequest,
    ReorderStopsRequest,
    RoutePlanResponse,
    UpdateStopRequest,
)
from app.services.route_optimization_service import (
    get_route_plan,
    get_route_plan_by_proposal,
    optimize_proposal_route,
    reallocate_route_costs,
    reorder_route_stops,
    update_route_stop,
)

router = APIRouter(prefix="/routes", tags=["Routes & Cost Allocation"])


@router.post("/optimize", response_model=RoutePlanResponse, status_code=status.HTTP_201_CREATED)
def optimize_route_endpoint(
    payload: OptimizeRouteRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(
        require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
) -> RoutePlanResponse:
    return optimize_proposal_route(
        db,
        current_user,
        payload,
        idempotency_key=idempotency_key,
    )


@router.get("/by-proposal/{proposal_id}", response_model=RoutePlanResponse)
def get_route_by_proposal_endpoint(
    proposal_id: UUID,
    current_user: User = Depends(
        require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
) -> RoutePlanResponse:
    return get_route_plan_by_proposal(db, current_user, proposal_id)


@router.get("/{route_plan_id}", response_model=RoutePlanResponse)
def get_route_plan_endpoint(
    route_plan_id: UUID,
    current_user: User = Depends(
        require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
) -> RoutePlanResponse:
    return get_route_plan(db, current_user, route_plan_id)


@router.patch("/{route_plan_id}/stops/reorder", response_model=RoutePlanResponse)
def reorder_stops_endpoint(
    route_plan_id: UUID,
    payload: ReorderStopsRequest,
    current_user: User = Depends(
        require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
) -> RoutePlanResponse:
    return reorder_route_stops(db, current_user, route_plan_id, payload)


@router.patch("/{route_plan_id}/stops/{stop_id}", response_model=RoutePlanResponse)
def update_stop_endpoint(
    route_plan_id: UUID,
    stop_id: UUID,
    payload: UpdateStopRequest,
    current_user: User = Depends(
        require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
) -> RoutePlanResponse:
    return update_route_stop(db, current_user, route_plan_id, stop_id, payload)


@router.post("/{route_plan_id}/allocate-costs", response_model=RoutePlanResponse)
def allocate_costs_endpoint(
    route_plan_id: UUID,
    payload: AllocateCostsRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(
        require_roles(UserRole.BUSINESS, UserRole.TRANSPORTER, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
) -> RoutePlanResponse:
    return reallocate_route_costs(
        db,
        current_user,
        route_plan_id,
        payload,
        idempotency_key=idempotency_key,
    )
