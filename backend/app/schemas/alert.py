"""Alert and notification Pydantic schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: str
    alert_type: str
    severity: str
    status: str
    title: str
    description: str
    metric_value: float | None
    threshold_value: float | None
    triggered_at: datetime
    acknowledged_at: datetime | None
    acknowledged_by: str | None
    resolved_at: datetime | None
    resolved_by: str | None
    resolution_notes: str | None


class AlertResolveRequest(BaseModel):
    resolution_notes: str | None = None

