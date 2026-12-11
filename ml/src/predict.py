"""Inference wrapper for CementIQ predictive maintenance and anomaly detection."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml.src.feature_engineering import BASE_CATEGORICAL_FEATURES, BASE_NUMERIC_FEATURES


@dataclass(frozen=True)
class RiskThresholds:
    medium: float = 0.30
    high: float = 0.60
    critical: float = 0.80


def classify_risk(probability: float, thresholds: RiskThresholds | None = None) -> tuple[str, str]:
    """Map failure probability to risk level and recommended maintenance action."""
    t = thresholds or RiskThresholds()
    if probability >= t.critical:
        return "CRITICAL", "Immediate inspection & load reduction recommended"
    if probability >= t.high:
        return "HIGH", "Schedule maintenance inspection"
    if probability >= t.medium:
        return "MEDIUM", "Monitor sensor trend closely and inspect at next shift"
    return "LOW", "Continue normal operation"


class FailurePredictor:
    """Thread-safe prediction & anomaly scoring wrapper around saved ML pipelines."""

    def __init__(self, model_dir: Path, thresholds: RiskThresholds | None = None) -> None:
        self.model_dir = Path(model_dir)
        self.thresholds = thresholds or RiskThresholds()
        self._pipeline = None
        self._anomaly_detector = None
        self._metadata: dict[str, Any] = {}
        self.load()

    def load(self) -> None:
        predictor_path = self.model_dir / "failure_predictor_pipeline.joblib"
        anomaly_path = self.model_dir / "anomaly_detector.joblib"
        metadata_path = self.model_dir / "model_metadata.json"

        if not predictor_path.exists() or not metadata_path.exists():
            raise FileNotFoundError(
                f"Trained ML artifacts missing in {self.model_dir}. Run scripts/train_model.py first."
            )

        self._pipeline = joblib.load(predictor_path)
        self._anomaly_detector = joblib.load(anomaly_path) if anomaly_path.exists() else None
        with metadata_path.open("r", encoding="utf-8") as fp:
            self._metadata = json.load(fp)

    @property
    def metadata(self) -> dict[str, Any]:
        return self._metadata

    @property
    def model_version(self) -> str:
        return str(self._metadata.get("model_version", "1.0.0"))

    def _to_dataframe(self, records: list[dict[str, Any]]) -> pd.DataFrame:
        cols = BASE_NUMERIC_FEATURES + BASE_CATEGORICAL_FEATURES
        return pd.DataFrame([{c: r[c] for c in cols} for r in records])

    def _explain_row(self, df_row: pd.DataFrame) -> list[dict[str, float | str]]:
        """Compute per-feature local contribution scores using standardized deviation * importance."""
        assert self._pipeline is not None
        preprocessor = self._pipeline.named_steps["preprocessor"]
        transformed = preprocessor.transform(df_row)[0]
        feature_names = self._metadata.get("feature_names", [])
        imp_map = {
            item["feature"]: float(item["importance"])
            for item in self._metadata.get("feature_importances", [])
        }
        contributions = []
        for idx, name in enumerate(feature_names):
            if name.startswith("equipment_type_"):
                continue
            z_val = float(transformed[idx]) if idx < len(transformed) else 0.0
            imp = imp_map.get(name, 0.0)
            score = abs(z_val) * imp
            contributions.append(
                {
                    "feature": name,
                    "z_score": round(z_val, 3),
                    "importance": round(imp, 4),
                    "contribution": round(score, 4),
                }
            )
        contributions.sort(key=lambda x: x["contribution"], reverse=True)
        return contributions[:5]

    def predict_one(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Predict failure probability, risk level, anomaly score, and explanation."""
        assert self._pipeline is not None
        df = self._to_dataframe([payload])
        prob = float(self._pipeline.predict_proba(df)[0, 1])
        prob = float(np.clip(prob, 0.0, 1.0))
        risk_level, action = classify_risk(prob, self.thresholds)

        is_anomaly = False
        anomaly_score = 0.0
        if self._anomaly_detector is not None:
            pred = int(self._anomaly_detector.predict(df)[0])
            raw_score = float(self._anomaly_detector.decision_function(df)[0])
            is_anomaly = pred == -1
            anomaly_score = round(raw_score, 4)

        return {
            "equipment_id": payload.get("equipment_id", ""),
            "failure_probability": round(prob, 4),
            "risk_level": risk_level,
            "recommended_action": action,
            "model_version": self.model_version,
            "is_anomaly": is_anomaly,
            "anomaly_score": anomaly_score,
            "top_factors": self._explain_row(df),
            "prototype_notice": self._metadata.get(
                "disclaimer",
                "Prototype ML risk estimate; requires industrial validation before operational use.",
            ),
        }

    def predict_batch(self, payloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Run vectorized batch prediction across multiple equipment records."""
        assert self._pipeline is not None
        if not payloads:
            return []
        df = self._to_dataframe(payloads)
        probs = np.clip(self._pipeline.predict_proba(df)[:, 1], 0.0, 1.0)
        anomaly_preds = (
            self._anomaly_detector.predict(df) if self._anomaly_detector is not None else [1] * len(df)
        )
        anomaly_scores = (
            self._anomaly_detector.decision_function(df)
            if self._anomaly_detector is not None
            else [0.0] * len(df)
        )

        results: list[dict[str, Any]] = []
        for idx, payload in enumerate(payloads):
            prob = float(probs[idx])
            risk_level, action = classify_risk(prob, self.thresholds)
            results.append(
                {
                    "equipment_id": payload.get("equipment_id", ""),
                    "failure_probability": round(prob, 4),
                    "risk_level": risk_level,
                    "recommended_action": action,
                    "model_version": self.model_version,
                    "is_anomaly": int(anomaly_preds[idx]) == -1,
                    "anomaly_score": round(float(anomaly_scores[idx]), 4),
                    "top_factors": self._explain_row(df.iloc[[idx]]),
                }
            )
        return results

