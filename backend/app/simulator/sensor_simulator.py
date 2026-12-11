"""Configurable asynchronous industrial sensor telemetry simulator."""

from __future__ import annotations

import asyncio
import logging
import random
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select

from app.core.config import get_settings
from app.core.redis_client import redis_manager
from app.db.session import SessionLocal
from app.models.equipment import Equipment
from app.schemas.sensor import SensorReadingCreate
from app.services.analytics_service import get_dashboard_overview
from app.services.sensor_service import ingest_sensor_reading
from app.websocket.manager import ws_manager

logger = logging.getLogger("cementiq.simulator")

EQUIPMENT_SIM_BASELINES: dict[str, dict[str, float]] = {
    "Rotary Kiln": {
        "air_temp": 305.0,
        "proc_temp": 327.0,
        "temp_c": 96.0,
        "rpm": 1380.0,
        "torque": 53.0,
        "vibration": 2.9,
        "power": 615.0,
        "pressure": 1.85,
    },
    "Cement Ball Mill": {
        "air_temp": 301.0,
        "proc_temp": 316.0,
        "temp_c": 82.0,
        "rpm": 1480.0,
        "torque": 48.0,
        "vibration": 2.8,
        "power": 535.0,
        "pressure": 1.25,
    },
    "Raw Mill": {
        "air_temp": 300.0,
        "proc_temp": 313.0,
        "temp_c": 78.0,
        "rpm": 1510.0,
        "torque": 44.0,
        "vibration": 2.5,
        "power": 455.0,
        "pressure": 1.15,
    },
    "Clinker Cooler": {
        "air_temp": 304.0,
        "proc_temp": 322.0,
        "temp_c": 91.0,
        "rpm": 1420.0,
        "torque": 39.0,
        "vibration": 2.4,
        "power": 305.0,
        "pressure": 2.40,
    },
    "Conveyor Belt": {
        "air_temp": 298.0,
        "proc_temp": 308.0,
        "temp_c": 58.0,
        "rpm": 1620.0,
        "torque": 31.0,
        "vibration": 2.0,
        "power": 145.0,
        "pressure": 0.0,
    },
    "Industrial Motors": {
        "air_temp": 299.5,
        "proc_temp": 311.5,
        "temp_c": 68.0,
        "rpm": 1560.0,
        "torque": 41.0,
        "vibration": 2.2,
        "power": 275.0,
        "pressure": 0.0,
    },
    "Separator": {
        "air_temp": 299.0,
        "proc_temp": 310.0,
        "temp_c": 64.0,
        "rpm": 1650.0,
        "torque": 35.0,
        "vibration": 2.1,
        "power": 208.0,
        "pressure": 1.05,
    },
    "Grinding System": {
        "air_temp": 302.0,
        "proc_temp": 317.0,
        "temp_c": 85.0,
        "rpm": 1460.0,
        "torque": 50.0,
        "vibration": 2.9,
        "power": 505.0,
        "pressure": 1.45,
    },
}


