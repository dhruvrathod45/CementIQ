"""Data generation, loading, cleaning, and preprocessing for CementIQ ML."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.src.feature_engineering import (
    ALL_NUMERIC_FEATURES,
    BASE_CATEGORICAL_FEATURES,
    BASE_NUMERIC_FEATURES,
    CementFeatureEngineer,
    validate_required_columns,
)

EQUIPMENT_TYPES: tuple[str, ...] = (
    "Rotary Kiln",
    "Cement Ball Mill",
    "Raw Mill",
    "Clinker Cooler",
    "Conveyor Belt",
    "Industrial Motors",
    "Separator",
    "Grinding System",
)

# Equipment-specific nominal operating baselines (synthetic educational profiles)
EQUIPMENT_PROFILES: dict[str, dict[str, tuple[float, float]]] = {
    "Rotary Kiln": {
        "air_temp": (305.0, 4.0),
        "proc_delta": (22.0, 3.0),
        "rpm": (1380.0, 90.0),
        "torque": (54.0, 10.0),
        "wear": (125.0, 58.0),
        "vibration": (3.2, 0.9),
        "hours": (4800.0, 1800.0),
        "power": (620.0, 85.0),
    },
    "Cement Ball Mill": {
        "air_temp": (301.0, 3.0),
        "proc_delta": (14.5, 2.2),
        "rpm": (1480.0, 110.0),
        "torque": (48.0, 9.5),
        "wear": (118.0, 62.0),
        "vibration": (3.0, 0.85),
        "hours": (4200.0, 1600.0),
        "power": (540.0, 75.0),
    },
    "Raw Mill": {
        "air_temp": (300.0, 2.8),
        "proc_delta": (13.0, 2.0),
        "rpm": (1510.0, 105.0),
        "torque": (44.0, 8.5),
        "wear": (110.0, 55.0),
        "vibration": (2.7, 0.8),
        "hours": (3900.0, 1500.0),
        "power": (460.0, 65.0),
    },
    "Clinker Cooler": {
        "air_temp": (304.0, 3.5),
        "proc_delta": (18.0, 2.8),
        "rpm": (1420.0, 95.0),
        "torque": (39.0, 8.0),
        "wear": (95.0, 50.0),
        "vibration": (2.5, 0.75),
        "hours": (4500.0, 1700.0),
        "power": (310.0, 45.0),
    },
    "Conveyor Belt": {
        "air_temp": (298.0, 2.5),
        "proc_delta": (9.5, 1.5),
        "rpm": (1620.0, 120.0),
        "torque": (32.0, 7.0),
        "wear": (90.0, 52.0),
        "vibration": (2.1, 0.7),
        "hours": (5100.0, 2000.0),
        "power": (145.0, 28.0),
    },
    "Industrial Motors": {
        "air_temp": (299.5, 2.6),
        "proc_delta": (11.5, 1.8),
        "rpm": (1560.0, 115.0),
        "torque": (41.0, 8.8),
        "wear": (102.0, 55.0),
        "vibration": (2.4, 0.8),
        "hours": (4300.0, 1650.0),
        "power": (280.0, 48.0),
    },
    "Separator": {
        "air_temp": (299.0, 2.4),
        "proc_delta": (10.5, 1.6),
        "rpm": (1650.0, 125.0),
        "torque": (35.0, 7.5),
        "wear": (88.0, 48.0),
        "vibration": (2.3, 0.75),
        "hours": (3700.0, 1400.0),
        "power": (210.0, 35.0),
    },
    "Grinding System": {
        "air_temp": (302.0, 3.0),
        "proc_delta": (15.0, 2.3),
        "rpm": (1460.0, 100.0),
        "torque": (50.0, 10.2),
        "wear": (122.0, 60.0),
        "vibration": (3.1, 0.9),
        "hours": (4400.0, 1750.0),
        "power": (510.0, 70.0),
    },
}


def generate_synthetic_dataset(
    n_samples: int = 10000,
    random_state: int = 42,
    output_path: Path | None = None,
) -> pd.DataFrame:
    """Generate a documented synthetic industrial predictive maintenance dataset.

    Inspired by the AI4I 2020 Predictive Maintenance physical failure modes
    (heat dissipation, power overload, tool wear, overstrain) extended with
    cement-plant equipment profiles, vibration, operating hours, and power draw.
    """
    rng = np.random.default_rng(random_state)
    eq_types = rng.choice(EQUIPMENT_TYPES, size=n_samples)

    records: list[dict[str, float | str | int]] = []
    for eq in eq_types:
        prof = EQUIPMENT_PROFILES[str(eq)]
        air_temp = float(rng.normal(*prof["air_temp"]))
        proc_temp = air_temp + float(np.clip(rng.normal(*prof["proc_delta"]), 4.0, 35.0))
        rpm = float(np.clip(rng.normal(*prof["rpm"]), 900.0, 2400.0))
        torque = float(np.clip(rng.normal(*prof["torque"]), 10.0, 95.0))
        wear = float(np.clip(rng.normal(*prof["wear"]), 0.0, 260.0))
        hours = float(np.clip(rng.normal(*prof["hours"]), 100.0, 12000.0))

        # Coupled vibration & electrical power draw
        vibration = float(
            np.clip(
                rng.normal(*prof["vibration"])
                + 0.008 * max(wear - 130.0, 0.0)
                + 0.025 * max(torque - 55.0, 0.0),
                0.3,
                14.0,
            )
        )
        mech_kw = (torque * rpm * (2.0 * np.pi / 60.0)) / 1000.0
        power = float(
            np.clip(
                rng.normal(*prof["power"]) + 12.0 * (mech_kw - 7.5) + 8.0 * max(vibration - 3.5, 0.0),
                40.0,
                1100.0,
            )
        )

        # Realistic physical failure logit combining thermal, mechanical, wear & vibration modes
        temp_diff = proc_temp - air_temp
        heat_stress = max(0.0, (air_temp - 304.0) * 0.45 + max(0.0, 11.0 - temp_diff) * 0.5)
        overstrain = max(0.0, (torque * wear) / 1000.0 - 9.5) * 0.9
        vibration_fault = max(0.0, vibration - 4.4) * 1.45
        power_overload = max(0.0, (power - prof["power"][0] - 1.8 * prof["power"][1]) / 35.0)
        wear_end_of_life = max(0.0, (wear - 195.0) / 18.0)

        failure_logit = (
            -5.2
            + heat_stress
            + overstrain
            + vibration_fault
            + power_overload
            + wear_end_of_life
            + 0.00018 * max(hours - 6000.0, 0.0)
            + float(rng.normal(0.0, 0.45))
        )
        failure_prob = 1.0 / (1.0 + np.exp(-failure_logit))
        failure = int(rng.random() < failure_prob)

        records.append(
            {
                "air_temperature": round(air_temp, 2),
                "process_temperature": round(proc_temp, 2),
                "rotational_speed": round(rpm, 1),
                "torque": round(torque, 2),
                "tool_wear": round(wear, 1),
                "vibration": round(vibration, 3),
                "operating_hours": round(hours, 1),
                "power_consumption": round(power, 2),
                "equipment_type": str(eq),
                "failure": failure,
            }
        )

    df = pd.DataFrame(records)
    # Inject ~0.5% realistic missing values so preprocessing imputation is genuinely exercised
    n_missing = max(1, int(0.005 * len(df)))
    for col in ("vibration", "torque", "air_temperature"):
        miss_idx = rng.choice(df.index, size=n_missing, replace=False)
        df.loc[miss_idx, col] = np.nan

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)

    return df


def load_and_clean_dataset(dataset_path: Path) -> Tuple[pd.DataFrame, pd.Series]:
    """Load dataset CSV (generating synthetic data if missing) and clean invalid rows."""
    if not dataset_path.exists():
        df = generate_synthetic_dataset(output_path=dataset_path)
    else:
        df = pd.read_csv(dataset_path)

    validate_required_columns(df)
    if "failure" not in df.columns:
        raise ValueError("Target column 'failure' not found in dataset.")

    # Clean duplicates and enforce physical bounds
    df = df.drop_duplicates().copy()
    df = df[df["failure"].isin([0, 1])].copy()
    df["rotational_speed"] = pd.to_numeric(df["rotational_speed"], errors="coerce").clip(lower=0.0)
    df["operating_hours"] = pd.to_numeric(df["operating_hours"], errors="coerce").clip(lower=0.0)
    df["vibration"] = pd.to_numeric(df["vibration"], errors="coerce").clip(lower=0.0)
    df["power_consumption"] = pd.to_numeric(df["power_consumption"], errors="coerce").clip(lower=0.0)

    X = df[BASE_NUMERIC_FEATURES + BASE_CATEGORICAL_FEATURES].copy()
    y = df["failure"].astype(int).copy()
    return X, y


def build_preprocessor() -> Pipeline:
    """Create feature engineering + column preprocessing sklearn Pipeline."""
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    column_transformer = ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, ALL_NUMERIC_FEATURES),
            ("cat", categorical_transformer, BASE_CATEGORICAL_FEATURES),
        ],
        remainder="drop",
    )

    return Pipeline(
        steps=[
            ("feature_engineer", CementFeatureEngineer()),
            ("column_transformer", column_transformer),
        ]
    )

