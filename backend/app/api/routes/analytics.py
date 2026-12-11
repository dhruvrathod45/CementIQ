"""Energy, production, efficiency analytics, and CSV report export routes."""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.analytics import (
    EfficiencyAnalyticsOut,
    EnergyAnalyticsOut,
    ProductionAnalyticsOut,
)
from app.services.analytics_service import (
    generate_csv_report,
    get_efficiency_analytics,
    get_energy_analytics,
    get_production_analytics,
)

router = APIRouter(tags=["Analytics & Reports"])


@router.get("/analytics/energy", response_model=EnergyAnalyticsOut)
def energy_analytics(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    equipment_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict:
    """Return energy consumption, energy intensity, and estimated emissions analytics."""
    return get_energy_analytics(
        db=db, start_date=start_date, end_date=end_date, equipment_id=equipment_id
    )


@router.get("/analytics/production", response_model=ProductionAnalyticsOut)
def production_analytics(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    plant_section: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict:
    """Return daily, weekly, monthly, and plant-section production output metrics."""
    return get_production_analytics(
        db=db, start_date=start_date, end_date=end_date, plant_section=plant_section
    )


@router.get("/analytics/efficiency", response_model=EfficiencyAnalyticsOut)
def efficiency_analytics(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict:
    """Return energy efficiency comparisons (kWh/tonne) across equipment."""
    return get_efficiency_analytics(db=db, start_date=start_date, end_date=end_date)


@router.get("/reports/export")
def export_csv_report(
    report_type: Literal[
        "equipment",
        "sensors",
        "maintenance",
        "alerts",
        "energy",
        "production",
        "predictions",
    ] = Query(...),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    equipment_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> Response:
    """Export filtered operational datasets as downloadable CSV files."""
    csv_text, filename = generate_csv_report(
        db=db,
        report_type=report_type,
        start_date=start_date,
        end_date=end_date,
        equipment_id=equipment_id,
    )
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

