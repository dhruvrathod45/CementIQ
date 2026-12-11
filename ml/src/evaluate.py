"""Offline evaluation and visualization script for CementIQ ML models."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import matplotlib
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import ConfusionMatrixDisplay, PrecisionRecallDisplay, RocCurveDisplay
from sklearn.model_selection import train_test_split

matplotlib.use("Agg")

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.src.preprocessing import load_and_clean_dataset
from ml.src.train import DEFAULT_DATASET_PATH, DEFAULT_MODEL_DIR


def generate_evaluation_reports(
    dataset_path: Path = DEFAULT_DATASET_PATH,
    model_dir: Path = DEFAULT_MODEL_DIR,
) -> list[Path]:
    """Generate ROC, Precision-Recall, Confusion Matrix, and Feature Importance charts."""
    metadata_path = model_dir / "model_metadata.json"
    predictor_path = model_dir / "failure_predictor_pipeline.joblib"
    if not metadata_path.exists() or not predictor_path.exists():
        raise FileNotFoundError("Model artifacts not found. Run ml/src/train.py first.")

    with metadata_path.open("r", encoding="utf-8") as fp:
        metadata = json.load(fp)
    pipeline = joblib.load(predictor_path)

    X, y = load_and_clean_dataset(dataset_path)
    _, X_test, _, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    generated_files: list[Path] = []

    # 1. Confusion matrix
    fig, ax = plt.subplots(figsize=(6, 5))
    ConfusionMatrixDisplay.from_estimator(
        pipeline, X_test, y_test, display_labels=["Normal", "Failure"], cmap="Blues", ax=ax
    )
    ax.set_title(f"Confusion Matrix — {metadata['selected_model']}")
    cm_path = model_dir / "confusion_matrix.png"
    fig.tight_layout()
    fig.savefig(cm_path, dpi=150)
    plt.close(fig)
    generated_files.append(cm_path)

    # 2. ROC & Precision-Recall curves
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    RocCurveDisplay.from_estimator(pipeline, X_test, y_test, ax=axes[0], name=metadata["selected_model"])
    axes[0].set_title("ROC Curve")
    PrecisionRecallDisplay.from_estimator(
        pipeline, X_test, y_test, ax=axes[1], name=metadata["selected_model"]
    )
    axes[1].set_title("Precision-Recall Curve")
    curves_path = model_dir / "roc_pr_curves.png"
    fig.tight_layout()
    fig.savefig(curves_path, dpi=150)
    plt.close(fig)
    generated_files.append(curves_path)

    # 3. Top 12 feature importances
    top_features = metadata["feature_importances"][:12]
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.barplot(
        x=[f["importance"] for f in top_features],
        y=[f["feature"] for f in top_features],
        color="#d4a84f",
        ax=ax,
    )
    ax.set_title(f"Top Feature Importances — {metadata['selected_model']}")
    ax.set_xlabel("Normalized Importance")
    fi_path = model_dir / "feature_importance.png"
    fig.tight_layout()
    fig.savefig(fi_path, dpi=150)
    plt.close(fig)
    generated_files.append(fi_path)

    return generated_files


if __name__ == "__main__":
    paths = generate_evaluation_reports()
    print("Generated offline evaluation artifacts:")
    for p in paths:
        print(f"  - {p}")

