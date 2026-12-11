"""Industrial equipment CRUD API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.equipment import EquipmentCreate, EquipmentOut, EquipmentUpdate
from app.services.equipment_service import (
    create_equipment,
    delete_equipment,
    get_equipment_or_404,
    list_equipment,
    update_equipment,
)

router = APIRouter(prefix="/equipment", tags=["Equipment"])


@router.get("", response_model=PaginatedResponse[EquipmentOut])
def get_equipment_list(
    search: str | None = Query(default=None),
    equipment_type: str | None = Query(default=None),
    plant_section: str | None = Query(default=None),
    operating_status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict:
    """List and filter industrial equipment with pagination."""
    return list_equipment(
        db=db,
        search=search,
        equipment_type=equipment_type,
        plant_section=plant_section,
        operating_status=operating_status,
        page=page,
        page_size=page_size,
    )


@router.get("/{equipment_id}", response_model=EquipmentOut)
def get_equipment_detail(
    equipment_id: str,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> EquipmentOut:
    """Retrieve a single equipment asset by ID."""
    return get_equipment_or_404(db=db, equipment_id=equipment_id)


@router.post("", response_model=EquipmentOut, status_code=status.HTTP_201_CREATED)
def add_equipment(
    payload: EquipmentCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_permissions("equipment:write")),
) -> EquipmentOut:
    """Create a new industrial equipment record."""
    return create_equipment(db=db, data=payload)


@router.patch("/{equipment_id}", response_model=EquipmentOut)
def patch_equipment(
    equipment_id: str,
    payload: EquipmentUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_permissions("equipment:write")),
) -> EquipmentOut:
    """Update equipment status, maintenance dates, or operational attributes."""
    return update_equipment(db=db, equipment_id=equipment_id, data=payload)


@router.delete("/{equipment_id}", response_model=MessageResponse)
def remove_equipment(
    equipment_id: str,
    db: Session = Depends(get_db),
    _user: User = Depends(require_permissions("equipment:delete")),
) -> MessageResponse:
    """Delete an equipment record (Administrator / Plant Manager only)."""
    delete_equipment(db=db, equipment_id=equipment_id)
    return MessageResponse(message=f"Equipment '{equipment_id}' deleted.")

