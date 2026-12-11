"""Predictive maintenance ML inference and model metrics API routes."""

from __future__ import annotations

import math
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_permissions
from app.db.session import get_db
from app.ml.service import ml_service
from app.models.equipment import Equipment
from app.models.prediction import Prediction
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.prediction import (
    ModelMetricsOut,
    PredictBatchRequest,
    PredictionHistoryOut,
    PredictionOut,
    PredictRequest,
)
from app.services.equipment_service import get_equipment_or_404

router = APIRouter(prefix="/predictions", tags=["Predictions"])


def _build_feature_payload(eq: Equipment, req: PredictRequest | None = None) -> dict:
    proc_k = round(eq.temperature + 273.15, 2) if eq.temperature < 200 else eq.temperature
    return {
        "equipment_id": eq.id,
        "air_temperature": req.air_temperature if req and req.air_temperature is not None else eq.air_temperature,
        "process_temperature": req.process_temperature if req and req.process_temperature is not None else proc_k,
        "rotational_speed": req.rotational_speed if req and req.rotational_speed is not None else eq.rpm,
        "torque": req.torque if req and req.torque is not None else eq.torque,
        "tool_wear": req.tool_wear if req and req.tool_wear is not None else eq.tool_wear,
        "vibration": req.vibration if req and req.vibration is not None else eq.vibration,
        "operating_hours": req.operating_hours if req and req.operating_hours is not None else eq.operating_hours,
        "power_consumption": req.power_consumption if req and req.power_consumption is not None else eq.power_consumption,
        "equipment_type": req.equipment_type if req and req.equipment_type is not None else eq.equipment_type,
    }


@router.post("/predict", response_model=PredictionOut)
def predict_single(
    payload: PredictRequest,
    db: Session = Depends(get_db),
    _user: User = Depends(require_permissions("predictions:run")),
) -> PredictionOut:
    """Run predictive maintenance failure risk inference for a single equipment asset."""
    eq = get_equipment_or_404(db, payload.equipment_id)
    features = _build_feature_payload(eq, payload)
    result = ml_service.predict_one(features)

    now = datetime.now(timezone.utc)
    record = Prediction(
        equipment_id=eq.id,
        failure_probability=result["failure_probability"],
        risk_level=result["risk_level"],
        recommended_action=result["recommended_action"],
        model_version=result["model_version"],
        is_anomaly=result["is_anomaly"],
        anomaly_score=result["anomaly_score"],
        input_features=features,
        top_factors=result["top_factors"],
        predicted_at=now,
    )
    eq.current_failure_risk = result["failure_probability"]
    eq.health_score = round(max(5.0, min(100.0, (1.0 - result["failure_probability"]) * 100.0)), 1)
    db.add(record)
    db.add(eq)
    db.commit()

    return PredictionOut(
        equipment_name=eq.name,
        **result,
    )


@router.post("/batch", response_model=list[PredictionOut])
def predict_batch(
    payload: PredictBatchRequest,
    db: Session = Depends(get_db),
    _user: User = Depends(require_permissions("predictions:run")),
) -> list[PredictionOut]:
    """Run batch predictive maintenance scoring across selected or all equipment assets."""
    stmt = select(Equipment).order_by(Equipment.id.asc())
    if payload.equipment_ids:
        stmt = stmt.where(Equipment.id.in_(payload.equipment_ids))
    equipments = list(db.execute(stmt).scalars().all())
    if not equipments:
        return []

    inputs = [_build_feature_payload(eq) for eq in equipments]
    results = ml_service.predict_batch(inputs)
    now = datetime.now(timezone.utc)
    disclaimer = ml_service.get_metadata().get(
        "disclaimer",
        "Prototype ML estimate; requires industrial validation before operational deployment.",
    )

    response_items: list[PredictionOut] = []
    for eq, features, res in zip(equipments, inputs, results):
        record = Prediction(
            equipment_id=eq.id,
            failure_probability=res["failure_probability"],
            risk_level=res["risk_level"],
            recommended_action=res["recommended_action"],
            model_version=res["model_version"],
            is_anomaly=res["is_anomaly"],
            anomaly_score=res["anomaly_score"],
            input_features=features,
            top_factors=res["top_factors"],
            predicted_at=now,
        )
        eq.current_failure_risk = res["failure_probability"]
        eq.health_score = round(max(5.0, min(100.0, (1.0 - res["failure_probability"]) * 100.0)), 1)
        db.add(record)
        db.add(eq)
        response_items.append(
            PredictionOut(
                equipment_name=eq.name,
                prototype_notice=disclaimer,
                **res,
            )
        )

    db.commit()
    response_items.sort(key=lambda r: r.failure_probability, reverse=True)
    return response_items


@router.get("/history", response_model=PaginatedResponse[PredictionHistoryOut])
def prediction_history(
    equipment_id: str | None = Query(default=None),
    risk_level: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict:
    """Return paginated historical failure risk predictions."""
    stmt = select(Prediction)
    count_stmt = select(func.count(Prediction.id))

    if equipment_id:
        stmt = stmt.where(Prediction.equipment_id == equipment_id)
        count_stmt = count_stmt.where(Prediction.equipment_id == equipment_id)
    if risk_level:
        stmt = stmt.where(Prediction.risk_level == risk_level)
        count_stmt = count_stmt.where(Prediction.risk_level == risk_level)

    total = int(db.execute(count_stmt).scalar_one())
    items = (
        db.execute(
            stmt.order_by(desc(Prediction.predicted_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.get("/model-metrics", response_model=ModelMetricsOut)
def model_metrics(_user: User = Depends(get_current_user)) -> dict:
    """Return actual measured training/evaluation metrics and feature importances."""
    return ml_service.get_metadata()

