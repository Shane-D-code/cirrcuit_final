"""Offline ML pipeline validation using synthetic, deterministic datasets.

IMPORTANT: This script validates the *implemented ML code paths* on synthetic
data only. It is NOT evidence of real-world model performance, which requires
sufficient operational data. Outputs JSON metrics to stdout (or --output).

Run: backend/.venv/bin/python backend/scripts/validate_ml.py
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import numpy as np

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import train_test_split

from app.modules.ml_intelligence.services.anomaly_detection_service import (
    AnomalyDetectionService,
)
from app.modules.ml_intelligence.services.forecasting_service import (
    ForecastingService,
)
from app.modules.ml_intelligence.services.predictive_matching_service import (
    PredictiveMatchingService,
)
from app.modules.ml_intelligence.services.property_prediction_service import (
    PropertyPredictionService,
)


class _Result:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return list(self._rows)


class _FakeSession:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self, _stmt):
        return _Result(self._rows)


def validate_forecasting() -> dict:
    rng = np.random.default_rng(42)
    start = datetime(2025, 1, 1, tzinfo=UTC)
    rows = []
    for day in range(120):
        seasonal = 20 * np.sin(2 * np.pi * day / 7)
        trend = 0.15 * day
        noise = rng.normal(0, 2.0)
        qty = max(1.0, 100 + seasonal + trend + noise)
        rows.append(
            SimpleNamespace(
                created_at=start + timedelta(days=day), available_quantity=qty
            )
        )
    org_id = uuid4()
    svc = ForecastingService(_FakeSession(rows), dataset_service=None)
    out = {}
    for model_type in ("naive", "linear_trend", "seasonal_naive"):
        res = svc.forecast_supply_demand(
            organisation_id=org_id,
            listing_type="supply",
            horizon_days=14,
            model_type=model_type,
            persist=False,
        )
        out[model_type] = {
            "error_metrics": res["error_metrics"],
            "train_samples": res["train_samples"],
            "test_samples": res["test_samples"],
            "data_sufficient": res["data_sufficient"],
            "forecast_values_first_3": res["forecast_values"][:3],
        }
    bt = svc.backtest_forecast(
        organisation_id=org_id, listing_type="supply", window_days=30, step_days=7
    )
    out["rolling_backtest"] = {
        "window_count": bt["window_count"],
        "average_mae": bt["average_mae"],
        "average_rmse": bt["average_rmse"],
    }
    return {
        "dataset": "synthetic daily supply series: 120 days, weekly sine + linear trend + N(0,2) noise",
        "results": out,
        "synthetic_only": True,
    }


def validate_anomaly() -> dict:
    rng = np.random.default_rng(7)
    n_normal = 97
    normal = rng.normal(50, 2, n_normal)
    outliers = np.array([95.0, 5.0, 88.0])
    values = np.concatenate([normal, outliers]).reshape(-1, 1)
    obs_ids = [f"obs-{i}" for i in range(len(values))]
    truth = np.array([False] * n_normal + [True] * len(outliers))

    results = {}
    for method, fn in (
        (
            "robust_zscore",
            lambda: AnomalyDetectionService._robust_zscore_anomalies(
                values, obs_ids, 3.0
            ),
        ),
        (
            "isolation_forest",
            lambda: AnomalyDetectionService._isolation_forest_anomalies(
                values, obs_ids
            ),
        ),
        ("lof", lambda: AnomalyDetectionService._lof_anomalies(values, obs_ids)),
    ):
        res = fn()
        pred = np.array([res["is_anomaly"][oid] for oid in obs_ids])
        p, r, f1, _ = precision_recall_fscore_support(
            truth, pred, average="binary", zero_division=0
        )
        tn, fp, fn_, tp = 0, 0, 0, 0
        for t, pr in zip(truth, pred):
            if t and pr:
                tp += 1
            elif t and not pr:
                fn_ += 1
            elif not t and pr:
                fp += 1
            else:
                tn += 1
        results[method] = {
            "anomaly_count": res["anomaly_count"],
            "tp": tp,
            "fp": fp,
            "fn": fn_,
            "tn": tn,
            "precision": float(p),
            "recall": float(r),
            "f1": float(f1),
            "false_positive_rate": float(fp / (fp + tn)) if (fp + tn) else 0.0,
        }
    return {
        "dataset": "synthetic univariate: 97 N(50,2) normal + 3 injected outliers [95, 5, 88]",
        "results": results,
        "synthetic_only": True,
    }


def validate_property_prediction() -> dict:
    rng = np.random.default_rng(123)
    n = 80
    confidence = rng.uniform(0.5, 1.0, n)
    target = 40 + 25 * confidence + rng.normal(0, 1.5, n)
    rows = []
    for i in range(n):
        rows.append(
            SimpleNamespace(
                is_superseded=False,
                property_name="SiO2 content",
                organisation_id=None,
                material_profile_id=None,
                normalised_value=float(target[i]),
                numeric_value=float(target[i]),
                confidence_score=float(confidence[i]),
                measurement_method="XRF",
                test_standard="ASTM",
                sample_date=datetime(2025, 1, 1, tzinfo=UTC),
                measurement_date=datetime(2025, 1, 2, tzinfo=UTC),
                evidence_record_id=uuid4(),
                extraction_version_id=uuid4(),
                observation_status="VERIFIED",
            )
        )
    svc = PropertyPredictionService(_FakeSession(rows), None, None)
    res = svc.train_property_predictor(
        organisation_id=uuid4(),
        target_property="SiO2 content",
        model_type="random_forest",
        test_size=0.2,
        random_state=42,
    )
    # Mean baseline on identical split.
    X_idx = np.arange(n)
    _, _, y_train, y_test = train_test_split(
        X_idx, target, test_size=0.2, random_state=42
    )
    mean_pred = np.full(len(y_test), y_train.mean())
    baseline_mae = float(np.mean(np.abs(y_test - mean_pred)))
    return {
        "dataset": "synthetic: 80 samples, target = 40 + 25*confidence + N(0,1.5); features are the service's metadata feature vector",
        "results": {
            "random_forest": res["metrics"],
            "mean_baseline": {"mae": baseline_mae},
            "train_samples": res["train_samples"],
            "test_samples": res["test_samples"],
            "feature_importance": res["feature_importance"],
        },
        "synthetic_only": True,
        "note": "Target was generated from confidence_score which is one of the service's features; real material-property data is required for genuine evaluation.",
    }


def validate_predictive_matching() -> dict:
    svc = PredictiveMatchingService(None, None)
    candidates = []
    for i in range(15):
        candidates.append(
            {
                "match_id": f"m-{i}",
                "supply_listing_id": f"s-{i}",
                "demand_listing_id": f"d-{i}",
                "eligible": i % 4 != 0,
                "deterministic_score": float(100 - i * 5),
                "material_similarity": float(1.0 - i * 0.05),
                "geographic_distance_km": float(50 + i * 30),
                "freight_cost_estimate": float(1000 + i * 500),
            }
        )
    without_ml = svc.rank_match_opportunities(
        organisation_id=uuid4(),
        candidate_matches=[dict(c) for c in candidates],
        use_ml_ranking=False,
    )
    with_ml = svc.rank_match_opportunities(
        organisation_id=uuid4(),
        candidate_matches=[dict(c) for c in candidates],
        use_ml_ranking=True,
    )
    ineligible_ids = {c["match_id"] for c in candidates if not c["eligible"]}
    eligible_ids = {c["match_id"] for c in candidates if c["eligible"]}
    ranked_ids = {m["match_id"] for m in with_ml["ranked_matches"]}
    return {
        "dataset": "synthetic: 15 candidates (11 eligible, 4 ineligible)",
        "results": {
            "without_ml": {
                "eligible_count": without_ml["eligible_count"],
                "ineligible_count": without_ml["ineligible_count"],
                "ml_ranking_applied": without_ml["ml_ranking_applied"],
                "top_ranked": without_ml["ranked_matches"][0]["match_id"],
            },
            "with_ml": {
                "eligible_count": with_ml["eligible_count"],
                "ineligible_count": with_ml["ineligible_count"],
                "ml_ranking_applied": with_ml["ml_ranking_applied"],
                "top_ranked": with_ml["ranked_matches"][0]["match_id"],
            },
            "deterministic_eligibility_preserved": ranked_ids == eligible_ids
            and not (ranked_ids & ineligible_ids),
            "ml_overrides_eligibility": with_ml["ml_overrides_eligibility"],
            "ml_score_present": all(m["ml_applied"] for m in with_ml["ranked_matches"]),
            "ranking_changed_by_ml": [
                m["match_id"] for m in without_ml["ranked_matches"]
            ]
            != [m["match_id"] for m in with_ml["ranked_matches"]],
        },
        "synthetic_only": True,
        "limitation": "ML ranking is a heuristic, not a trained LambdaMART model; no relevance labels exist in operational data.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    args = parser.parse_args()
    payload = {
        "generated_at": datetime.now(UTC).isoformat(),
        "validation_type": "SYNTHETIC_OFFLINE_PIPELINE_VALIDATION_ONLY",
        "real_world_evaluation": "BLOCKED: insufficient operational data (0 listings/orders/forecasts/models in dev DB as of audit)",
        "forecasting": validate_forecasting(),
        "anomaly_detection": validate_anomaly(),
        "property_prediction": validate_property_prediction(),
        "predictive_matching": validate_predictive_matching(),
    }
    text = json.dumps(payload, indent=2)
    if args.output:
        Path(args.output).write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
