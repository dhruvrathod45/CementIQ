"""Maintenance work order management API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.maintenance import MaintenanceCreate, MaintenanceOut, MaintenanceUpdate
from app.services.maintenance_service import (
    create_maintenance_order,
    get_equipment_maintenance_history,
    list_maintenance_orders,
    update_maintenance_order,
)

router = APIRouter(prefix="/maintenance", tags=["Maintenance"])


@router.get("", response_model=PaginatedResponse[MaintenanceOut])
def get_maintenance_orders(
    equipment_id: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict:
    """List maintenance work orders with equipment, status, and priority filters."""
    return list_maintenance_orders(
        db=db,
        equipment_id=equipment_id,
        status_filter=status_filter,
        priority=priority,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=MaintenanceOut, status_code=status.HTTP_201_CREATED)
def add_maintenance_order(
    payload: MaintenanceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("maintenance:write")),
) -> MaintenanceOut:
    """Create a new preventive or corrective maintenance work order."""
    return create_maintenance_order(db=db, data=payload, created_by_id=current_user.id)


@router.patch("/{order_id}", response_model=MaintenanceOut)
def patch_maintenance_order(
    order_id: int,
    payload: MaintenanceUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_permissions("maintenance:write")),
) -> MaintenanceOut:
    """Update work order status, assignment, schedule, or completion notes."""
    return update_maintenance_order(db=db, order_id=order_id, data=payload)


@router.get("/history/{equipment_id}", response_model=PaginatedResponse[MaintenanceOut])
def equipment_maintenance_history(
    equipment_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict:
    """Return maintenance history for a specific equipment asset."""
    return get_equipment_maintenance_history(
        db=db, equipment_id=equipment_id, page=page, page_size=page_size
    )

