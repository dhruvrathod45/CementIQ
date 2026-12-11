"""Sensor telemetry ingestion, anomaly detection, and historical query service."""

from __future__ import annotations

import math
from datetime import datetime, timezone

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.ml.service import ml_service
from app.models.equipment import Equipment
from app.models.prediction import Prediction
from app.models.sensor import SensorReading
from app.schemas.sensor import SensorReadingCreate
from app.services.alert_service import evaluate_sensor_and_risk_alerts
from app.services.equipment_service import get_equipment_or_404


def ingest_sensor_reading(
    db: Session,
    payload: SensorReadingCreate,
    persist_prediction: bool = True,
) -> tuple[SensorReading, list]:
    """Ingest a sensor reading, score anomaly & failure risk, update equipment, and evaluate alerts."""
    equipment = get_equipment_or_404(db, payload.equipment_id)
    baseline_power = equipment.power_consumption or 250.0

    # Derive Celsius process temperature if caller only supplied Kelvin process_temperature
    temp_c = (
        payload.temperature_c
        if payload.temperature_c is not None
        else round(payload.process_temperature - 273.15, 2)
    )

    ml_input = {
        "equipment_id": equipment.id,
        "air_temperature": payload.air_temperature,
        "process_temperature": payload.process_temperature,
        "rotational_speed": payload.rpm,
        "torque": payload.torque,
        "tool_wear": payload.tool_wear,
        "vibration": payload.vibration,
        "operating_hours": payload.operating_hours,
        "power_consumption": payload.power_consumption,
        "equipment_type": equipment.equipment_type,
    }
    prediction = ml_service.predict_one(ml_input)
    now = datetime.now(timezone.utc)

    reading = SensorReading(
        equipment_id=equipment.id,
        recorded_at=now,
        air_temperature=payload.air_temperature,
        process_temperature=payload.process_temperature,
        temperature_c=temp_c,
        vibration=payload.vibration,
        rpm=payload.rpm,
        torque=payload.torque,
        pressure=payload.pressure,
        power_consumption=payload.power_consumption,
        operating_hours=payload.operating_hours,
        tool_wear=payload.tool_wear,
        is_anomaly=bool(prediction["is_anomaly"]),
        anomaly_score=prediction["anomaly_score"],
        is_simulated=payload.is_simulated,
    )
    db.add(reading)

    # Update equipment current snapshot (preserve Maintenance/Offline if explicitly set)
    equipment.air_temperature = payload.air_temperature
    equipment.temperature = temp_c
    equipment.vibration = payload.vibration
    equipment.rpm = payload.rpm
    equipment.torque = payload.torque
    if payload.pressure is not None:
        equipment.pressure = payload.pressure
    equipment.power_consumption = payload.power_consumption
    equipment.operating_hours = payload.operating_hours
    equipment.tool_wear = payload.tool_wear
    equipment.current_failure_risk = prediction["failure_probability"]
    equipment.health_score = round(max(5.0, min(100.0, (1.0 - prediction["failure_probability"]) * 100.0)), 1)

    if equipment.operating_status not in ("Maintenance", "Offline"):
        risk = prediction["risk_level"]
        if risk == "CRITICAL":
            equipment.operating_status = "Critical"
        elif risk in ("HIGH", "MEDIUM") or prediction["is_anomaly"]:
            equipment.operating_status = "Warning"
        else:
            equipment.operating_status = "Operational"

    db.add(equipment)

    if persist_prediction:
        pred_row = Prediction(
            equipment_id=equipment.id,
            failure_probability=prediction["failure_probability"],
            risk_level=prediction["risk_level"],
            recommended_action=prediction["recommended_action"],
            model_version=prediction["model_version"],
            is_anomaly=bool(prediction["is_anomaly"]),
            anomaly_score=prediction["anomaly_score"],
            input_features=ml_input,
            top_factors=prediction["top_factors"],
            predicted_at=now,
        )
        db.add(pred_row)

    new_alerts = evaluate_sensor_and_risk_alerts(
        db=db,
        equipment=equipment,
        temperature_c=temp_c,
        vibration=payload.vibration,
        power_consumption=payload.power_consumption,
        baseline_power=baseline_power,
        failure_probability=prediction["failure_probability"],
        is_anomaly=bool(prediction["is_anomaly"]),
    )

    db.commit()
    db.refresh(reading)
    for alert in new_alerts:
        db.refresh(alert)
    return reading, new_alerts


def get_latest_sensors(db: Session) -> list[dict]:
    equipments = db.execute(select(Equipment).order_by(Equipment.id.asc())).scalars().all()
    results = []
    for eq in equipments:
        latest = (
            db.execute(
                select(SensorReading)
                .where(SensorReading.equipment_id == eq.id)
                .order_by(desc(SensorReading.recorded_at), desc(SensorReading.id))
                .limit(1)
            )
            .scalar_one_or_none()
        )
        results.append(
            {
                "equipment_id": eq.id,
                "equipment_name": eq.name,
                "equipment_type": eq.equipment_type,
                "plant_section": eq.plant_section,
                "operating_status": eq.operating_status,
                "latest_reading": latest,
            }
        )
    return results


def get_sensor_history(
    db: Session,
    equipment_id: str,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    page: int = 1,
    page_size: int = 50,
) -> dict:
    get_equipment_or_404(db, equipment_id)
    stmt = select(SensorReading).where(SensorReading.equipment_id == equipment_id)
    count_stmt = select(func.count(SensorReading.id)).where(SensorReading.equipment_id == equipment_id)

    if start_time:
        stmt = stmt.where(SensorReading.recorded_at >= start_time)
        count_stmt = count_stmt.where(SensorReading.recorded_at >= start_time)
    if end_time:
        stmt = stmt.where(SensorReading.recorded_at <= end_time)
        count_stmt = count_stmt.where(SensorReading.recorded_at <= end_time)

    total = int(db.execute(count_stmt).scalar_one())
    items = (
        db.execute(
            stmt.order_by(desc(SensorReading.recorded_at), desc(SensorReading.id))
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

