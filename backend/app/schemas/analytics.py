"""Dashboard, energy, production, and efficiency analytics schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class DashboardKPIs(BaseModel):
    total_equipment: int
    operational_equipment: int
    equipment_at_risk: int
    critical_alerts: int
    average_health_score: float
    total_energy_kwh: float
    total_production_tonnes: float
    energy_intensity_kwh_per_tonne: float


class DashboardOverviewOut(BaseModel):
    plant_name: str
    is_simulated_data: bool
    last_updated: datetime
    simulator_running: bool
    kpis: DashboardKPIs
    recent_alerts: list[dict[str, Any]]
    high_risk_equipment: list[dict[str, Any]]


class DashboardAnalyticsOut(BaseModel):
    health_distribution: list[dict[str, Any]]
    risk_distribution: list[dict[str, Any]]
    energy_over_time: list[dict[str, Any]]
    production_over_time: list[dict[str, Any]]
    temperature_trends: list[dict[str, Any]]
    vibration_trends: list[dict[str, Any]]
    maintenance_history: list[dict[str, Any]]


class EnergyAnalyticsOut(BaseModel):
    total_energy_kwh: float
    total_production_tonnes: float
    overall_energy_intensity: float
    total_estimated_co2_kg: float
    emission_factor_kg_co2_per_kwh: float
    emissions_disclaimer: str
    daily_trend: list[dict[str, Any]]
    equipment_breakdown: list[dict[str, Any]]


class ProductionAnalyticsOut(BaseModel):
    total_clinker_tonnes: float
    total_cement_tonnes: float
    total_target_tonnes: float
    target_achievement_pct: float
    daily_production: list[dict[str, Any]]
    weekly_production: list[dict[str, Any]]
    monthly_production: list[dict[str, Any]]
    section_breakdown: list[dict[str, Any]]


class EfficiencyAnalyticsOut(BaseModel):
    overall_energy_intensity_kwh_per_tonne: float
    best_performing_equipment: str | None
    highest_intensity_equipment: str | None
    equipment_efficiency: list[dict[str, Any]]
    daily_intensity_trend: list[dict[str, Any]]
    emissions_disclaimer: str

