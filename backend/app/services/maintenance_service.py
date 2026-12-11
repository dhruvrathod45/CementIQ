"""Maintenance work order lifecycle and equipment history service."""

from __future__ import annotations

import math
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.models.maintenance import MaintenanceOrder
from app.schemas.maintenance import MaintenanceCreate, MaintenanceUpdate
from app.services.equipment_service import get_equipment_or_404


def list_maintenance_orders(
    db: Session,
    equipment_id: str | None = None,
    status_filter: str | None = None,
    priority: str | None = None,
    page: int = 1,
    page_size: int = 25,
) -> dict:
    stmt = select(MaintenanceOrder)
    count_stmt = select(func.count(MaintenanceOrder.id))

    if equipment_id:
        stmt = stmt.where(MaintenanceOrder.equipment_id == equipment_id)
        count_stmt = count_stmt.where(MaintenanceOrder.equipment_id == equipment_id)
    if status_filter:
        stmt = stmt.where(MaintenanceOrder.status == status_filter)
        count_stmt = count_stmt.where(MaintenanceOrder.status == status_filter)
    if priority:
        stmt = stmt.where(MaintenanceOrder.priority == priority)
        count_stmt = count_stmt.where(MaintenanceOrder.priority == priority)

    total = int(db.execute(count_stmt).scalar_one())
    items = (
        db.execute(
            stmt.order_by(desc(MaintenanceOrder.created_at))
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


def create_maintenance_order(
    db: Session,
    data: MaintenanceCreate,
    created_by_id: int | None = None,
) -> MaintenanceOrder:
    equipment = get_equipment_or_404(db, data.equipment_id)
    order_code = f"WO-{uuid.uuid4().hex[:6].upper()}"
    order = MaintenanceOrder(
        order_code=order_code,
        created_by_id=created_by_id,
        **data.model_dump(),
    )
    if data.status == "In Progress":
        equipment.operating_status = "Maintenance"
        db.add(equipment)

    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def update_maintenance_order(
    db: Session,
    order_id: int,
    data: MaintenanceUpdate,
) -> MaintenanceOrder:
    order = db.execute(
        select(MaintenanceOrder).where(MaintenanceOrder.id == order_id)
    ).scalar_one_or_none()
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Maintenance work order not found.",
        )

    updates = data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(order, field, value)

    equipment = get_equipment_or_404(db, order.equipment_id)
    if order.status == "In Progress":
        equipment.operating_status = "Maintenance"
        db.add(equipment)
    elif order.status == "Completed":
        completed_dt = order.completed_date or datetime.now(timezone.utc)
        order.completed_date = completed_dt
        equipment.last_maintenance_date = completed_dt.date()
        equipment.next_maintenance_date = (completed_dt + timedelta(days=90)).date()
        equipment.operating_status = "Operational"
        equipment.tool_wear = max(10.0, equipment.tool_wear * 0.25)
        equipment.health_score = min(98.0, max(equipment.health_score, 88.0))
        equipment.current_failure_risk = min(equipment.current_failure_risk, 0.12)
        db.add(equipment)

    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def get_equipment_maintenance_history(
    db: Session,
    equipment_id: str,
    page: int = 1,
    page_size: int = 25,
) -> dict:
    get_equipment_or_404(db, equipment_id)
    return list_maintenance_orders(
        db=db,
        equipment_id=equipment_id,
        page=page,
        page_size=page_size,
    )