class SensorSimulator:
    """Singleton background simulator with safe start/stop lifecycle and WebSocket broadcast."""

    def __init__(self) -> None:
        self._task: asyncio.Task[None] | None = None
        self._lock = asyncio.Lock()
        self._running = False
        self._interval_seconds = get_settings().simulator_interval_seconds
        self._ticks_completed = 0
        self._started_at: datetime | None = None
        self._last_tick_at: datetime | None = None
        self._rng = random.Random(42)

    @property
    def is_running(self) -> bool:
        return self._running and self._task is not None and not self._task.done()

    def status(self) -> dict[str, Any]:
        return {
            "running": self.is_running,
            "interval_seconds": self._interval_seconds,
            "ticks_completed": self._ticks_completed,
            "started_at": self._started_at.isoformat() if self._started_at else None,
            "last_tick_at": self._last_tick_at.isoformat() if self._last_tick_at else None,
            "is_simulated": True,
        }

    async def start(self, interval_seconds: int | None = None) -> dict[str, Any]:
        async with self._lock:
            if interval_seconds is not None:
                self._interval_seconds = max(1, min(300, int(interval_seconds)))
            if self.is_running:
                return self.status()

            self._running = True
            self._started_at = datetime.now(timezone.utc)
            self._task = asyncio.create_task(self._run_loop(), name="cementiq-sensor-simulator")
            logger.info("Sensor simulator started (interval=%ds)", self._interval_seconds)
            return self.status()

    async def stop(self) -> dict[str, Any]:
        async with self._lock:
            self._running = False
            if self._task is not None and not self._task.done():
                self._task.cancel()
                try:
                    await self._task
                except asyncio.CancelledError:
                    pass
            self._task = None
            logger.info("Sensor simulator stopped.")
            return self.status()

    async def _run_loop(self) -> None:
        while self._running:
            try:
                await self.run_single_tick()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.exception("Simulator tick error: %s", exc)
            await asyncio.sleep(self._interval_seconds)

    def _generate_reading_for_equipment(self, eq: Equipment) -> SensorReadingCreate:
        base = EQUIPMENT_SIM_BASELINES.get(eq.equipment_type, EQUIPMENT_SIM_BASELINES["Industrial Motors"])
        # Inject occasional abnormal operating spike (~8% chance) for realistic warning/anomaly demos
        inject_fault = self._rng.random() < 0.08

        air_temp = base["air_temp"] + self._rng.gauss(0.0, 1.4)
        proc_temp = base["proc_temp"] + self._rng.gauss(0.0, 1.8) + (6.5 if inject_fault else 0.0)
        temp_c = base["temp_c"] + self._rng.gauss(0.0, 3.5) + (28.0 if inject_fault else 0.0)
        vibration = max(0.4, base["vibration"] + self._rng.gauss(0.0, 0.35) + (2.3 if inject_fault else 0.0))
        rpm = max(500.0, base["rpm"] + self._rng.gauss(0.0, 35.0) - (120.0 if inject_fault else 0.0))
        torque = max(12.0, base["torque"] + self._rng.gauss(0.0, 3.0) + (18.0 if inject_fault else 0.0))
        power = max(40.0, base["power"] + self._rng.gauss(0.0, 16.0) + (180.0 if inject_fault else 0.0))
        pressure = (
            max(0.2, base["pressure"] + self._rng.gauss(0.0, 0.08))
            if base["pressure"] > 0
            else None
        )
        new_hours = round(eq.operating_hours + (self._interval_seconds / 3600.0), 2)
        new_wear = round(min(250.0, eq.tool_wear + 0.05), 1)

        return SensorReadingCreate(
            equipment_id=eq.id,
            air_temperature=round(air_temp, 2),
            process_temperature=round(proc_temp, 2),
            temperature_c=round(temp_c, 2),
            vibration=round(vibration, 3),
            rpm=round(rpm, 1),
            torque=round(torque, 2),
            pressure=round(pressure, 2) if pressure is not None else None,
            power_consumption=round(power, 2),
            operating_hours=new_hours,
            tool_wear=new_wear,
            is_simulated=True,
        )

    async def run_single_tick(self) -> dict[str, Any]:
        """Generate one simulated telemetry cycle across active equipment and broadcast via WS."""
        sensor_events: list[dict[str, Any]] = []
        alert_events: list[dict[str, Any]] = []

        with SessionLocal() as db:
            equipments = (
                db.execute(
                    select(Equipment)
                    .where(Equipment.operating_status.notin_(["Maintenance", "Offline"]))
                    .order_by(Equipment.id.asc())
                )
                .scalars()
                .all()
            )
            for eq in equipments:
                payload = self._generate_reading_for_equipment(eq)
                reading, new_alerts = ingest_sensor_reading(db, payload, persist_prediction=True)
                sensor_events.append(
                    {
                        "equipment_id": eq.id,
                        "equipment_name": eq.name,
                        "equipment_type": eq.equipment_type,
                        "operating_status": eq.operating_status,
                        "health_score": eq.health_score,
                        "current_failure_risk": eq.current_failure_risk,
                        "temperature_c": reading.temperature_c,
                        "vibration": reading.vibration,
                        "rpm": reading.rpm,
                        "torque": reading.torque,
                        "power_consumption": reading.power_consumption,
                        "pressure": reading.pressure,
                        "is_anomaly": reading.is_anomaly,
                        "is_simulated": True,
                        "recorded_at": reading.recorded_at.isoformat(),
                    }
                )
                for alert in new_alerts:
                    alert_events.append(
                        {
                            "id": alert.id,
                            "equipment_id": alert.equipment_id,
                            "alert_type": alert.alert_type,
                            "severity": alert.severity,
                            "status": alert.status,
                            "title": alert.title,
                            "description": alert.description,
                            "triggered_at": alert.triggered_at.isoformat(),
                        }
                    )

            overview = get_dashboard_overview(db, simulator_running=self.is_running)

        self._ticks_completed += 1
        self._last_tick_at = datetime.now(timezone.utc)

        sensor_msg = {
            "type": "sensor_batch",
            "is_simulated": True,
            "timestamp": self._last_tick_at.isoformat(),
            "readings": sensor_events,
        }
        await ws_manager.broadcast("sensors", sensor_msg)
        await redis_manager.publish_event("cementiq:sensors", sensor_msg)

        for alert_payload in alert_events:
            alert_msg = {"type": "alert_created", "alert": alert_payload}
            await ws_manager.broadcast("alerts", alert_msg)
            await redis_manager.publish_event("cementiq:alerts", alert_msg)

        dash_msg = {
            "type": "dashboard_update",
            "overview": {
                **overview,
                "last_updated": overview["last_updated"].isoformat(),
            },
        }
        await ws_manager.broadcast("dashboard", dash_msg)
        await redis_manager.publish_event("cementiq:dashboard", dash_msg)

        return {"readings_count": len(sensor_events), "alerts_created": len(alert_events)}


sensor_simulator = SensorSimulator()

