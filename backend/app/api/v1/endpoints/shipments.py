from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.logistics import (
    PaginatedResponse,
    ShipmentCancelRequest,
    ShipmentCreate,
    ShipmentOut,
    ShipmentStatusHistoryOut,
    ShipmentUpdate,
)
from app.services.shipment_service import (
    cancel_shipment,
    create_shipment,
    get_shipment,
    get_shipment_history,
    list_shipments,
    update_shipment,
)

router = APIRouter(prefix="/shipments", tags=["Shipments"])


@router.post("", response_model=ShipmentOut, status_code=status.HTTP_201_CREATED)
def create_shipment_endpoint(
    payload: ShipmentCreate,
    current_user: User = Depends(require_roles(UserRole.BUSINESS)),
    db: Session = Depends(get_db),
) -> ShipmentOut:
    return create_shipment(db, current_user, payload)


@router.get("", response_model=PaginatedResponse[ShipmentOut])
def list_shipments_endpoint(
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    sort_by: str = Query(default="created_at", alias="sortBy"),
    sort_dir: str = Query(default="desc", alias="sortDir"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize"),
    current_user: User = Depends(require_roles(UserRole.BUSINESS, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ShipmentOut]:
    return list_shipments(
        db,
        current_user,
        status_filter=status_filter,
        search=search,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        page_size=page_size,
    )


@router.get("/{shipment_id}", response_model=ShipmentOut)
def get_shipment_endpoint(
    shipment_id: UUID,
    current_user: User = Depends(require_roles(UserRole.BUSINESS, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> ShipmentOut:
    return get_shipment(db, shipment_id, current_user)


@router.patch("/{shipment_id}", response_model=ShipmentOut)
def update_shipment_endpoint(
    shipment_id: UUID,
    payload: ShipmentUpdate,
    current_user: User = Depends(require_roles(UserRole.BUSINESS, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> ShipmentOut:
    return update_shipment(db, shipment_id, current_user, payload)


@router.post("/{shipment_id}/cancel", response_model=ShipmentOut)
def cancel_shipment_endpoint(
    shipment_id: UUID,
    payload: ShipmentCancelRequest | None = None,
    current_user: User = Depends(require_roles(UserRole.BUSINESS, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> ShipmentOut:
    return cancel_shipment(
        db,
        shipment_id,
        current_user,
        payload or ShipmentCancelRequest(),
    )


@router.get("/{shipment_id}/history", response_model=list[ShipmentStatusHistoryOut])
def get_shipment_history_endpoint(
    shipment_id: UUID,
    current_user: User = Depends(require_roles(UserRole.BUSINESS, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[ShipmentStatusHistoryOut]:
    return get_shipment_history(db, shipment_id, current_user)
