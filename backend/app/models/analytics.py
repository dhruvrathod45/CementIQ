"""Production output and energy consumption ORM models."""

from __future__ import annotations

from datetime import date

from sqlalchemy import Boolean, Date, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class ProductionRecord(Base, TimestampMixin):
    """Daily/shift synthetic production output record for cement plant sections."""

    __tablename__ = "production_records"
    __table_args__ = (
        Index("ix_production_date_section", "recorded_date", "plant_section"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recorded_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    shift: Mapped[str] = mapped_column(String(20), nullable=False, default="Day")
    plant_section: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    clinker_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    cement_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    target_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    operating_hours: Mapped[float] = mapped_column(Float, nullable=False, default=24.0)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class EnergyRecord(Base, TimestampMixin):
    """Equipment-level daily energy consumption and intensity record."""

    __tablename__ = "energy_records"
    __table_args__ = (
        Index("ix_energy_eq_date", "equipment_id", "recorded_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    equipment_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recorded_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    energy_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    production_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    energy_intensity_kwh_per_tonne: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_co2_kg: Mapped[float] = mapped_column(Float, nullable=False)
    emission_factor_used: Mapped[float] = mapped_column(Float, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    equipment = relationship("Equipment", back_populates="energy_records")

