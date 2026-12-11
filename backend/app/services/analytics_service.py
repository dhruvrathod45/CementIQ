"""Dashboard, energy, production, efficiency analytics, and CSV reporting service."""

from __future__ import annotations

import csv
import io
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any, Iterable, Protocol

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.alert import Alert
from app.models.analytics import EnergyRecord, ProductionRecord
from app.models.equipment import Equipment
from app.models.maintenance import MaintenanceOrder
from app.models.prediction import Prediction
from app.models.sensor import SensorReading


class _CSVRowWriter(Protocol):
    def writerow(self, row: Iterable[Any]) -> Any: ...


def _spreadsheet_safe(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    formula_candidate = value.lstrip(" \t\r\n")
    if value.startswith(("\t", "\r", "\n")) or formula_candidate.startswith(("=", "+", "-", "@")):
        return f"'{value}"
    return value


class _SafeCSVWriter:
    def __init__(self, writer: _CSVRowWriter) -> None:
        self._writer = writer

    def writerow(self, row: Iterable[Any]) -> Any:
        return self._writer.writerow([_spreadsheet_safe(value) for value in row])


def _filter_equipment(
    db: Session,
    equipment_id: str | None = None,
    plant_section: str | None = None,
) -> list[Equipment]:
    stmt = select(Equipment)
    if equipment_id:
        stmt = stmt.where(Equipment.id == equipment_id)
    if plant_section:
        stmt = stmt.where(Equipment.plant_section == plant_section)
    return list(db.execute(stmt.order_by(Equipment.id.asc())).scalars().all())


def get_dashboard_overview(
    db: Session,
    simulator_running: bool,
    plant_section: str | None = None,
    equipment_id: str | None = None,
) -> dict:
    settings = get_settings()
    equipments = _filter_equipment(db, equipment_id=equipment_id, plant_section=plant_section)
    eq_ids = [eq.id for eq in equipments]

    total_eq = len(equipments)
    operational_eq = sum(1 for eq in equipments if eq.operating_status == "Operational")
    at_risk_eq = sum(
        1
        for eq in equipments
        if eq.current_failure_risk >= settings.risk_threshold_medium
        or eq.operating_status in ("Warning", "Critical")
    )
    avg_health = round(sum(eq.health_score for eq in equipments) / total_eq, 1) if total_eq else 0.0

    alert_stmt = select(Alert).where(Alert.status != "RESOLVED")
    if eq_ids:
        alert_stmt = alert_stmt.where(Alert.equipment_id.in_(eq_ids))
    open_alerts = list(db.execute(alert_stmt.order_by(desc(Alert.triggered_at))).scalars().all())
    critical_alerts = sum(1 for a in open_alerts if a.severity == "CRITICAL")

    energy_stmt = select(EnergyRecord)
    if eq_ids:
        energy_stmt = energy_stmt.where(EnergyRecord.equipment_id.in_(eq_ids))
    energy_rows = list(db.execute(energy_stmt).scalars().all())
    total_energy_kwh = round(sum(r.energy_kwh for r in energy_rows), 2)

    prod_stmt = select(ProductionRecord)
    if plant_section:
        prod_stmt = prod_stmt.where(ProductionRecord.plant_section == plant_section)
    prod_rows = list(db.execute(prod_stmt).scalars().all())
    total_prod_tonnes = round(sum(r.cement_tonnes for r in prod_rows), 2)

    intensity = round(total_energy_kwh / total_prod_tonnes, 2) if total_prod_tonnes > 0 else 0.0

    high_risk = sorted(equipments, key=lambda e: e.current_failure_risk, reverse=True)[:5]

    return {
        "plant_name": settings.demo_plant_name,
        "is_simulated_data": True,
        "last_updated": datetime.now(timezone.utc),
        "simulator_running": simulator_running,
        "kpis": {
            "total_equipment": total_eq,
            "operational_equipment": operational_eq,
            "equipment_at_risk": at_risk_eq,
            "critical_alerts": critical_alerts,
            "average_health_score": avg_health,
            "total_energy_kwh": total_energy_kwh,
            "total_production_tonnes": total_prod_tonnes,
            "energy_intensity_kwh_per_tonne": intensity,
        },
        "recent_alerts": [
            {
                "id": a.id,
                "equipment_id": a.equipment_id,
                "alert_type": a.alert_type,
                "severity": a.severity,
                "status": a.status,
                "title": a.title,
                "triggered_at": a.triggered_at.isoformat(),
            }
            for a in open_alerts[:6]
        ],
        "high_risk_equipment": [
            {
                "id": eq.id,
                "name": eq.name,
                "equipment_type": eq.equipment_type,
                "plant_section": eq.plant_section,
                "operating_status": eq.operating_status,
                "health_score": eq.health_score,
                "current_failure_risk": eq.current_failure_risk,
            }
            for eq in high_risk
        ],
    }


def get_dashboard_analytics(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    equipment_id: str | None = None,
    plant_section: str | None = None,
) -> dict:
    settings = get_settings()
    equipments = _filter_equipment(db, equipment_id=equipment_id, plant_section=plant_section)
    eq_ids = [eq.id for eq in equipments]

    # 1. Health distribution
    health_buckets = {"90-100 (Excellent)": 0, "75-89 (Good)": 0, "50-74 (Fair)": 0, "<50 (Poor)": 0}
    for eq in equipments:
        if eq.health_score >= 90:
            health_buckets["90-100 (Excellent)"] += 1
        elif eq.health_score >= 75:
            health_buckets["75-89 (Good)"] += 1
        elif eq.health_score >= 50:
            health_buckets["50-74 (Fair)"] += 1
        else:
            health_buckets["<50 (Poor)"] += 1
    health_distribution = [{"bucket": k, "count": v} for k, v in health_buckets.items()]

    # 2. Failure risk distribution
    risk_buckets = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    for eq in equipments:
        p = eq.current_failure_risk
        if p >= settings.risk_threshold_critical:
            risk_buckets["CRITICAL"] += 1
        elif p >= settings.risk_threshold_high:
            risk_buckets["HIGH"] += 1
        elif p >= settings.risk_threshold_medium:
            risk_buckets["MEDIUM"] += 1
        else:
            risk_buckets["LOW"] += 1
    risk_distribution = [{"risk_level": k, "count": v} for k, v in risk_buckets.items()]

    # 3. Energy over time
    e_stmt = select(EnergyRecord)
    if start_date:
        e_stmt = e_stmt.where(EnergyRecord.recorded_date >= start_date)
    if end_date:
        e_stmt = e_stmt.where(EnergyRecord.recorded_date <= end_date)
    if eq_ids:
        e_stmt = e_stmt.where(EnergyRecord.equipment_id.in_(eq_ids))
    e_rows = list(db.execute(e_stmt.order_by(EnergyRecord.recorded_date.asc())).scalars().all())
    energy_by_day: dict[str, float] = defaultdict(float)
    for r in e_rows:
        energy_by_day[r.recorded_date.isoformat()] += r.energy_kwh
    energy_over_time = [{"date": d, "energy_kwh": round(v, 2)} for d, v in sorted(energy_by_day.items())]

    # 4. Production over time
    p_stmt = select(ProductionRecord)
    if start_date:
        p_stmt = p_stmt.where(ProductionRecord.recorded_date >= start_date)
    if end_date:
        p_stmt = p_stmt.where(ProductionRecord.recorded_date <= end_date)
    if plant_section:
        p_stmt = p_stmt.where(ProductionRecord.plant_section == plant_section)
    p_rows = list(db.execute(p_stmt.order_by(ProductionRecord.recorded_date.asc())).scalars().all())
    prod_by_day: dict[str, dict[str, float]] = defaultdict(lambda: {"cement_tonnes": 0.0, "target_tonnes": 0.0})
    for r in p_rows:
        key = r.recorded_date.isoformat()
        prod_by_day[key]["cement_tonnes"] += r.cement_tonnes
        prod_by_day[key]["target_tonnes"] += r.target_tonnes
    production_over_time = [
        {
            "date": d,
            "cement_tonnes": round(vals["cement_tonnes"], 2),
            "target_tonnes": round(vals["target_tonnes"], 2),
        }
        for d, vals in sorted(prod_by_day.items())
    ]

    # 5 & 6. Temperature & Vibration trends from recent sensor readings (bounded limit)
    s_stmt = select(SensorReading)
    if eq_ids:
        s_stmt = s_stmt.where(SensorReading.equipment_id.in_(eq_ids))
    if start_date:
        s_stmt = s_stmt.where(SensorReading.recorded_at >= datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc))
    if end_date:
        s_stmt = s_stmt.where(SensorReading.recorded_at <= datetime.combine(end_date, datetime.max.time(), tzinfo=timezone.utc))

    readings = list(
        db.execute(s_stmt.order_by(desc(SensorReading.recorded_at)).limit(160)).scalars().all()
    )
    readings.reverse()

    temp_by_bucket: dict[str, list[float]] = defaultdict(list)
    vib_by_bucket: dict[str, list[float]] = defaultdict(list)
    for sr in readings:
        label = sr.recorded_at.strftime("%m-%d %H:%M")
        temp_by_bucket[label].append(sr.temperature_c)
        vib_by_bucket[label].append(sr.vibration)

    temperature_trends = [
        {
            "timestamp": k,
            "avg_temperature_c": round(sum(vals) / len(vals), 2),
            "max_temperature_c": round(max(vals), 2),
        }
        for k, vals in temp_by_bucket.items()
    ]
    vibration_trends = [
        {
            "timestamp": k,
            "avg_vibration_mms": round(sum(vals) / len(vals), 3),
            "max_vibration_mms": round(max(vals), 3),
        }
        for k, vals in vib_by_bucket.items()
    ]

    # 7. Maintenance history by status
    m_stmt = select(MaintenanceOrder)
    if eq_ids:
        m_stmt = m_stmt.where(MaintenanceOrder.equipment_id.in_(eq_ids))
    m_rows = list(db.execute(m_stmt).scalars().all())
    status_counts: dict[str, int] = defaultdict(int)
    for m in m_rows:
        status_counts[m.status] += 1
    maintenance_history = [{"status": k, "count": v} for k, v in status_counts.items()]

    return {
        "health_distribution": health_distribution,
        "risk_distribution": risk_distribution,
        "energy_over_time": energy_over_time,
        "production_over_time": production_over_time,
        "temperature_trends": temperature_trends,
        "vibration_trends": vibration_trends,
        "maintenance_history": maintenance_history,
    }


