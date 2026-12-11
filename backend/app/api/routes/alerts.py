"""Alert management and notification API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.alert import AlertOut, AlertResolveRequest
from app.schemas.common import PaginatedResponse
from app.services.alert_service import acknowledge_alert, list_alerts, resolve_alert
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=PaginatedResponse[AlertOut])
def get_alerts(
    severity: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    equipment_id: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict:
    """List persisted operational alerts with severity, status, and equipment filters."""
    return list_alerts(
        db=db,
        severity=severity,
        status_filter=status_filter,
        equipment_id=equipment_id,
        page=page,
        page_size=page_size,
    )


@router.patch("/{alert_id}/acknowledge", response_model=AlertOut)
async def ack_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("alerts:manage")),
) -> AlertOut:
    """Acknowledge an open alert and notify connected dashboard clients."""
    alert = acknowledge_alert(db=db, alert_id=alert_id, actor_name=current_user.full_name)
    await ws_manager.broadcast(
        "alerts",
        {
            "type": "alert_updated",
            "alert": {
                "id": alert.id,
                "equipment_id": alert.equipment_id,
                "status": alert.status,
                "severity": alert.severity,
                "acknowledged_by": alert.acknowledged_by,
            },
        },
    )
    return alert


@router.patch("/{alert_id}/resolve", response_model=AlertOut)
async def close_alert(
    alert_id: int,
    payload: AlertResolveRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("alerts:manage")),
) -> AlertOut:
    """Resolve an alert with optional resolution notes."""
    alert = resolve_alert(
        db=db,
        alert_id=alert_id,
        actor_name=current_user.full_name,
        notes=payload.resolution_notes if payload else None,
    )
    await ws_manager.broadcast(
        "alerts",
        {
            "type": "alert_updated",
            "alert": {
                "id": alert.id,
                "equipment_id": alert.equipment_id,
                "status": alert.status,
                "severity": alert.severity,
                "resolved_by": alert.resolved_by,
            },
        },
    )
    return alert

