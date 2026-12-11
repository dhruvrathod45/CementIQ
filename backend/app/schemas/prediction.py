"""Predictive maintenance ML request/response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PredictRequest(BaseModel):
    equipment_id: str = Field(min_length=3, max_length=32)
    air_temperature: float | None = Field(default=None, ge=240.0, le=420.0)
    process_temperature: float | None = Field(default=None, ge=240.0, le=450.0)
    rotational_speed: float | None = Field(default=None, ge=0.0, le=5000.0)
    torque: float | None = Field(default=None, ge=0.0, le=500.0)
    tool_wear: float | None = Field(default=None, ge=0.0, le=500.0)
    vibration: float | None = Field(default=None, ge=0.0, le=50.0)
    operating_hours: float | None = Field(default=None, ge=0.0)
    power_consumption: float | None = Field(default=None, ge=0.0, le=10000.0)
    equipment_type: str | None = None


class PredictBatchRequest(BaseModel):
    equipment_ids: list[str] | None = None


class PredictionFactor(BaseModel):
    feature: str
    z_score: float
    importance: float
    contribution: float


class PredictionOut(BaseModel):
    equipment_id: str
    equipment_name: str | None = None
    failure_probability: float
    risk_level: str
    recommended_action: str
    model_version: str
    is_anomaly: bool = False
    anomaly_score: float | None = None
    top_factors: list[PredictionFactor] = []
    prototype_notice: str


class PredictionHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: str
    failure_probability: float
    risk_level: str
    recommended_action: str
    model_version: str
    is_anomaly: bool
    anomaly_score: float | None
    top_factors: list[dict[str, Any]]
    predicted_at: datetime


class ModelMetricsOut(BaseModel):
    model_version: str
    selected_model: str
    selection_criterion: str
    trained_at: str
    dataset_summary: dict[str, Any]
    model_comparisons: list[dict[str, Any]]
    selected_metrics: dict[str, Any]
    feature_importances: list[dict[str, Any]]
    anomaly_detector: dict[str, Any]
    disclaimer: str

