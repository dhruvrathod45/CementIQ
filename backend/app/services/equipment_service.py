"""Equipment inventory and health management service."""

from __future__ import annotations

import math

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.equipment import Equipment
from app.schemas.equipment import EquipmentCreate, EquipmentUpdate


def list_equipment(
    db: Session,
    search: str | None = None,
    equipment_type: str | None = None,
    plant_section: str | None = None,
    operating_status: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    stmt = select(Equipment)
    count_stmt = select(func.count(Equipment.id))

    filters = []
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                Equipment.id.ilike(pattern),
                Equipment.name.ilike(pattern),
                Equipment.equipment_type.ilike(pattern),
                Equipment.plant_section.ilike(pattern),
            )
        )
    if equipment_type:
        filters.append(Equipment.equipment_type == equipment_type)
    if plant_section:
        filters.append(Equipment.plant_section == plant_section)
    if operating_status:
        filters.append(Equipment.operating_status == operating_status)

    for f in filters:
        stmt = stmt.where(f)
        count_stmt = count_stmt.where(f)

    total = int(db.execute(count_stmt).scalar_one())
    items = (
        db.execute(
            stmt.order_by(Equipment.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


def get_equipment_or_404(db: Session, equipment_id: str) -> Equipment:
    eq = db.execute(select(Equipment).where(Equipment.id == equipment_id)).scalar_one_or_none()
    if eq is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Equipment '{equipment_id}' not found.",
        )
    return eq


def create_equipment(db: Session, data: EquipmentCreate) -> Equipment:
    existing = db.execute(select(Equipment).where(Equipment.id == data.id)).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Equipment ID '{data.id}' already exists.",
        )
    eq = Equipment(**data.model_dump())
    db.add(eq)
    db.commit()
    db.refresh(eq)
    return eq


def update_equipment(db: Session, equipment_id: str, data: EquipmentUpdate) -> Equipment:
    eq = get_equipment_or_404(db, equipment_id)
    updates = data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(eq, field, value)
    db.add(eq)
    db.commit()
    db.refresh(eq)
    return eq


def delete_equipment(db: Session, equipment_id: str) -> None:
    eq = get_equipment_or_404(db, equipment_id)
    db.delete(eq)
    db.commit()

