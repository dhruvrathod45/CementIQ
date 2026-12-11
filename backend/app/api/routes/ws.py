"""Authenticated WebSocket routes for live sensors, alerts, and dashboard feeds."""

from __future__ import annotations

import asyncio
import json
import logging

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_ws_user
from app.db.session import get_db
from app.services.analytics_service import get_dashboard_overview
from app.services.sensor_service import get_latest_sensors
from app.simulator.sensor_simulator import sensor_simulator
from app.websocket.manager import ws_manager

router = APIRouter(tags=["WebSockets"])
logger = logging.getLogger("cementiq.ws")


async def _handle_ws_channel(
    channel: str,
    websocket: WebSocket,
    db: Session,
) -> None:
    await websocket.accept()
    try:
        auth_message = await asyncio.wait_for(websocket.receive_text(), timeout=5)
    except asyncio.TimeoutError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    except WebSocketDisconnect:
        return

    if len(auth_message) > 8192:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        auth_payload = json.loads(auth_message)
    except json.JSONDecodeError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    if (
        not isinstance(auth_payload, dict)
        or auth_payload.get("type") != "authenticate"
        or not isinstance(auth_payload.get("token"), str)
    ):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    user = await get_ws_user(token=auth_payload["token"], db=db)
    if user is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await ws_manager.connect(channel, websocket)
    try:
        # Send immediate initial snapshot on connect
        if channel == "sensors":
            latest = get_latest_sensors(db)
            await websocket.send_json(
                {
                    "type": "sensor_snapshot",
                    "is_simulated": True,
                    "readings": [
                        {
                            "equipment_id": item["equipment_id"],
                            "equipment_name": item["equipment_name"],
                            "equipment_type": item["equipment_type"],
                            "operating_status": item["operating_status"],
                            "temperature_c": item["latest_reading"].temperature_c
                            if item["latest_reading"]
                            else None,
                            "vibration": item["latest_reading"].vibration
                            if item["latest_reading"]
                            else None,
                            "rpm": item["latest_reading"].rpm if item["latest_reading"] else None,
                            "power_consumption": item["latest_reading"].power_consumption
                            if item["latest_reading"]
                            else None,
                            "is_anomaly": item["latest_reading"].is_anomaly
                            if item["latest_reading"]
                            else False,
                            "recorded_at": item["latest_reading"].recorded_at.isoformat()
                            if item["latest_reading"]
                            else None,
                        }
                        for item in latest
                    ],
                }
            )
        elif channel == "dashboard":
            overview = get_dashboard_overview(db, simulator_running=sensor_simulator.is_running)
            await websocket.send_json(
                {
                    "type": "dashboard_snapshot",
                    "overview": {
                        **overview,
                        "last_updated": overview["last_updated"].isoformat(),
                    },
                }
            )
        elif channel == "alerts":
            await websocket.send_json({"type": "alerts_connected", "status": "ready"})

        while True:
            # Keep socket alive and respond to client heartbeats
            message = await websocket.receive_text()
            if message == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(channel, websocket)
    except Exception:
        ws_manager.disconnect(channel, websocket)
        logger.exception("WebSocket %s channel handler failed.", channel)
        raise


@router.websocket("/ws/sensors")
async def ws_sensors(
    websocket: WebSocket,
    db: Session = Depends(get_db),
) -> None:
    await _handle_ws_channel("sensors", websocket, db)


@router.websocket("/ws/alerts")
async def ws_alerts(
    websocket: WebSocket,
    db: Session = Depends(get_db),
) -> None:
    await _handle_ws_channel("alerts", websocket, db)


@router.websocket("/ws/dashboard")
async def ws_dashboard(
    websocket: WebSocket,
    db: Session = Depends(get_db),
) -> None:
    await _handle_ws_channel("dashboard", websocket, db)

