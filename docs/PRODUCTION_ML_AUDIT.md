# CIRCUIT — Production ML Audit

**Audit date:** 2026-12-28/29
**Verdict:** Code pipelines are test-covered and synthetic offline validation passes, but **production ML readiness is BLOCKED/FAIL** due to insufficient real operational data, heuristic (not trained) ranking, absent model governance/deployment proof, and untested drift monitoring on real data.

## Scope

`backend/app/modules/ml_intelligence/`:
- Services: `dataset_service.py`, `feature_service.py`, `forecasting_service.py`, `anomaly_detection_service.py`, `property_prediction_service.py`, `predictive_matching_service.py`, `classification_service.py`, `predictive_exchange_service.py`, `quality_service.py`, `recommendation_service.py`.
- Models/repositories: forecast records/accuracy, data drift records, prediction records, predictive exchange, quality, resource recovery.
- API routes: `/forecasts*`, `/anomalies*`, `/predictions*`, `/models*`, `/datasets*`, `/evaluations*`, `/drift*`, `/exchange/*`, matching ranking.

## Test evidence

- Existing ML tests: `test_ml_intelligence_{forecast,anomaly,prediction,matching,dataset,predictive_exchange,recommendations}.py` — 48 passed in prior focused run; included in full 599 passed suite.
- New synthetic validation: `backend/scripts/validate_ml.py`, output `ml-validation.json` (2026-12-28T17:55Z, updated matching run with 15 candidates). Explicitly labelled `SYNTHETIC_OFFLINE_PIPELINE_VALIDATION_ONLY`.

## Synthetic validation metrics (not real-world performance)

| Area | Dataset | Result |
|---|---|---|
| Forecasting | 120-day synthetic daily series (weekly sine + linear trend + N(0,2)) | naive MAE 14.61 / RMSE 18.17 / MAPE 11.92%; linear_trend MAE 12.45 / RMSE 14.07; seasonal_naive MAE 3.00 / RMSE 3.61 / MAPE 2.67%; rolling backtest 12 windows avg MAE 16.78 / RMSE 20.92 |
| Anomaly detection | 97 N(50,2) normal + 3 outliers (95, 5, 88), robust z threshold 3.0 | robust_zscore precision/recall/F1 1.0/1.0/1.0 FPR 0; isolation_forest precision 1.0 recall 0.333 F1 0.5 FPR 0; LOF precision 0.375 recall 1.0 F1 0.545 FPR 0.0515 |
| Property prediction | 80 synthetic rows target = 40 + 25*confidence + N(0,1.5) | random_forest MAE 1.389 / RMSE 1.761 / R² 0.742 vs mean baseline MAE 3.815; caveat target was generated from `confidence_score` (one of the model's metadata features) |
| Predictive matching | 15 candidates (11 eligible, 4 ineligible) | ML heuristic applied when eligible >=10; deterministic eligibility preserved; ML overrides eligibility = false; ranking unchanged in this synthetic ordering |

## Operational data reality (dev DB read-only check)

| Entity | Count |
|---|---|
| material_profiles | 10 |
| observations | 37 |
| supply/demand listings | 0 / 0 |
| orders | 0 |
| match_runs | 0 |
| forecast_records | 0 |
| model_registry | 0 |
| dataset_versions | 1 |
| evaluation_results | 0 |

No real model artefact or real evaluation can be performed/approved with these counts.

## Key limitations

- Predictive matching "ML ranking" is a documented heuristic (`_apply_ml_ranking`), not a trained LambdaMART model; no relevance labels exist.
- Property prediction predicts from metadata features (confidence/flags), not material composition; feature realism is weak and target leakage risk exists in synthetic test (documented).
- Anomaly IsolationForest/LOF behavior is data-size/contamination dependent; low recall on multiple outliers observed with service defaults.
- Dataset quality, model approval workflow, drift detection thresholds, and retraining automation exist in code/models but have not been exercised on real data or scheduled jobs.
- No production monitoring of prediction latency/errors/drift or model rollback has been validated.

## Next action

1. Obtain consented, labelled operational datasets with data-quality validation and legal basis.
2. Build real train/validation/test splits, baselines, and reproducible evaluation reports; register approved models with versioned artefacts in `model_registry`.
3. Replace heuristic ranking with trained model only if data supports it; otherwise label it deterministic heuristic.
4. Schedule drift detection + retraining jobs, monitor in staging, and define acceptance thresholds.
