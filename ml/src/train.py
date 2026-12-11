"""Model training and selection pipeline for CementIQ predictive maintenance."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    fbeta_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.src.feature_engineering import ALL_NUMERIC_FEATURES, BASE_CATEGORICAL_FEATURES
from ml.src.preprocessing import build_preprocessor, load_and_clean_dataset

MODEL_VERSION = "1.0.0"
DEFAULT_DATASET_PATH = ROOT_DIR / "ml" / "datasets" / "cement_predictive_maintenance.csv"
DEFAULT_MODEL_DIR = ROOT_DIR / "ml" / "models"


def _extract_feature_names(preprocessor: Pipeline) -> list[str]:
    col_transformer = preprocessor.named_steps["column_transformer"]
    cat_encoder = col_transformer.named_transformers_["cat"].named_steps["onehot"]
    cat_names = list(cat_encoder.get_feature_names_out(BASE_CATEGORICAL_FEATURES))
    return list(ALL_NUMERIC_FEATURES) + cat_names


def _extract_feature_importance(
    classifier: Any, feature_names: list[str]
) -> list[dict[str, float | str]]:
    if hasattr(classifier, "feature_importances_"):
        raw = np.asarray(classifier.feature_importances_, dtype=float)
    elif hasattr(classifier, "coef_"):
        raw = np.abs(np.asarray(classifier.coef_[0], dtype=float))
    else:
        raw = np.zeros(len(feature_names), dtype=float)

    total = float(raw.sum()) or 1.0
    normalized = raw / total
    items = [
        {"feature": name, "importance": round(float(val), 6)}
        for name, val in zip(feature_names, normalized)
    ]
    items.sort(key=lambda x: x["importance"], reverse=True)
    return items


def _evaluate_model(
    name: str,
    pipeline: Pipeline,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    false_negative_cost: int = 5,
    false_positive_cost: int = 1,
) -> dict[str, Any]:
    y_pred = pipeline.predict(X_test)
    y_prob = pipeline.predict_proba(X_test)[:, 1]
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])
    tn, fp, fn, tp = int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1])
    expected_cost = false_negative_cost * fn + false_positive_cost * fp

    return {
        "model_name": name,
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "f2_score": round(float(fbeta_score(y_test, y_pred, beta=2.0, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_test, y_prob)), 4),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
        "expected_cost": expected_cost,
        "cost_weights": {"false_negative": false_negative_cost, "false_positive": false_positive_cost},
    }


def train_and_save_models(
    dataset_path: Path = DEFAULT_DATASET_PATH,
    model_dir: Path = DEFAULT_MODEL_DIR,
    random_state: int = 42,
) -> dict[str, Any]:
    """Train Logistic Regression, Random Forest, XGBoost, and Isolation Forest."""
    model_dir.mkdir(parents=True, exist_ok=True)
    X, y = load_and_clean_dataset(dataset_path)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=random_state, stratify=y
    )

    neg_count = int((y_train == 0).sum())
    pos_count = max(1, int((y_train == 1).sum()))
    scale_pos_weight = float(neg_count / pos_count)

    candidates: dict[str, Any] = {
        "Logistic Regression": LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=random_state
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=220,
            max_depth=12,
            min_samples_leaf=3,
            class_weight="balanced_subsample",
            random_state=random_state,
            n_jobs=1,
        ),
        "XGBoost": XGBClassifier(
            n_estimators=220,
            max_depth=5,
            learning_rate=0.06,
            subsample=0.85,
            colsample_bytree=0.85,
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            random_state=random_state,
            n_jobs=1,
        ),
    }

    trained_pipelines: dict[str, Pipeline] = {}
    evaluations: list[dict[str, Any]] = []

    for model_name, estimator in candidates.items():
        preprocessor = build_preprocessor()
        pipe = Pipeline(steps=[("preprocessor", preprocessor), ("classifier", estimator)])
        pipe.fit(X_train, y_train)
        metrics = _evaluate_model(model_name, pipe, X_test, y_test)
        trained_pipelines[model_name] = pipe
        evaluations.append(metrics)

    # Select model prioritizing low missed-failure cost and high F2 / PR-AUC (not raw accuracy)
    selected_eval = min(
        evaluations,
        key=lambda m: (m["expected_cost"], -m["f2_score"], -m["pr_auc"]),
    )
    selected_name = selected_eval["model_name"]
    best_pipeline = trained_pipelines[selected_name]

    feature_names = _extract_feature_names(best_pipeline.named_steps["preprocessor"])
    feature_importances = _extract_feature_importance(
        best_pipeline.named_steps["classifier"], feature_names
    )

    # Train Isolation Forest on normal operating records for sensor anomaly detection
    X_normal = X_train[y_train == 0]
    anomaly_pipeline = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            (
                "detector",
                IsolationForest(
                    n_estimators=150,
                    contamination=0.04,
                    random_state=random_state,
                    n_jobs=1,
                ),
            ),
        ]
    )
    anomaly_pipeline.fit(X_normal)

    predictor_path = model_dir / "failure_predictor_pipeline.joblib"
    anomaly_path = model_dir / "anomaly_detector.joblib"
    metadata_path = model_dir / "model_metadata.json"

    joblib.dump(best_pipeline, predictor_path)
    joblib.dump(anomaly_pipeline, anomaly_path)

    metadata: dict[str, Any] = {
        "model_version": MODEL_VERSION,
        "selected_model": selected_name,
        "selection_criterion": (
            "Minimum cost-weighted error (5x false-negative penalty + 1x false-positive penalty), "
            "breaking ties by F2-score and PR-AUC rather than accuracy."
        ),
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_path": str(dataset_path.name),
        "dataset_summary": {
            "total_samples": int(len(X)),
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "failure_rate": round(float(y.mean()), 4),
            "positive_samples": int(y.sum()),
            "negative_samples": int((y == 0).sum()),
        },
        "feature_names": feature_names,
        "feature_importances": feature_importances,
        "model_comparisons": evaluations,
        "selected_metrics": selected_eval,
        "anomaly_detector": {
            "algorithm": "IsolationForest",
            "trained_on_normal_samples": int(len(X_normal)),
            "contamination": 0.04,
        },
        "disclaimer": (
            "Prototype ML model trained on synthetic educational data modeled after AI4I 2020 "
            "failure dynamics. Predictions indicate estimated risk levels, not guaranteed failure "
            "dates, and require industrial validation prior to operational deployment."
        ),
    }

    with metadata_path.open("w", encoding="utf-8") as fp:
        json.dump(metadata, fp, indent=2)

    return metadata


if __name__ == "__main__":
    result = train_and_save_models()
    print(f"Trained CementIQ ML v{result['model_version']} | Selected: {result['selected_model']}")
    for m in result["model_comparisons"]:
        print(
            f"  - {m['model_name']}: Acc={m['accuracy']}, Prec={m['precision']}, "
            f"Rec={m['recall']}, F1={m['f1_score']}, F2={m['f2_score']}, "
            f"ROC-AUC={m['roc_auc']}, PR-AUC={m['pr_auc']}, Cost={m['expected_cost']}"
        )
