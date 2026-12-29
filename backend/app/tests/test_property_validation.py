"""Cross-validation acceptance gates for property models."""

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression

from app.modules.ml_intelligence.services.property_validation import (
    evaluate_grouped_model,
)


def test_grouped_cv_accepts_signal_that_beats_baseline_consistently() -> None:
    x = np.linspace(-20, 20, 80)
    X = pd.DataFrame({"signal": x})
    y = 3 * x + 7
    groups = [f"paper-{i}" for i in range(len(x))]

    result = evaluate_grouped_model(
        LinearRegression(), X, y, groups, n_splits=5, repeats=3
    )

    assert result["beats_baseline"] is True
    assert result["baseline_beat_count"] == 15
    assert result["average_r2"] > 0


def test_grouped_cv_rejects_mean_estimator() -> None:
    x = np.linspace(-20, 20, 80)
    X = pd.DataFrame({"noise": np.sin(x)})
    y = x
    groups = [f"paper-{i}" for i in range(len(x))]

    result = evaluate_grouped_model(
        DummyRegressor(strategy="mean"), X, y, groups, n_splits=5, repeats=3
    )

    assert result["baseline_beat_count"] == 0
    assert result["average_r2"] < 0
    assert result["beats_baseline"] is False


def test_grouped_cv_rejects_group_overlap_and_too_few_groups() -> None:
    X = pd.DataFrame({"x": np.arange(8, dtype=float)})
    y = np.arange(8, dtype=float)

    try:
        evaluate_grouped_model(LinearRegression(), X, y, ["paper"] * 8)
    except ValueError as exc:
        assert "five independent groups" in str(exc)
    else:
        raise AssertionError("validation accepted fewer than five independent groups")
