"""Idempotent database seeder for CementIQ roles, demo users, equipment, and synthetic history."""

from __future__ import annotations

import json
import random
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.ml.service import ml_service
from app.models.alert import Alert
from app.models.analytics import EnergyRecord, ProductionRecord
from app.models.equipment import Equipment
from app.models.maintenance import MaintenanceOrder
from app.models.prediction import ModelMetadata, Prediction
from app.models.sensor import SensorReading
from app.models.user import Permission, Role, User

PERMISSIONS_CATALOG: list[tuple[str, str]] = [
    ("equipment:read", "View industrial equipment inventory and details"),
    ("equipment:write", "Create and update equipment records"),
    ("equipment:delete", "Delete equipment records"),
    ("sensors:read", "View real-time and historical sensor readings"),
    ("sensors:write", "Ingest sensor readings"),
    ("predictions:run", "Run ML predictive maintenance inference"),
    ("alerts:manage", "Acknowledge and resolve operational alerts"),
    ("maintenance:write", "Create and update maintenance work orders"),
    ("simulator:control", "Start and stop simulated sensor streams"),
]

ROLE_PERMISSIONS_MAP: dict[str, list[str]] = {
    "Administrator": [code for code, _ in PERMISSIONS_CATALOG],
    "Plant Manager": [
        "equipment:read",
        "equipment:write",
        "equipment:delete",
        "sensors:read",
        "sensors:write",
        "predictions:run",
        "alerts:manage",
        "maintenance:write",
        "simulator:control",
    ],
    "Maintenance Engineer": [
        "equipment:read",
        "equipment:write",
        "sensors:read",
        "sensors:write",
        "predictions:run",
        "alerts:manage",
        "maintenance:write",
        "simulator:control",
    ],
    "Viewer": [
        "equipment:read",
        "sensors:read",
    ],
}

