# CementIQ Machine Learning Pipeline

## Overview

The `ml/` package provides the predictive maintenance and sensor anomaly detection pipeline for CementIQ:

- **Dataset**: Documented synthetic industrial cement-plant dataset (`ml/datasets/cement_predictive_maintenance.csv`, 10,000 rows) modeled after the physical failure modes of the **UCI AI4I 2020 Predictive Maintenance Dataset** (heat dissipation, power overload, overstrain, tool wear) and extended with cement machinery operating profiles (`vibration`, `operating_hours`, `power_consumption`, and 8 equipment categories).
- **Algorithms Compared**:
  1. Logistic Regression (`class_weight="balanced"`)
  2. Random Forest (`class_weight="balanced_subsample"`)
  3. XGBoost (`scale_pos_weight` calibrated to training imbalance)
- **Model Selection Policy**: Models are selected by **minimum expected maintenance cost** (`5 * FN + 1 * FP`, penalizing missed failures 5x more heavily than false alarms) with F2-score and PR-AUC tie-breaking, rather than raw accuracy.
- **Anomaly Detection**: `IsolationForest` trained exclusively on normal (`failure == 0`) samples to flag unusual multi-sensor readings during live monitoring.

## Commands

Train models and save artifacts to `ml/models/`:

```bash
python scripts/train_model.py
```

Generate offline evaluation plots (`confusion_matrix.png`, `roc_pr_curves.png`, `feature_importance.png`):

```bash
python ml/src/evaluate.py
```

## Prototype Disclaimer

All models are trained on synthetic educational data. Predicted probabilities indicate relative risk levels for demonstration purposes, **not** guaranteed failure dates, and require rigorous industrial calibration and validation before operational deployment.