def get_energy_analytics(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    equipment_id: str | None = None,
) -> dict:
    settings = get_settings()
    stmt = select(EnergyRecord)
    if start_date:
        stmt = stmt.where(EnergyRecord.recorded_date >= start_date)
    if end_date:
        stmt = stmt.where(EnergyRecord.recorded_date <= end_date)
    if equipment_id:
        stmt = stmt.where(EnergyRecord.equipment_id == equipment_id)

    rows = list(db.execute(stmt.order_by(EnergyRecord.recorded_date.asc())).scalars().all())
    eq_map = {eq.id: eq for eq in db.execute(select(Equipment)).scalars().all()}

    total_kwh = sum(r.energy_kwh for r in rows)
    total_tonnes = sum(r.production_tonnes for r in rows)
    overall_intensity = round(total_kwh / total_tonnes, 2) if total_tonnes > 0 else 0.0
    factor = settings.emission_factor_kg_co2_per_kwh
    total_co2 = round(total_kwh * factor, 2)

    daily_map: dict[str, dict[str, float]] = defaultdict(lambda: {"energy_kwh": 0.0, "production_tonnes": 0.0})
    eq_totals: dict[str, dict[str, float]] = defaultdict(lambda: {"energy_kwh": 0.0, "production_tonnes": 0.0})

    for r in rows:
        d_key = r.recorded_date.isoformat()
        daily_map[d_key]["energy_kwh"] += r.energy_kwh
        daily_map[d_key]["production_tonnes"] += r.production_tonnes
        eq_totals[r.equipment_id]["energy_kwh"] += r.energy_kwh
        eq_totals[r.equipment_id]["production_tonnes"] += r.production_tonnes

    daily_trend = [
        {
            "date": d,
            "energy_kwh": round(v["energy_kwh"], 2),
            "production_tonnes": round(v["production_tonnes"], 2),
            "energy_intensity": round(v["energy_kwh"] / v["production_tonnes"], 2)
            if v["production_tonnes"] > 0
            else 0.0,
        }
        for d, v in sorted(daily_map.items())
    ]

    equipment_breakdown = [
        {
            "equipment_id": eq_id,
            "equipment_name": eq_map[eq_id].name if eq_id in eq_map else eq_id,
            "energy_kwh": round(v["energy_kwh"], 2),
            "production_tonnes": round(v["production_tonnes"], 2),
            "energy_intensity": round(v["energy_kwh"] / v["production_tonnes"], 2)
            if v["production_tonnes"] > 0
            else 0.0,
            "estimated_co2_kg": round(v["energy_kwh"] * factor, 2),
        }
        for eq_id, v in sorted(eq_totals.items())
    ]

    return {
        "total_energy_kwh": round(total_kwh, 2),
        "total_production_tonnes": round(total_tonnes, 2),
        "overall_energy_intensity": overall_intensity,
        "total_estimated_co2_kg": total_co2,
        "emission_factor_kg_co2_per_kwh": factor,
        "emissions_disclaimer": (
            f"Estimated CO2 uses configurable factor ({factor} kg CO2/kWh) applied to simulated "
            "electricity consumption; not an independently verified emissions audit."
        ),
        "daily_trend": daily_trend,
        "equipment_breakdown": equipment_breakdown,
    }


