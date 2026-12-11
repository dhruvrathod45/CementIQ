"""Equipment CRUD and detail Pydantic schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EquipmentStatus = Literal["Operational", "Warning", "Critical", "Maintenance", "Offline"]
EquipmentType = Literal[
    "Rotary Kiln",
    "Cement Ball Mill",
    "Raw Mill",
    "Clinker Cooler",
    "Conveyor Belt",
    "Industrial Motors",
    "Separator",
    "Grinding System",
]


class EquipmentBase(BaseModel):
    name: str = Field(min_length=2, max_length=140)
    equipment_type: EquipmentType
    plant_section: str = Field(min_length=2, max_length=80)
    operating_status: EquipmentStatus = "Operational"
    installation_date: date
    last_maintenance_date: date | None = None
    next_maintenance_date: date | None = None
    health_score: float = Field(default=90.0, ge=0.0, le=100.0)
    current_failure_risk: float = Field(default=0.10, ge=0.0, le=1.0)
    operating_hours: float = Field(default=0.0, ge=0.0)
    temperature: float = Field(default=85.0, ge=-20.0, le=1600.0)
    air_temperature: float = Field(default=300.0, ge=250.0, le=400.0)
    vibration: float = Field(default=2.0, ge=0.0, le=50.0)
    power_consumption: float = Field(default=250.0, ge=0.0)
    rpm: float = Field(default=1450.0, ge=0.0)
    torque: float = Field(default=42.0, ge=0.0)
    tool_wear: float = Field(default=85.0, ge=0.0)
    pressure: float | None = Field(default=None, ge=0.0)


class EquipmentCreate(EquipmentBase):
    id: str = Field(pattern=r"^EQ-\d{3,6}$", examples=["EQ-009"])


class EquipmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=140)
    equipment_type: EquipmentType | None = None
    plant_section: str | None = Field(default=None, min_length=2, max_length=80)
    operating_status: EquipmentStatus | None = None
    last_maintenance_date: date | None = None
    next_maintenance_date: date | None = None
    health_score: float | None = Field(default=None, ge=0.0, le=100.0)
    current_failure_risk: float | None = Field(default=None, ge=0.0, le=1.0)
    operating_hours: float | None = Field(default=None, ge=0.0)
    temperature: float | None = Field(default=None, ge=-20.0, le=1600.0)
    vibration: float | None = Field(default=None, ge=0.0, le=50.0)
    power_consumption: float | None = Field(default=None, ge=0.0)
    rpm: float | None = Field(default=None, ge=0.0)
    torque: float | None = Field(default=None, ge=0.0)
    tool_wear: float | None = Field(default=None, ge=0.0)
    pressure: float | None = Field(default=None, ge=0.0)


class EquipmentOut(EquipmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime

