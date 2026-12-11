"""Dashboard overview and analytics API routes."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.analytics import DashboardAnalyticsOut, DashboardOverviewOut
from app.services.analytics_service import get_dashboard_analytics, get_dashboard_overview
from app.simulator.sensor_simulator import sensor_simulator

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview", response_model=DashboardOverviewOut)
def dashboard_overview(
    plant_section: str | None = Query(default=None),
    equipment_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict:
    """Return live KPI summary, active alerts, and high-risk equipment rankings."""
    return get_dashboard_overview(
        db=db,
        simulator_running=sensor_simulator.is_running,
        plant_section=plant_section,
        equipment_id=equipment_id,
    )


@router.get("/analytics", response_model=DashboardAnalyticsOut)
def dashboard_analytics(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    equipment_id: str | None = Query(default=None),
    plant_section: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict:
    """Return time-series and distribution chart datasets computed from stored records."""
    return get_dashboard_analytics(
        db=db,
        start_date=start_date,
        end_date=end_date,
        equipment_id=equipment_id,
        plant_section=plant_section,
    )

