"""Feature engineering utilities for CementIQ predictive maintenance."""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

BASE_NUMERIC_FEATURES: list[str] = [
    "air_temperature",
    "process_temperature",
    "rotational_speed",
    "torque",
    "tool_wear",
    "vibration",
    "operating_hours",
    "power_consumption",
]

BASE_CATEGORICAL_FEATURES: list[str] = ["equipment_type"]

ENGINEERED_NUMERIC_FEATURES: list[str] = [
    "temp_delta",
    "mechanical_power_kw",
    "power_load_ratio",
    "wear_hours_index",
    "vibration_torque_stress",
]

ALL_NUMERIC_FEATURES: list[str] = BASE_NUMERIC_FEATURES + ENGINEERED_NUMERIC_FEATURES


class CementFeatureEngineer(BaseEstimator, TransformerMixin):
    """Add physics-informed industrial features for cement plant machinery."""

    def fit(self, X: pd.DataFrame, y: Iterable[int] | None = None) -> "CementFeatureEngineer":
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        df = X.copy()
        for col in BASE_NUMERIC_FEATURES:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        df["temp_delta"] = df["process_temperature"] - df["air_temperature"]
        df["mechanical_power_kw"] = (
            df["torque"] * df["rotational_speed"] * (2.0 * math.pi / 60.0)
        ) / 1000.0
        df["power_load_ratio"] = df["power_consumption"] / (
            np.maximum(df["mechanical_power_kw"], 0.0) + 1.0
        )
        df["wear_hours_index"] = df["tool_wear"] * np.log1p(
            np.maximum(df["operating_hours"], 0.0)
        )
        df["vibration_torque_stress"] = df["vibration"] * df["torque"]
        return df


def validate_required_columns(df: pd.DataFrame) -> None:
    """Validate that required raw sensor columns are present."""
    required = set(BASE_NUMERIC_FEATURES + BASE_CATEGORICAL_FEATURES)
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"Missing required input columns: {missing}")