def get_production_analytics(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    plant_section: str | None = None,
) -> dict:
    stmt = select(ProductionRecord)
    if start_date:
        stmt = stmt.where(ProductionRecord.recorded_date >= start_date)
    if end_date:
        stmt = stmt.where(ProductionRecord.recorded_date <= end_date)
    if plant_section:
        stmt = stmt.where(ProductionRecord.plant_section == plant_section)

    rows = list(db.execute(stmt.order_by(ProductionRecord.recorded_date.asc())).scalars().all())
    total_clinker = sum(r.clinker_tonnes for r in rows)
    total_cement = sum(r.cement_tonnes for r in rows)
    total_target = sum(r.target_tonnes for r in rows)
    achievement = round((total_cement / total_target) * 100.0, 1) if total_target > 0 else 0.0

    daily_map: dict[str, dict[str, float]] = defaultdict(
        lambda: {"clinker_tonnes": 0.0, "cement_tonnes": 0.0, "target_tonnes": 0.0}
    )
    weekly_map: dict[str, dict[str, float]] = defaultdict(
        lambda: {"clinker_tonnes": 0.0, "cement_tonnes": 0.0, "target_tonnes": 0.0}
    )
    monthly_map: dict[str, dict[str, float]] = defaultdict(
        lambda: {"clinker_tonnes": 0.0, "cement_tonnes": 0.0, "target_tonnes": 0.0}
    )
    section_map: dict[str, dict[str, float]] = defaultdict(
        lambda: {"clinker_tonnes": 0.0, "cement_tonnes": 0.0, "target_tonnes": 0.0}
    )

    for r in rows:
        d_key = r.recorded_date.isoformat()
        iso = r.recorded_date.isocalendar()
        w_key = f"{iso.year}-W{iso.week:02d}"
        m_key = r.recorded_date.strftime("%Y-%m")
        for bucket in (
            daily_map[d_key],
            weekly_map[w_key],
            monthly_map[m_key],
            section_map[r.plant_section],
        ):
            bucket["clinker_tonnes"] += r.clinker_tonnes
            bucket["cement_tonnes"] += r.cement_tonnes
            bucket["target_tonnes"] += r.target_tonnes

    def _fmt(mapping: dict[str, dict[str, float]], key_name: str) -> list[dict]:
        return [
            {
                key_name: k,
                "clinker_tonnes": round(v["clinker_tonnes"], 2),
                "cement_tonnes": round(v["cement_tonnes"], 2),
                "target_tonnes": round(v["target_tonnes"], 2),
            }
            for k, v in sorted(mapping.items())
        ]

    return {
        "total_clinker_tonnes": round(total_clinker, 2),
        "total_cement_tonnes": round(total_cement, 2),
        "total_target_tonnes": round(total_target, 2),
        "target_achievement_pct": achievement,
        "daily_production": _fmt(daily_map, "date"),
        "weekly_production": _fmt(weekly_map, "week"),
        "monthly_production": _fmt(monthly_map, "month"),
        "section_breakdown": _fmt(section_map, "plant_section"),
    }


