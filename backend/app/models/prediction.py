"""Prediction history and ML model metadata ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utcnow


class Prediction(Base, TimestampMixin):
    """Persisted equipment failure prediction and feature attribution record."""

    __tablename__ = "predictions"
    __table_args__ = (
        Index("ix_predictions_eq_time", "equipment_id", "predicted_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    equipment_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True
    )
    failure_probability: Mapped[float] = mapped_column(Float, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    recommended_action: Mapped[str] = mapped_column(String(255), nullable=False)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    anomaly_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    input_features: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    top_factors: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    predicted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )

    equipment = relationship("Equipment", back_populates="predictions")


class ModelMetadata(Base, TimestampMixin):
    """Trained ML model registry and evaluation metrics snapshot."""

    __tablename__ = "model_metadata"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_version: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    selected_model: Mapped[str] = mapped_column(String(80), nullable=False)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    feature_names_json: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    feature_importances_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    dataset_summary_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

