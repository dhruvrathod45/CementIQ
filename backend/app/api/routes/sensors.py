"""Sensor monitoring and telemetry ingestion API routes."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.sensor import SensorLatestOut, SensorReadingCreate, SensorReadingOut
from app.services.sensor_service import get_latest_sensors, get_sensor_history, ingest_sensor_reading
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/sensors", tags=["Sensors"])


@router.get("/latest", response_model=list[SensorLatestOut])
def latest_sensors(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> list[dict]:
    """Return the latest sensor reading for each equipment asset."""
    return get_latest_sensors(db=db)


@router.get("/history/{equipment_id}", response_model=PaginatedResponse[SensorReadingOut])
def sensor_history(
    equipment_id: str,
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict:
    """Return paginated historical sensor readings for an equipment asset."""
    return get_sensor_history(
        db=db,
        equipment_id=equipment_id,
        start_time=start_time,
        end_time=end_time,
        page=page,
        page_size=page_size,
    )


@router.post("/readings", response_model=SensorReadingOut, status_code=status.HTTP_201_CREATED)
async def create_sensor_reading(
    payload: SensorReadingCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_permissions("sensors:write")),
) -> SensorReadingOut:
    """Ingest a sensor reading, run anomaly & failure prediction, and evaluate alert rules."""
    reading, new_alerts = ingest_sensor_reading(db=db, payload=payload, persist_prediction=True)
    await ws_manager.broadcast(
        "sensors",
        {
            "type": "sensor_reading",
            "is_simulated": reading.is_simulated,
            "reading": {
                "equipment_id": reading.equipment_id,
                "temperature_c": reading.temperature_c,
                "vibration": reading.vibration,
                "rpm": reading.rpm,
                "torque": reading.torque,
                "power_consumption": reading.power_consumption,
                "pressure": reading.pressure,
                "is_anomaly": reading.is_anomaly,
                "recorded_at": reading.recorded_at.isoformat(),
            },
        },
    )
    for alert in new_alerts:
        await ws_manager.broadcast(
            "alerts",
            {
                "type": "alert_created",
                "alert": {
                    "id": alert.id,
                    "equipment_id": alert.equipment_id,
                    "alert_type": alert.alert_type,
                    "severity": alert.severity,
                    "status": alert.status,
                    "title": alert.title,
                    "triggered_at": alert.triggered_at.isoformat(),
                },
            },
        )
    return reading