def get_efficiency_analytics(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    energy_data = get_energy_analytics(db, start_date=start_date, end_date=end_date)
    breakdown = energy_data["equipment_breakdown"]
    sorted_eff = sorted(breakdown, key=lambda x: x["energy_intensity"])
    best = sorted_eff[0]["equipment_name"] if sorted_eff else None
    highest = sorted_eff[-1]["equipment_name"] if sorted_eff else None

    return {
        "overall_energy_intensity_kwh_per_tonne": energy_data["overall_energy_intensity"],
        "best_performing_equipment": best,
        "highest_intensity_equipment": highest,
        "equipment_efficiency": sorted_eff,
        "daily_intensity_trend": energy_data["daily_trend"],
        "emissions_disclaimer": energy_data["emissions_disclaimer"],
    }


def generate_csv_report(
    db: Session,
    report_type: str,
    start_date: date | None = None,
    end_date: date | None = None,
    equipment_id: str | None = None,
) -> tuple[str, str]:
    """Build CSV content and filename for requested operational report."""
    output = io.StringIO()
    writer = _SafeCSVWriter(csv.writer(output))
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    if report_type == "equipment":
        writer.writerow(
            [
                "equipment_id",
                "name",
                "equipment_type",
                "plant_section",
                "operating_status",
                "health_score",
                "current_failure_risk",
                "operating_hours",
                "temperature_c",
                "vibration_mms",
                "power_kw",
                "rpm",
                "pressure",
            ]
        )
        rows = _filter_equipment(db, equipment_id=equipment_id)
        for eq in rows:
            writer.writerow(
                [
                    eq.id,
                    eq.name,
                    eq.equipment_type,
                    eq.plant_section,
                    eq.operating_status,
                    eq.health_score,
                    eq.current_failure_risk,
                    eq.operating_hours,
                    eq.temperature,
                    eq.vibration,
                    eq.power_consumption,
                    eq.rpm,
                    eq.pressure or "",
                ]
            )
    elif report_type == "sensors":
        writer.writerow(
            [
                "id",
                "equipment_id",
                "recorded_at",
                "temperature_c",
                "air_temperature_k",
                "process_temperature_k",
                "vibration_mms",
                "rpm",
                "torque_nm",
                "pressure",
                "power_kw",
                "operating_hours",
                "is_anomaly",
                "is_simulated",
            ]
        )
        stmt = select(SensorReading)
        if equipment_id:
            stmt = stmt.where(SensorReading.equipment_id == equipment_id)
        if start_date:
            stmt = stmt.where(SensorReading.recorded_at >= datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc))
        if end_date:
            stmt = stmt.where(SensorReading.recorded_at <= datetime.combine(end_date, datetime.max.time(), tzinfo=timezone.utc))
        for r in db.execute(stmt.order_by(desc(SensorReading.recorded_at)).limit(2000)).scalars():
            writer.writerow(
                [
                    r.id,
                    r.equipment_id,
                    r.recorded_at.isoformat(),
                    r.temperature_c,
                    r.air_temperature,
                    r.process_temperature,
                    r.vibration,
                    r.rpm,
                    r.torque,
                    r.pressure or "",
                    r.power_consumption,
                    r.operating_hours,
                    r.is_anomaly,
                    r.is_simulated,
                ]
            )
    elif report_type == "maintenance":
        writer.writerow(
            ["order_code", "equipment_id", "title", "priority", "status", "assigned_to", "scheduled_date", "completed_date", "notes"]
        )
        stmt = select(MaintenanceOrder)
        if equipment_id:
            stmt = stmt.where(MaintenanceOrder.equipment_id == equipment_id)
        for m in db.execute(stmt.order_by(desc(MaintenanceOrder.created_at))).scalars():
            writer.writerow(
                [
                    m.order_code,
                    m.equipment_id,
                    m.title,
                    m.priority,
                    m.status,
                    m.assigned_to,
                    m.scheduled_date.isoformat() if m.scheduled_date else "",
                    m.completed_date.isoformat() if m.completed_date else "",
                    m.notes or "",
                ]
            )
    elif report_type == "alerts":
        writer.writerow(
            ["id", "equipment_id", "alert_type", "severity", "status", "title", "metric_value", "threshold_value", "triggered_at", "acknowledged_by", "resolved_by"]
        )
        stmt = select(Alert)
        if equipment_id:
            stmt = stmt.where(Alert.equipment_id == equipment_id)
        if start_date:
            stmt = stmt.where(Alert.triggered_at >= datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc))
        if end_date:
            stmt = stmt.where(Alert.triggered_at <= datetime.combine(end_date, datetime.max.time(), tzinfo=timezone.utc))
        for a in db.execute(stmt.order_by(desc(Alert.triggered_at))).scalars():
            writer.writerow(
                [
                    a.id,
                    a.equipment_id,
                    a.alert_type,
                    a.severity,
                    a.status,
                    a.title,
                    a.metric_value or "",
                    a.threshold_value or "",
                    a.triggered_at.isoformat(),
                    a.acknowledged_by or "",
                    a.resolved_by or "",
                ]
            )
    elif report_type == "energy":
        writer.writerow(
            ["equipment_id", "recorded_date", "energy_kwh", "production_tonnes", "energy_intensity_kwh_per_tonne", "estimated_co2_kg", "emission_factor", "is_simulated"]
        )
        stmt = select(EnergyRecord)
        if equipment_id:
            stmt = stmt.where(EnergyRecord.equipment_id == equipment_id)
        if start_date:
            stmt = stmt.where(EnergyRecord.recorded_date >= start_date)
        if end_date:
            stmt = stmt.where(EnergyRecord.recorded_date <= end_date)
        for e in db.execute(stmt.order_by(EnergyRecord.recorded_date.desc())).scalars():
            writer.writerow(
                [
                    e.equipment_id,
                    e.recorded_date.isoformat(),
                    e.energy_kwh,
                    e.production_tonnes,
                    e.energy_intensity_kwh_per_tonne,
                    e.estimated_co2_kg,
                    e.emission_factor_used,
                    e.is_simulated,
                ]
            )
    elif report_type == "production":
        writer.writerow(
            ["recorded_date", "shift", "plant_section", "clinker_tonnes", "cement_tonnes", "target_tonnes", "operating_hours", "is_simulated"]
        )
        stmt = select(ProductionRecord)
        if start_date:
            stmt = stmt.where(ProductionRecord.recorded_date >= start_date)
        if end_date:
            stmt = stmt.where(ProductionRecord.recorded_date <= end_date)
        for p in db.execute(stmt.order_by(ProductionRecord.recorded_date.desc())).scalars():
            writer.writerow(
                [
                    p.recorded_date.isoformat(),
                    p.shift,
                    p.plant_section,
                    p.clinker_tonnes,
                    p.cement_tonnes,
                    p.target_tonnes,
                    p.operating_hours,
                    p.is_simulated,
                ]
            )
    elif report_type == "predictions":
        writer.writerow(
            ["id", "equipment_id", "failure_probability", "risk_level", "recommended_action", "model_version", "is_anomaly", "predicted_at"]
        )
        stmt = select(Prediction)
        if equipment_id:
            stmt = stmt.where(Prediction.equipment_id == equipment_id)
        if start_date:
            stmt = stmt.where(Prediction.predicted_at >= datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc))
        if end_date:
            stmt = stmt.where(Prediction.predicted_at <= datetime.combine(end_date, datetime.max.time(), tzinfo=timezone.utc))
        for pr in db.execute(stmt.order_by(desc(Prediction.predicted_at)).limit(2000)).scalars():
            writer.writerow(
                [
                    pr.id,
                    pr.equipment_id,
                    pr.failure_probability,
                    pr.risk_level,
                    pr.recommended_action,
                    pr.model_version,
                    pr.is_anomaly,
                    pr.predicted_at.isoformat(),
                ]
            )
    else:
        raise ValueError(f"Unsupported report type: {report_type}")

    filename = f"cementiq_{report_type}_report_{ts}.csv"
    return output.getvalue(), filename