SEED_EQUIPMENT: list[dict] = [
    {
        "id": "EQ-001",
        "name": "Rotary Kiln #1",
        "equipment_type": "Rotary Kiln",
        "plant_section": "Pyroprocessing",
        "operating_status": "Operational",
        "installation_date": date(2020, 3, 15),
        "last_maintenance_date": date(2026, 9, 12),
        "next_maintenance_date": date(2026, 12, 20),
        "health_score": 88.5,
        "current_failure_risk": 0.14,
        "operating_hours": 6420.0,
        "temperature": 96.4,
        "air_temperature": 305.2,
        "vibration": 2.95,
        "power_consumption": 618.0,
        "rpm": 1385.0,
        "torque": 53.5,
        "tool_wear": 112.0,
        "pressure": 1.85,
    },
    {
        "id": "EQ-002",
        "name": "Cement Ball Mill #2",
        "equipment_type": "Cement Ball Mill",
        "plant_section": "Finish Grinding",
        "operating_status": "Warning",
        "installation_date": date(2021, 6, 10),
        "last_maintenance_date": date(2026, 7, 18),
        "next_maintenance_date": date(2026, 12, 15),
        "health_score": 56.0,
        "current_failure_risk": 0.64,
        "operating_hours": 7890.0,
        "temperature": 119.5,
        "air_temperature": 304.8,
        "vibration": 4.55,
        "power_consumption": 685.0,
        "rpm": 1410.0,
        "torque": 66.0,
        "tool_wear": 192.0,
        "pressure": 1.32,
    },
    {
        "id": "EQ-003",
        "name": "Raw Mill #1",
        "equipment_type": "Raw Mill",
        "plant_section": "Raw Meal Preparation",
        "operating_status": "Operational",
        "installation_date": date(2021, 11, 4),
        "last_maintenance_date": date(2026, 10, 5),
        "next_maintenance_date": date(2027, 1, 15),
        "health_score": 91.2,
        "current_failure_risk": 0.09,
        "operating_hours": 4120.0,
        "temperature": 77.8,
        "air_temperature": 300.1,
        "vibration": 2.38,
        "power_consumption": 452.0,
        "rpm": 1515.0,
        "torque": 43.2,
        "tool_wear": 86.0,
        "pressure": 1.18,
    },
    {
        "id": "EQ-004",
        "name": "Grate Clinker Cooler #1",
        "equipment_type": "Clinker Cooler",
        "plant_section": "Clinker Cooling",
        "operating_status": "Operational",
        "installation_date": date(2020, 8, 22),
        "last_maintenance_date": date(2026, 10, 28),
        "next_maintenance_date": date(2027, 1, 28),
        "health_score": 86.0,
        "current_failure_risk": 0.17,
        "operating_hours": 5340.0,
        "temperature": 92.0,
        "air_temperature": 303.9,
        "vibration": 2.52,
        "power_consumption": 308.0,
        "rpm": 1425.0,
        "torque": 39.8,
        "tool_wear": 98.0,
        "pressure": 2.42,
    },
    {
        "id": "EQ-005",
        "name": "Limestone Conveyor Belt A",
        "equipment_type": "Conveyor Belt",
        "plant_section": "Material Handling",
        "operating_status": "Operational",
        "installation_date": date(2019, 5, 19),
        "last_maintenance_date": date(2026, 11, 2),
        "next_maintenance_date": date(2027, 2, 2),
        "health_score": 93.4,
        "current_failure_risk": 0.07,
        "operating_hours": 5980.0,
        "temperature": 58.2,
        "air_temperature": 298.4,
        "vibration": 1.92,
        "power_consumption": 142.0,
        "rpm": 1625.0,
        "torque": 31.4,
        "tool_wear": 74.0,
        "pressure": None,
    },
    {
        "id": "EQ-006",
        "name": "Kiln Main Drive Motor",
        "equipment_type": "Industrial Motors",
        "plant_section": "Pyroprocessing",
        "operating_status": "Critical",
        "installation_date": date(2019, 9, 11),
        "last_maintenance_date": date(2026, 6, 14),
        "next_maintenance_date": date(2026, 12, 12),
        "health_score": 32.5,
        "current_failure_risk": 0.84,
        "operating_hours": 8650.0,
        "temperature": 138.2,
        "air_temperature": 307.4,
        "vibration": 5.82,
        "power_consumption": 395.0,
        "rpm": 1310.0,
        "torque": 68.5,
        "tool_wear": 218.0,
        "pressure": None,
    },
    {
        "id": "EQ-007",
        "name": "High-Efficiency Air Separator #1",
        "equipment_type": "Separator",
        "plant_section": "Finish Grinding",
        "operating_status": "Operational",
        "installation_date": date(2022, 2, 14),
        "last_maintenance_date": date(2026, 11, 10),
        "next_maintenance_date": date(2027, 2, 10),
        "health_score": 94.0,
        "current_failure_risk": 0.06,
        "operating_hours": 3480.0,
        "temperature": 63.5,
        "air_temperature": 299.0,
        "vibration": 2.05,
        "power_consumption": 206.0,
        "rpm": 1655.0,
        "torque": 34.5,
        "tool_wear": 68.0,
        "pressure": 1.06,
    },
    {
        "id": "EQ-008",
        "name": "Vertical Roller Grinding System",
        "equipment_type": "Grinding System",
        "plant_section": "Raw Meal Preparation",
        "operating_status": "Maintenance",
        "installation_date": date(2021, 1, 25),
        "last_maintenance_date": date(2026, 12, 9),
        "next_maintenance_date": date(2027, 3, 9),
        "health_score": 78.0,
        "current_failure_risk": 0.24,
        "operating_hours": 5110.0,
        "temperature": 81.0,
        "air_temperature": 301.2,
        "vibration": 2.75,
        "power_consumption": 495.0,
        "rpm": 1465.0,
        "torque": 49.0,
        "tool_wear": 115.0,
        "pressure": 1.44,
    },
]


