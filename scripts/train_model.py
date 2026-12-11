"""CLI entry point to train CementIQ predictive maintenance & anomaly models."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.src.evaluate import generate_evaluation_reports
from ml.src.train import DEFAULT_DATASET_PATH, DEFAULT_MODEL_DIR, train_and_save_models


def main() -> None:
    metadata = train_and_save_models(
        dataset_path=DEFAULT_DATASET_PATH,
        model_dir=DEFAULT_MODEL_DIR,
    )
    plots = generate_evaluation_reports(
        dataset_path=DEFAULT_DATASET_PATH,
        model_dir=DEFAULT_MODEL_DIR,
    )
    print(f"CementIQ ML v{metadata['model_version']} training complete.")
    print(f"Selected model: {metadata['selected_model']}")
    print("Evaluation metrics (test set):")
    for m in metadata["model_comparisons"]:
        print(
            f"  {m['model_name']}: Accuracy={m['accuracy']} | Precision={m['precision']} | "
            f"Recall={m['recall']} | F1={m['f1_score']} | F2={m['f2_score']} | "
            f"ROC-AUC={m['roc_auc']} | PR-AUC={m['pr_auc']} | ExpectedCost={m['expected_cost']}"
        )
    print("Generated plots:", ", ".join(p.name for p in plots))


if __name__ == "__main__":
    main()

