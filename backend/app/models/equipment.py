"""Industrial equipment ORM model."""

from __future__ import annotations

from datetime import date

from sqlalchemy import CheckConstraint, Date, Float, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Equipment(Base, TimestampMixin):
    """Cement plant machinery asset and current operational snapshot."""

    __tablename__ = "equipment"
    __table_args__ = (
        CheckConstraint("health_score >= 0.0 AND health_score <= 100.0", name="ck_equipment_health"),
        CheckConstraint(
            "current_failure_risk >= 0.0 AND current_failure_risk <= 1.0",
            name="ck_equipment_risk",
        ),
        Index("ix_equipment_section_status", "plant_section", "operating_status"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False, index=True)
    equipment_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    plant_section: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    operating_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="Operational", index=True
    )

    installation_date: Mapped[date] = mapped_column(Date, nullable=False)
    last_maintenance_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    next_maintenance_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    health_score: Mapped[float] = mapped_column(Float, nullable=False, default=90.0)
    current_failure_risk: Mapped[float] = mapped_column(Float, nullable=False, default=0.08)
    operating_hours: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    temperature: Mapped[float] = mapped_column(Float, nullable=False, default=75.0)
    air_temperature: Mapped[float] = mapped_column(Float, nullable=False, default=300.0)
    vibration: Mapped[float] = mapped_column(Float, nullable=False, default=2.2)
    power_consumption: Mapped[float] = mapped_column(Float, nullable=False, default=250.0)
    rpm: Mapped[float] = mapped_column(Float, nullable=False, default=1450.0)
    torque: Mapped[float] = mapped_column(Float, nullable=False, default=42.0)
    tool_wear: Mapped[float] = mapped_column(Float, nullable=False, default=80.0)
    pressure: Mapped[float | None] = mapped_column(Float, nullable=True)

    sensor_readings = relationship(
        "SensorReading", back_populates="equipment", cascade="all, delete-orphan"
    )
    predictions = relationship(
        "Prediction", back_populates="equipment", cascade="all, delete-orphan"
    )
    maintenance_orders = relationship(
        "MaintenanceOrder", back_populates="equipment", cascade="all, delete-orphan"
    )
    alerts = relationship("Alert", back_populates="equipment", cascade="all, delete-orphan")
    energy_records = relationship(
        "EnergyRecord", back_populates="equipment", cascade="all, delete-orphan"
    )