def seed_rbac_and_users(db: Session) -> None:
    """Create roles, permissions, and development demo accounts idempotently."""
    settings = get_settings()
    if settings.environment.lower() not in {"development", "test"}:
        raise RuntimeError("Demo account seeding is permitted only in development or test environments.")
    perm_objs: dict[str, Permission] = {}

    for code, desc in PERMISSIONS_CATALOG:
        perm = db.execute(select(Permission).where(Permission.code == code)).scalar_one_or_none()
        if perm is None:
            perm = Permission(code=code, description=desc)
            db.add(perm)
            db.flush()
        perm_objs[code] = perm

    role_objs: dict[str, Role] = {}
    for role_name, perm_codes in ROLE_PERMISSIONS_MAP.items():
        role = db.execute(select(Role).where(Role.name == role_name)).scalar_one_or_none()
        if role is None:
            role = Role(name=role_name, description=f"{role_name} access role")
            db.add(role)
            db.flush()
        role.permissions = [perm_objs[c] for c in perm_codes]
        role_objs[role_name] = role

    demo_users = [
        (settings.demo_admin_email, "Dhruv Alpesh Rathod", settings.demo_admin_password, "Administrator"),
        (settings.demo_manager_email, "Priya Sharma (Demo Manager)", settings.demo_manager_password, "Plant Manager"),
        (settings.demo_engineer_email, "Rohan Mehta (Demo Engineer)", settings.demo_engineer_password, "Maintenance Engineer"),
        (settings.demo_viewer_email, "Neha Iyer (Demo Viewer)", settings.demo_viewer_password, "Viewer"),
    ]
    for email, full_name, password, role_name in demo_users:
        normalized = email.lower().strip()
        user = db.execute(select(User).where(User.email == normalized)).scalar_one_or_none()
        if user is None:
            user = User(
                email=normalized,
                full_name=full_name,
                password_hash=hash_password(password),
                role_id=role_objs[role_name].id,
                is_active=True,
            )
            db.add(user)
        elif role_name == "Administrator" and user.full_name != full_name:
            user.full_name = full_name
    db.commit()


def seed_database(db: Session) -> dict[str, int]:
    """Seed all CementIQ tables with synthetic demo operational data."""
    settings = get_settings()
    if settings.environment.lower() not in {"development", "test"}:
        raise RuntimeError("Synthetic demo data seeding is permitted only in development or test environments.")
    seed_rbac_and_users(db)
    rng = random.Random(2026)

    # 1. Equipment
    eq_added = 0
    for item in SEED_EQUIPMENT:
        existing = db.execute(select(Equipment).where(Equipment.id == item["id"])).scalar_one_or_none()
        if existing is None:
            db.add(Equipment(**item))
            eq_added += 1
    db.commit()

    # 2. Model metadata
    meta = ml_service.get_metadata()
    existing_meta = db.execute(
        select(ModelMetadata).where(ModelMetadata.model_version == meta["model_version"])
    ).scalar_one_or_none()
    if existing_meta is None:
        db.add(
            ModelMetadata(
                model_version=meta["model_version"],
                selected_model=meta["selected_model"],
                metrics_json=meta["selected_metrics"],
                feature_names_json=meta["feature_names"],
                feature_importances_json=meta["feature_importances"],
                dataset_summary_json=meta["dataset_summary"],
                is_active=True,
                trained_at=datetime.fromisoformat(meta["trained_at"]),
            )
        )
        db.commit()

    # 3. Sensor readings & predictions (14 days x 6 points/day if empty)
    sensors_added = 0
    existing_readings = db.execute(select(SensorReading.id).limit(1)).scalar_one_or_none()
    if existing_readings is None:
        now = datetime.now(timezone.utc)
        for item in SEED_EQUIPMENT:
            eq_id = item["id"]
            for step in range(42):
                ts = now - timedelta(hours=(42 - step) * 8)
                drift = (step / 42.0) * (0.2 if item["operating_status"] in ("Warning", "Critical") else 0.03)
                temp_c = round(item["temperature"] * (0.94 + drift * 0.35) + rng.gauss(0, 1.8), 2)
                air_temp = round(item["air_temperature"] + rng.gauss(0, 1.1), 2)
                proc_temp = round(air_temp + max(8.0, (temp_c - 50.0) * 0.25), 2)
                vib = round(max(0.5, item["vibration"] * (0.88 + drift * 0.5) + rng.gauss(0, 0.2)), 3)
                rpm = round(item["rpm"] + rng.gauss(0, 22.0), 1)
                torque = round(max(15.0, item["torque"] + rng.gauss(0, 2.5)), 2)
                power = round(max(60.0, item["power_consumption"] + rng.gauss(0, 12.0)), 2)
                hours = round(max(100.0, item["operating_hours"] - (42 - step) * 8.0), 1)
                is_anom = item["operating_status"] == "Critical" and step >= 35

                db.add(
                    SensorReading(
                        equipment_id=eq_id,
                        recorded_at=ts,
                        air_temperature=air_temp,
                        process_temperature=proc_temp,
                        temperature_c=temp_c,
                        vibration=vib,
                        rpm=rpm,
                        torque=torque,
                        pressure=item["pressure"],
                        power_consumption=power,
                        operating_hours=hours,
                        tool_wear=item["tool_wear"],
                        is_anomaly=is_anom,
                        anomaly_score=-0.08 if is_anom else 0.11,
                        is_simulated=True,
                    )
                )
                sensors_added += 1

            # Seed latest ML prediction for each equipment
            ml_features = {
                "equipment_id": eq_id,
                "air_temperature": item["air_temperature"],
                "process_temperature": round(item["temperature"] + 273.15, 2)
                if item["temperature"] < 200
                else item["temperature"],
                "rotational_speed": item["rpm"],
                "torque": item["torque"],
                "tool_wear": item["tool_wear"],
                "vibration": item["vibration"],
                "operating_hours": item["operating_hours"],
                "power_consumption": item["power_consumption"],
                "equipment_type": item["equipment_type"],
            }
            pred = ml_service.predict_one(ml_features)
            db.add(
                Prediction(
                    equipment_id=eq_id,
                    failure_probability=pred["failure_probability"],
                    risk_level=pred["risk_level"],
                    recommended_action=pred["recommended_action"],
                    model_version=pred["model_version"],
                    is_anomaly=pred["is_anomaly"],
                    anomaly_score=pred["anomaly_score"],
                    input_features=ml_features,
                    top_factors=pred["top_factors"],
                    predicted_at=now - timedelta(minutes=15),
                )
            )
            eq_obj = db.execute(select(Equipment).where(Equipment.id == eq_id)).scalar_one()
            eq_obj.current_failure_risk = pred["failure_probability"]
            eq_obj.health_score = round(
                max(5.0, min(100.0, (1.0 - pred["failure_probability"]) * 100.0)), 1
            )
            db.add(eq_obj)
        db.commit()

    # 4. Production & Energy records (14 days if empty)
    existing_prod = db.execute(select(ProductionRecord.id).limit(1)).scalar_one_or_none()
    if existing_prod is None:
        today = date.today()
        sections = [
            ("Raw Meal Preparation", 0.0, 1450.0, 1500.0),
            ("Pyroprocessing", 1320.0, 0.0, 1350.0),
            ("Finish Grinding", 0.0, 1380.0, 1420.0),
        ]
        for day_offset in range(14, -1, -1):
            d = today - timedelta(days=day_offset)
            for sec, clinker_base, cement_base, target in sections:
                clinker = round(clinker_base * rng.uniform(0.92, 1.05), 1) if clinker_base else 0.0
                cement = round(cement_base * rng.uniform(0.92, 1.06), 1) if cement_base else round(clinker * 0.96, 1)
                db.add(
                    ProductionRecord(
                        recorded_date=d,
                        shift="Combined",
                        plant_section=sec,
                        clinker_tonnes=clinker,
                        cement_tonnes=cement,
                        target_tonnes=target,
                        operating_hours=round(rng.uniform(21.5, 24.0), 1),
                        is_simulated=True,
                    )
                )

            for item in SEED_EQUIPMENT:
                daily_kwh = round(item["power_consumption"] * rng.uniform(18.5, 22.8), 2)
                prod_t = round(rng.uniform(140.0, 220.0), 2)
                intensity = round(daily_kwh / prod_t, 2)
                factor = settings.emission_factor_kg_co2_per_kwh
                db.add(
                    EnergyRecord(
                        equipment_id=item["id"],
                        recorded_date=d,
                        energy_kwh=daily_kwh,
                        production_tonnes=prod_t,
                        energy_intensity_kwh_per_tonne=intensity,
                        estimated_co2_kg=round(daily_kwh * factor, 2),
                        emission_factor_used=factor,
                        is_simulated=True,
                    )
                )
        db.commit()

    # 5. Maintenance work orders (if empty)
    existing_wo = db.execute(select(MaintenanceOrder.id).limit(1)).scalar_one_or_none()
    if existing_wo is None:
        now = datetime.now(timezone.utc)
        orders = [
            MaintenanceOrder(
                order_code="WO-1001",
                equipment_id="EQ-006",
                title="Inspect Kiln Main Drive Bearing & Alignment",
                description="High vibration (5.82 mm/s) and elevated winding temperature detected in simulated telemetry.",
                priority="Critical",
                status="Open",
                assigned_to="Rohan Mehta",
                scheduled_date=now + timedelta(hours=6),
                notes="Priority vibration diagnostics and thermal imaging required.",
            ),
            MaintenanceOrder(
                order_code="WO-1002",
                equipment_id="EQ-002",
                title="Ball Mill Liner Wear & Trunnion Lubrication Check",
                description="Elevated torque and wear index flagged by predictive maintenance model.",
                priority="High",
                status="Scheduled",
                assigned_to="Vikram Nair",
                scheduled_date=now + timedelta(days=2),
                notes="Scheduled during planned off-peak grinding window.",
            ),
            MaintenanceOrder(
                order_code="WO-1003",
                equipment_id="EQ-008",
                title="Vertical Roller Mill Hydraulic Pressure Calibration",
                description="Routine preventive calibration and roller seal inspection.",
                priority="Medium",
                status="In Progress",
                assigned_to="Rohan Mehta",
                scheduled_date=now,
                notes="Isolation lock-out/tag-out active.",
            ),
            MaintenanceOrder(
                order_code="WO-1004",
                equipment_id="EQ-001",
                title="Rotary Kiln Tire & Support Roller Preventive Inspection",
                description="Completed quarterly pyroprocessing mechanical inspection.",
                priority="Medium",
                status="Completed",
                assigned_to="Suresh Kulkarni",
                scheduled_date=now - timedelta(days=20),
                completed_date=now - timedelta(days=19),
                notes="All clearances within specification.",
            ),
        ]
        db.add_all(orders)
        db.commit()

    # 6. Initial Alerts (if empty)
    existing_alerts = db.execute(select(Alert.id).limit(1)).scalar_one_or_none()
    if existing_alerts is None:
        now = datetime.now(timezone.utc)
        alerts = [
            Alert(
                equipment_id="EQ-006",
                alert_type="Vibration Warning",
                severity="CRITICAL",
                status="OPEN",
                title="Critical Vibration Spike on Kiln Main Drive Motor",
                description="Simulated vibration reached 5.82 mm/s (threshold 5.50 mm/s).",
                metric_value=5.82,
                threshold_value=5.50,
                triggered_at=now - timedelta(minutes=18),
            ),
            Alert(
                equipment_id="EQ-006",
                alert_type="Temperature Warning",
                severity="CRITICAL",
                status="OPEN",
                title="Critical Over-Temperature on Kiln Main Drive Motor",
                description="Simulated motor casing temperature reached 138.2 °C (threshold 135.0 °C).",
                metric_value=138.2,
                threshold_value=135.0,
                triggered_at=now - timedelta(minutes=14),
            ),
            Alert(
                equipment_id="EQ-002",
                alert_type="Equipment Failure Risk",
                severity="HIGH",
                status="ACKNOWLEDGED",
                title="High ML Failure Risk on Cement Ball Mill #2",
                description="Prototype ML risk score indicates elevated wear and thermal stress.",
                metric_value=0.64,
                threshold_value=0.60,
                triggered_at=now - timedelta(hours=2),
                acknowledged_at=now - timedelta(hours=1, minutes=30),
                acknowledged_by="Priya Sharma (Demo Manager)",
            ),
            Alert(
                equipment_id="EQ-004",
                alert_type="Maintenance Due",
                severity="WARNING",
                status="RESOLVED",
                title="Scheduled Filter Inspection Completed on Grate Clinker Cooler #1",
                description="Preventive inspection checklist verified.",
                triggered_at=now - timedelta(days=2),
                acknowledged_at=now - timedelta(days=2),
                acknowledged_by="Rohan Mehta (Demo Engineer)",
                resolved_at=now - timedelta(days=1),
                resolved_by="Rohan Mehta (Demo Engineer)",
                resolution_notes="Completed preventive check; cooler airflow nominal.",
            ),
        ]
        db.add_all(alerts)
        db.commit()

    return {"equipment_added": eq_added, "sensor_readings_added": sensors_added}
