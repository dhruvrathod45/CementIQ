"""Regenerate synthetic ML training dataset and optional offline demo JSON snapshots."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.src.preprocessing import generate_synthetic_dataset  # noqa: E402


def main() -> None:
    out_path = ROOT_DIR / "ml" / "datasets" / "cement_predictive_maintenance.csv"
    df = generate_synthetic_dataset(n_samples=10000, random_state=42, output_path=out_path)
    print(
        f"Generated synthetic dataset at {out_path} "
        f"(rows={len(df)}, failure_rate={df['failure'].mean():.4f})"
    )


if __name__ == "__main__":
    main()

