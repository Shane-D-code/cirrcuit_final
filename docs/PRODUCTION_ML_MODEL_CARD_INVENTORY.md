# CIRCUIT — Production ML Model Card Inventory

**Audit date:** 2026-12-28/29
**Status:** BLOCKED for production approval — `model_registry` has 0 registered production models in dev DB; implemented models are code-level baselines/heuristics and synthetic-validation only.

| Model / service | Type | Inputs | Output / use | Training data | Evaluation | Approval / deployment | Model card status |
|---|---|---|---|---|---|---|---|
| `ForecastingService` — naive | Statistical baseline (last value) | Daily supply/demand listing time series | Supply/demand forecast values + intervals | Listing history; <7 days raises `insufficient_history`; <30 days warns | Synthetic: MAE 14.61, RMSE 18.17 (120 days) | No registered model/artefact; computed on request (`persist` optional) | Card drafted below; NOT production-approved |
| `ForecastingService` — linear_trend | Statistical (np.polyfit degree 1) | Same | Trend forecast | Same | Synthetic: MAE 12.45, RMSE 14.07 | Same | Draft; not approved |
| `ForecastingService` — seasonal_naive | Statistical (7-day season) | Same | Seasonal forecast | Same | Synthetic: MAE 3.00, RMSE 3.61 | Same | Draft; not approved |
| `AnomalyDetectionService` — robust_zscore | Median/MAD robust z-score | Numeric material property observations | Anomaly flags/scores | Observation distribution (min 3 numeric) | Synthetic: precision/recall 1.0 on 3 clear outliers | Computed; not registered | Draft; not approved |
| `AnomalyDetectionService` — isolation_forest | scikit-learn IsolationForest (`random_state=42`, contamination=min(0.1,max(0.01,1/n))) | Same (reshaped 2D) | Anomaly flags/scores | Same | Synthetic: recall 0.333, precision 1.0 | Computed; not registered | Draft; not approved |
| `AnomalyDetectionService` — lof | scikit-learn LocalOutlierFactor (n_neighbors<=20, contamination auto) | Same | Anomaly flags/scores | Same | Synthetic: recall 1.0, precision 0.375, FPR 0.0515 | Computed; not registered | Draft; not approved |
| `PropertyPredictionService` — random_forest | RandomForestRegressor(n_estimators=100,max_depth=10,random_state) | Metadata features (confidence_score, presence flags, verified flag) | Material property value + mean/std baseline fallback | Requires >=10 observations with target; features do NOT use composition | Synthetic: MAE 1.389, R² 0.742 (target derived from confidence feature) | No trained model persisted/inference artefact; `predict_property` returns historical mean ± std | Draft; NOT approved for scientific inference |
| `PredictiveMatchingService` — heuristic ranking | Rule-based heuristic (`similarity*0.5 + distance*0.3 + freight*0.2`) | Eligible candidate match features; requires >=10 eligible to apply | Re-ranks eligible matches; never overrides eligibility | No learned parameters / no relevance labels | Synthetic: deterministic eligibility preserved, override=false | Computed per request | Draft; labelled heuristic, not trained ML |
| `PredictiveExchangeService` / `RecommendationService` / `ClassificationService` / `QualityService` | Service heuristics/statistics over domain data | Domain records | Risk/recommendation/exchange predictions | Operational data absent | Existing unit tests only | Not registered | No model card / not evaluated on real data |

## Required fields missing for production model cards

For each model before production approval:
- Intended use, out-of-scope uses, population/material coverage, known biases.
- Training dataset version/hash, label provenance, consent/legal basis, split strategy, leakage checks.
- Evaluation metrics on held-out real data with confidence intervals and segment breakdown.
- Explainability/feature importance, uncertainty calibration, failure modes, human review requirements.
- Versioned artefact storage, checksum, framework/runtime versions, reproducible training command.
- Monitoring: drift metrics/thresholds, performance alerting, retraining triggers, rollback procedure.
- Ethics/safety/regulatory review for environmental/compliance decisions.

## Conclusion

No ML model is production-approved. Current deployed behavior is deterministic statistical/heuristic decision support; any real-world decisions require human review and must not be represented as validated predictive AI.
