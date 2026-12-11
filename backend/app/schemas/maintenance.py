"""Maintenance work order Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MaintenancePriority = Literal["Low", "Medium", "High", "Critical"]
MaintenanceStatus = Literal["Open", "Scheduled", "In Progress", "Completed", "Cancelled"]


class MaintenanceCreate(BaseModel):
    equipment_id: str = Field(min_length=3, max_length=32)
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=3, max_length=2000)
    priority: MaintenancePriority = "Medium"
    status: MaintenanceStatus = "Open"
    assigned_to: str = Field(min_length=2, max_length=120)
    scheduled_date: datetime | None = None
    notes: str | None = None


class MaintenanceUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, min_length=3, max_length=2000)
    priority: MaintenancePriority | None = None
    status: MaintenanceStatus | None = None
    assigned_to: str | None = Field(default=None, min_length=2, max_length=120)
    scheduled_date: datetime | None = None
    completed_date: datetime | None = None
    notes: str | None = None


class MaintenanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_code: str
    equipment_id: str
    title: str
    description: str
    priority: str
    status: str
    assigned_to: str
    created_by_id: int | None
    scheduled_date: datetime | None
    completed_date: datetime | None
    notes: str | None
    created_at: datetime
    updated_at: datetime

