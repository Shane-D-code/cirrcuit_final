"""Leakage-aware repeated grouped validation for property regressors."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit


def evaluate_grouped_model(
    estimator: Any,
    X: pd.DataFrame,
    y: np.ndarray,
    groups: list[str],
    *,
    n_splits: int = 5,
    repeats: int = 3,
    random_state: int = 42,
) -> dict[str, Any]:
    """Evaluate repeated source-group holdouts against a train-mean baseline.

    Every split keeps groups intact. A model passes only when its MAE is below
    the mean baseline on every split and its average R² is positive.
    """
    if len(groups) != len(y) or len(X) != len(y):
        raise ValueError("X, y and groups must have the same number of rows")
    if len(set(groups)) < 5:
        raise ValueError("At least five independent groups are required")

    rows: list[dict[str, float]] = []
    group_array = np.asarray(groups)
    for repeat in range(repeats):
        splitter = GroupShuffleSplit(
            n_splits=n_splits,
            test_size=0.2,
            random_state=random_state + repeat,
        )
        for train_idx, test_idx in splitter.split(X, y, group_array):
            if set(group_array[train_idx]) & set(group_array[test_idx]):
                raise AssertionError("group leakage detected in cross-validation")
            fitted = clone(estimator)
            fitted.fit(X.iloc[train_idx], y[train_idx])
            prediction = fitted.predict(X.iloc[test_idx])
            actual = y[test_idx]
            baseline = np.full_like(actual, fill_value=float(y[train_idx].mean()))
            rows.append(
                {
                    "mae": float(mean_absolute_error(actual, prediction)),
                    "rmse": float(np.sqrt(mean_squared_error(actual, prediction))),
                    "r2": float(r2_score(actual, prediction))
                    if len(actual) > 1
                    else 0.0,
                    "baseline_mae": float(mean_absolute_error(actual, baseline)),
                }
            )

    average = {
        name: float(np.mean([row[name] for row in rows]))
        for name in ("mae", "rmse", "r2", "baseline_mae")
    }
    beat_count = sum(row["mae"] < row["baseline_mae"] for row in rows)
    average["cv_splits"] = len(rows)
    average["baseline_beat_count"] = beat_count
    average["baseline_beat_rate"] = beat_count / len(rows)
    average["average_r2"] = average["r2"]
    average["beats_baseline"] = beat_count == len(rows) and average["r2"] > 0
    return average
