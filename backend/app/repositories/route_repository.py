from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.routing import CostAllocation, RoutePlan, RouteStop


class RouteRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, route_plan_id: UUID) -> RoutePlan | None:
        stmt = (
            select(RoutePlan)
            .where(RoutePlan.id == route_plan_id)
            .options(
                joinedload(RoutePlan.stops),
                joinedload(RoutePlan.cost_allocations),
            )
        )
        return self.db.scalars(stmt).unique().one_or_none()

    def get_latest_for_proposal(self, proposal_id: UUID) -> RoutePlan | None:
        stmt = (
            select(RoutePlan)
            .where(RoutePlan.proposal_id == proposal_id)
            .order_by(RoutePlan.created_at.desc())
            .options(
                joinedload(RoutePlan.stops),
                joinedload(RoutePlan.cost_allocations),
            )
        )
        return self.db.scalars(stmt).unique().first()

    def list_for_proposal(self, proposal_id: UUID) -> list[RoutePlan]:
        stmt = (
            select(RoutePlan)
            .where(RoutePlan.proposal_id == proposal_id)
            .order_by(RoutePlan.created_at.desc())
            .options(
                joinedload(RoutePlan.stops),
                joinedload(RoutePlan.cost_allocations),
            )
        )
        return list(self.db.scalars(stmt).unique().all())

    def create(self, route_plan: RoutePlan) -> RoutePlan:
        self.db.add(route_plan)
        self.db.flush()
        return route_plan

    def replace_cost_allocations(self, route_plan: RoutePlan, allocations: list[CostAllocation]) -> None:
        for existing in list(route_plan.cost_allocations):
            self.db.delete(existing)
        self.db.flush()
        for alloc in allocations:
            route_plan.cost_allocations.append(alloc)
        self.db.flush()

    def get_stop(self, route_plan_id: UUID, stop_id: UUID) -> RouteStop | None:
        stmt = select(RouteStop).where(
            RouteStop.id == stop_id,
            RouteStop.route_plan_id == route_plan_id,
        )
        return self.db.scalars(stmt).one_or_none()
