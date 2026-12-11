"""Sensor telemetry Pydantic schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SensorReadingCreate(BaseModel):
    equipment_id: str = Field(min_length=3, max_length=32)
    air_temperature: float = Field(ge=240.0, le=420.0)
    process_temperature: float = Field(ge=240.0, le=450.0)
    temperature_c: float | None = Field(default=None, ge=-20.0, le=1600.0)
    vibration: float = Field(ge=0.0, le=50.0)
    rpm: float = Field(ge=0.0, le=5000.0)
    torque: float = Field(ge=0.0, le=500.0)
    pressure: float | None = Field(default=None, ge=0.0, le=1000.0)
    power_consumption: float = Field(ge=0.0, le=10000.0)
    operating_hours: float = Field(ge=0.0)
    tool_wear: float = Field(default=100.0, ge=0.0, le=500.0)
    is_simulated: bool = True


class SensorReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: str
    recorded_at: datetime
    air_temperature: float
    process_temperature: float
    temperature_c: float
    vibration: float
    rpm: float
    torque: float
    pressure: float | None
    power_consumption: float
    operating_hours: float
    tool_wear: float
    is_anomaly: bool
    anomaly_score: float | None
    is_simulated: bool


class SensorLatestOut(BaseModel):
    equipment_id: str
    equipment_name: str
    equipment_type: str
    plant_section: str
    operating_status: str
    latest_reading: SensorReadingOut | None

