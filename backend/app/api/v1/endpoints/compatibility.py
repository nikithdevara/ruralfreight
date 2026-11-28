from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.logistics import PaginatedResponse
from app.schemas.pooling import CompatibilityMatchOut
from app.services.pooling_service import discover_compatible_shipments

router = APIRouter(prefix="/compatibility", tags=["Compatibility"])


@router.get(
    "/shipments/{shipment_id}/matches",
    response_model=PaginatedResponse[CompatibilityMatchOut],
)
def discover_matches_endpoint(
    shipment_id: UUID,
    pickup_town: str | None = Query(default=None, alias="pickupTown"),
    drop_town: str | None = Query(default=None, alias="dropTown"),
    only_feasible: bool = Query(default=True, alias="onlyFeasible"),
    vehicle_id: UUID | None = Query(default=None, alias="vehicleId"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize"),
    current_user: User = Depends(require_roles(UserRole.BUSINESS, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CompatibilityMatchOut]:
    return discover_compatible_shipments(
        db,
        shipment_id=shipment_id,
        current_user=current_user,
        pickup_town=pickup_town,
        drop_town=drop_town,
        only_feasible=only_feasible,
        vehicle_id=vehicle_id,
        page=page,
        page_size=page_size,
    )
