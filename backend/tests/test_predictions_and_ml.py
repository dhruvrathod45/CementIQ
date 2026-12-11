"""ML preprocessing, training, serialization, and prediction API tests."""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from ml.src.feature_engineering import CementFeatureEngineer
from ml.src.predict import FailurePredictor, classify_risk
from ml.src.preprocessing import generate_synthetic_dataset
from ml.src.train import train_and_save_models


def test_ml_preprocessing_and_feature_engineering() -> None:
    df = generate_synthetic_dataset(n_samples=120, random_state=7)
    assert len(df) == 120
    assert set(["air_temperature", "process_temperature", "vibration", "equipment_type", "failure"]).issubset(
        df.columns
    )

    eng = CementFeatureEngineer()
    transformed = eng.fit_transform(df.drop(columns=["failure"]))
    assert "temp_delta" in transformed.columns
    assert "mechanical_power_kw" in transformed.columns
    assert "vibration_torque_stress" in transformed.columns
    assert not np.isinf(transformed["mechanical_power_kw"]).any()


def test_ml_training_serialization_and_prediction(tmp_path: Path) -> None:
    dataset_path = tmp_path / "synthetic_test.csv"
    model_dir = tmp_path / "models"
    generate_synthetic_dataset(n_samples=400, random_state=123, output_path=dataset_path)
    meta = train_and_save_models(dataset_path=dataset_path, model_dir=model_dir, random_state=123)

    assert (model_dir / "failure_predictor_pipeline.joblib").exists()
    assert (model_dir / "anomaly_detector.joblib").exists()
    assert (model_dir / "model_metadata.json").exists()
    assert len(meta["model_comparisons"]) == 3

    loaded_pipe = joblib.load(model_dir / "failure_predictor_pipeline.joblib")
    assert loaded_pipe is not None

    predictor = FailurePredictor(model_dir=model_dir)
    out = predictor.predict_one(
        {
            "equipment_id": "EQ-001",
            "air_temperature": 307.0,
            "process_temperature": 329.0,
            "rotational_speed": 1310.0,
            "torque": 66.0,
            "tool_wear": 215.0,
            "vibration": 5.9,
            "operating_hours": 8500.0,
            "power_consumption": 690.0,
            "equipment_type": "Rotary Kiln",
        }
    )
    assert 0.0 <= out["failure_probability"] <= 1.0
    assert out["risk_level"] in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
    assert len(out["top_factors"]) > 0


def test_classify_risk_thresholds() -> None:
    assert classify_risk(0.15)[0] == "LOW"
    assert classify_risk(0.45)[0] == "MEDIUM"
    assert classify_risk(0.65)[0] == "HIGH"
    assert classify_risk(0.88)[0] == "CRITICAL"


def test_prediction_endpoints(client: TestClient, engineer_headers: dict[str, str]) -> None:
    single = client.post(
        "/api/v1/predictions/predict",
        headers=engineer_headers,
        json={
            "equipment_id": "EQ-006",
            "air_temperature": 307.5,
            "process_temperature": 330.0,
            "rotational_speed": 1300.0,
            "torque": 68.0,
            "tool_wear": 220.0,
            "vibration": 5.8,
            "operating_hours": 8650.0,
            "power_consumption": 420.0,
        },
    )
    assert single.status_code == 200
    body = single.json()
    assert body["equipment_id"] == "EQ-006"
    assert 0.0 <= body["failure_probability"] <= 1.0
    assert body["risk_level"] in ("LOW", "MEDIUM", "HIGH", "CRITICAL")

    batch = client.post("/api/v1/predictions/batch", headers=engineer_headers, json={})
    assert batch.status_code == 200
    assert len(batch.json()) >= 8

    history = client.get("/api/v1/predictions/history", headers=engineer_headers)
    assert history.status_code == 200
    assert history.json()["total"] >= 1

    metrics = client.get("/api/v1/predictions/model-metrics", headers=engineer_headers)
    assert metrics.status_code == 200
    assert metrics.json()["selected_model"] in ("Logistic Regression", "Random Forest", "XGBoost")

