"""Backend ML inference service integrating the ml/ predictive maintenance package."""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

from app.core.config import get_settings

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.src.predict import FailurePredictor, RiskThresholds
from ml.src.train import DEFAULT_DATASET_PATH, train_and_save_models

logger = logging.getLogger("cementiq.ml")


class MLService:
    """Singleton service holding loaded ML predictive maintenance & anomaly models."""

    def __init__(self) -> None:
        self._predictor: FailurePredictor | None = None

    def _get_thresholds(self) -> RiskThresholds:
        settings = get_settings()
        return RiskThresholds(
            medium=settings.risk_threshold_medium,
            high=settings.risk_threshold_high,
            critical=settings.risk_threshold_critical,
        )

    def ensure_loaded(self) -> FailurePredictor:
        if self._predictor is not None:
            return self._predictor

        settings = get_settings()
        model_dir = settings.resolved_model_dir
        predictor_path = model_dir / "failure_predictor_pipeline.joblib"
        metadata_path = model_dir / "model_metadata.json"

        if not predictor_path.exists() or not metadata_path.exists():
            logger.warning(
                "ML model artifacts not found in %s. Running initial model training...",
                model_dir,
            )
            train_and_save_models(dataset_path=DEFAULT_DATASET_PATH, model_dir=model_dir)

        self._predictor = FailurePredictor(model_dir=model_dir, thresholds=self._get_thresholds())
        logger.info(
            "Loaded ML model v%s (%s)",
            self._predictor.model_version,
            self._predictor.metadata.get("selected_model"),
        )
        return self._predictor

    def reload(self) -> None:
        self._predictor = None
        self.ensure_loaded()

    def predict_one(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.ensure_loaded().predict_one(payload)

    def predict_batch(self, payloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return self.ensure_loaded().predict_batch(payloads)

    def get_metadata(self) -> dict[str, Any]:
        return self.ensure_loaded().metadata


ml_service = MLService()

