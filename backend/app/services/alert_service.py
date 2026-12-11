"""Centralized alert evaluation, persistence, and lifecycle management service."""

from __future__ import annotations

import math
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.alert import Alert
from app.models.equipment import Equipment


def _create_alert_if_not_open(
    db: Session,
    equipment_id: str,
    alert_type: str,
    severity: str,
    title: str,
    description: str,
    metric_value: float | None = None,
    threshold_value: float | None = None,
) -> Alert | None:
    """Create a new persistent alert unless an identical OPEN alert already exists."""
    existing = db.execute(
        select(Alert).where(
            Alert.equipment_id == equipment_id,
            Alert.alert_type == alert_type,
            Alert.status == "OPEN",
        )
    ).scalar_one_or_none()

    if existing is not None:
        # Escalate severity/metric if condition worsened, without spamming duplicate rows
        existing.severity = severity
        existing.metric_value = metric_value
        existing.description = description
        existing.triggered_at = datetime.now(timezone.utc)
        db.add(existing)
        return None

    alert = Alert(
        equipment_id=equipment_id,
        alert_type=alert_type,
        severity=severity,
        status="OPEN",
        title=title,
        description=description,
        metric_value=metric_value,
        threshold_value=threshold_value,
        triggered_at=datetime.now(timezone.utc),
    )
    db.add(alert)
    return alert


def evaluate_sensor_and_risk_alerts(
    db: Session,
    equipment: Equipment,
    temperature_c: float,
    vibration: float,
    power_consumption: float,
    baseline_power: float,
    failure_probability: float,
    is_anomaly: bool,
) -> list[Alert]:
    """Evaluate configured thresholds & ML risk to generate persistent alerts."""
    settings = get_settings()
    created: list[Alert] = []

    if temperature_c >= settings.temp_critical_threshold_c:
        a = _create_alert_if_not_open(
            db,
            equipment.id,
            "Temperature Warning",
            "CRITICAL",
            f"Critical Over-Temperature on {equipment.name}",
            f"Simulated process temperature reached {temperature_c:.1f} °C (threshold {settings.temp_critical_threshold_c:.1f} °C).",
            metric_value=round(temperature_c, 2),
            threshold_value=settings.temp_critical_threshold_c,
        )
        if a:
            created.append(a)
    elif temperature_c >= settings.temp_warning_threshold_c:
        a = _create_alert_if_not_open(
            db,
            equipment.id,
            "Temperature Warning",
            "WARNING",
            f"Elevated Temperature on {equipment.name}",
            f"Simulated process temperature reached {temperature_c:.1f} °C (threshold {settings.temp_warning_threshold_c:.1f} °C).",
            metric_value=round(temperature_c, 2),
            threshold_value=settings.temp_warning_threshold_c,
        )
        if a:
            created.append(a)

    if vibration >= settings.vibration_critical_threshold_mms:
        a = _create_alert_if_not_open(
            db,
            equipment.id,
            "Vibration Warning",
            "CRITICAL",
            f"Critical Vibration Spike on {equipment.name}",
            f"Vibration amplitude measured at {vibration:.2f} mm/s (critical threshold {settings.vibration_critical_threshold_mms:.2f} mm/s).",
            metric_value=round(vibration, 3),
            threshold_value=settings.vibration_critical_threshold_mms,
        )
        if a:
            created.append(a)
    elif vibration >= settings.vibration_warning_threshold_mms:
        a = _create_alert_if_not_open(
            db,
            equipment.id,
            "Vibration Warning",
            "WARNING",
            f"Abnormal Vibration on {equipment.name}",
            f"Vibration amplitude measured at {vibration:.2f} mm/s (warning threshold {settings.vibration_warning_threshold_mms:.2f} mm/s).",
            metric_value=round(vibration, 3),
            threshold_value=settings.vibration_warning_threshold_mms,
        )
        if a:
            created.append(a)

    if baseline_power > 0 and power_consumption >= baseline_power * settings.energy_anomaly_multiplier:
        a = _create_alert_if_not_open(
            db,
            equipment.id,
            "Energy Anomaly",
            "HIGH" if is_anomaly else "WARNING",
            f"Energy Draw Anomaly on {equipment.name}",
            f"Power draw {power_consumption:.1f} kW exceeded {settings.energy_anomaly_multiplier:.2f}x nominal baseline ({baseline_power:.1f} kW).",
            metric_value=round(power_consumption, 2),
            threshold_value=round(baseline_power * settings.energy_anomaly_multiplier, 2),
        )
        if a:
            created.append(a)

    if failure_probability >= settings.risk_threshold_critical:
        a = _create_alert_if_not_open(
            db,
            equipment.id,
            "Equipment Failure Risk",
            "CRITICAL",
            f"Critical ML Failure Risk on {equipment.name}",
            f"Prototype ML risk score reached {failure_probability * 100:.1f}%. Immediate maintenance inspection advised.",
            metric_value=round(failure_probability, 4),
            threshold_value=settings.risk_threshold_critical,
        )
        if a:
            created.append(a)
    elif failure_probability >= settings.risk_threshold_high:
        a = _create_alert_if_not_open(
            db,
            equipment.id,
            "Equipment Failure Risk",
            "HIGH",
            f"High ML Failure Risk on {equipment.name}",
            f"Prototype ML risk score reached {failure_probability * 100:.1f}%. Schedule preventive maintenance inspection.",
            metric_value=round(failure_probability, 4),
            threshold_value=settings.risk_threshold_high,
        )
        if a:
            created.append(a)

    if created:
        db.flush()
    return created


def list_alerts(
    db: Session,
    severity: str | None = None,
    status_filter: str | None = None,
    equipment_id: str | None = None,
    page: int = 1,
    page_size: int = 25,
) -> dict:
    stmt = select(Alert)
    count_stmt = select(func.count(Alert.id))

    if severity:
        stmt = stmt.where(Alert.severity == severity)
        count_stmt = count_stmt.where(Alert.severity == severity)
    if status_filter:
        stmt = stmt.where(Alert.status == status_filter)
        count_stmt = count_stmt.where(Alert.status == status_filter)
    if equipment_id:
        stmt = stmt.where(Alert.equipment_id == equipment_id)
        count_stmt = count_stmt.where(Alert.equipment_id == equipment_id)

    total = int(db.execute(count_stmt).scalar_one())
    items = (
        db.execute(
            stmt.order_by(Alert.triggered_at.desc())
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


def acknowledge_alert(db: Session, alert_id: int, actor_name: str) -> Alert:
    alert = db.execute(select(Alert).where(Alert.id == alert_id)).scalar_one_or_none()
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")
    if alert.status == "RESOLVED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot acknowledge an already resolved alert.",
        )
    alert.status = "ACKNOWLEDGED"
    alert.acknowledged_at = datetime.now(timezone.utc)
    alert.acknowledged_by = actor_name
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


def resolve_alert(db: Session, alert_id: int, actor_name: str, notes: str | None = None) -> Alert:
    alert = db.execute(select(Alert).where(Alert.id == alert_id)).scalar_one_or_none()
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")
    alert.status = "RESOLVED"
    alert.resolved_at = datetime.now(timezone.utc)
    alert.resolved_by = actor_name
    if notes:
        alert.resolution_notes = notes
    if alert.acknowledged_at is None:
        alert.acknowledged_at = alert.resolved_at
        alert.acknowledged_by = actor_name
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert

