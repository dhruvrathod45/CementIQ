"""Sensor simulator control API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.dependencies import get_current_user, require_permissions
from app.models.user import User
from app.simulator.sensor_simulator import sensor_simulator

router = APIRouter(prefix="/simulator", tags=["Simulator"])


class SimulatorStartRequest(BaseModel):
    interval_seconds: int | None = Field(default=None, ge=1, le=300)


@router.post("/start")
async def start_simulator(
    payload: SimulatorStartRequest | None = None,
    _user: User = Depends(require_permissions("simulator:control")),
) -> dict:
    """Start the background simulated telemetry stream."""
    interval = payload.interval_seconds if payload else None
    return await sensor_simulator.start(interval_seconds=interval)


@router.post("/stop")
async def stop_simulator(
    _user: User = Depends(require_permissions("simulator:control")),
) -> dict:
    """Stop the background simulated telemetry stream."""
    return await sensor_simulator.stop()


@router.get("/status")
def simulator_status(_user: User = Depends(get_current_user)) -> dict:
    """Return current sensor simulator state and statistics."""
    return sensor_simulator.status()

