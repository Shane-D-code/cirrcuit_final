# CIRCUIT RC3 — Real-World ML Validation Report

**Status:** NOT EVALUATED / INSUFFICIENT_DATA — no real-world industrial data was acquired (Workstream B gap), no real industrial PDFs were collected (Workstream C gap), and consequently the ML model registry, dataset versions, evaluation results, and prediction records are all empty.
**Validation date:** 2026-12-29.
**Rule applied:** No ML prediction may independently approve a material, override deterministic compliance, bypass human review, certify material, approve statutory compliance, automatically approve a supplier, guarantee a transaction, or invent missing measurements. Models with insufficient independent real-world observations remain experimental.

## E1 — Model eligibility (model inventory)

CIRCUIT's ML intelligence capability areas (existing architecture, `backend/app/modules/ml_intelligence/`):

| Capability | Models/services | Registered models | Dataset versions | Evaluation results | Prediction records |
|---|---|---:|---:|---:|---:|
| Material quality prediction | `quality_service.py`, `property_prediction_service.py`, `MaterialQualityAnomaly` | 0 | 0 | 0 | 0 |
| Anomaly detection | `anomaly_detection_service.py`, `MaterialQualityAnomaly`, `AnomalyReview` | 0 | 0 | 0 | 0 |
| Material suitability prediction | suitability engine (deterministic, `suitability_service.py`) — not ML | n/a | n/a | n/a | n/a |
| Supply and demand forecasting | `forecasting_service.py`, `Forecast` | 0 | 0 | 0 | 0 |
| Matching ranking | `predictive_matching_service.py` (ML-assisted ranking) | 0 | 0 | 0 | 0 |
| Conversion prediction | `predictive_exchange_service.py`, `PredictiveExchange` | 0 | 0 | 0 | 0 |
| Fulfilment risk prediction | `predictive_exchange_service.py` (fulfilment risk) | 0 | 0 | 0 | 0 |
| Delivered-cost estimation | `predictive_exchange_service.py` (cost estimate) | 0 | 0 | 0 | 0 |
| Material recovery recommendations | `recommendation_service.py`, `ResourceRecovery` | 0 | 0 | 0 | 0 |
| Classification (material) | `classification_service.py`, `/api/v1/predictions/classify` | 0 | 0 | 0 | 0 |

### ML model registry tables (actual row counts, test database under `circuit_app`)

| Table | Row count |
|---|---:|
| `model_registry` | 0 |
| `dataset_versions` | 0 |
| `evaluation_results` | 0 |
| `prediction_records` | 0 |
| `data_drift_records` | 0 |
| `forecast_records` | 0 |
| `material_quality_anomalies` | 0 |
| `material_concepts` | 0 |
| `material_profiles` | 0 |
| `material_property_observations` | 0 |

### Model eligibility assessment

| Model / capability | Intended task | Training data provenance | Records | Unique sources | Eligibility |
|---|---|---|---|---|---|
| Property prediction | Predict material property values | None — no observations | 0 | 0 | INSUFFICIENT_DATA |
| Anomaly detection | Detect anomalous observations | None | 0 | 0 | INSUFFICIENT_DATA |
| Forecasting | Forecast supply/demand by material category | None | 0 | 0 | INSUFFICIENT_DATA |
| Predictive matching / ranking | Rank match opportunities | None | 0 | 0 | INSUFFICIENT_DATA |
| Predictive exchange (conversion, fulfilment risk, cost) | Predict conversion/risk/cost | None | 0 | 0 | INSUFFICIENT_DATA |
| Resource recovery recommendations | Recommend recovery pathways | None | 0 | 0 | INSUFFICIENT_DATA |
| Material classification | Classify material using deterministic rules | None | 0 | 0 | INSUFFICIENT_DATA |

Every model has **insufficient independent real-world observations** and must remain **experimental**. No model may be promoted beyond experimental/shadow mode.

## E2 — Baseline comparisons

No baselines could be computed because there is no training, validation, or test data.

| Task | Baselines required | Status | Reason |
|---|---|---|---|
| Forecasting | Naive, seasonal naive, linear trend, existing CIRCUIT baseline | NOT EVALUATED | No time-series data |
| Classification | Majority-class, logistic regression, tree-based | NOT EVALUATED | No labelled data |
| Regression | Mean/median, linear regression, tree-based | NOT EVALUATED | No labelled observations |
| Ranking | Existing heuristic ranking | NOT EVALUATED | No match outcome data |

Metrics that would be reported (MAE, RMSE, MAPE, sMAPE, precision, recall, F1, ROC-AUC, PR-AUC, NDCG@K, etc.) cannot be produced without data.

## E3 — Data leakage and generalisation

Cannot be tested — no dataset exists to split. The following leakage checks are defined but unexecuted:

- Duplicate records across splits
- Plant/source leakage
- Temporal leakage
- Target leakage
- Features calculated using future observations
- Improper normalisation before splitting
- Label contamination
- Train/test contamination through document duplicates

The `DatasetService` supports reproducible train/validation/test splits with splitting by source/plant/organisation/sample/time, but there is no data to split.

## E4 — Model deployment safety

The existing registry and approval workflow provide the scaffolding for safe deployment, but no model has passed through it.

| Safety mechanism | Implemented | Model using it |
|---|---|---|
| Model version pinning | Yes (`model_registry`) | None (0 models) |
| Reproducibility (dataset versioning, preprocessing) | Yes (`DatasetService`) | None (0 datasets) |
| Model rollback | Yes (registry deprecate/retire) | None |
| Feature schema compatibility | Yes (feature extraction/validation) | None |
| Missing-feature handling | Yes (feature validation) | None |
| Out-of-distribution detection | Partially (anomaly detection) | Not validated |
| Drift monitoring | Yes (`data_drift_records`, drift detect endpoint) | No drift records |
| Prediction provenance | Yes (`prediction_records`, model_id/dataset_version_id links) | No predictions |
| Confidence and uncertainty | Partially (anomaly_score, severity) | Not validated |
| Human review | Yes (`QualityReview`, `AnomalyReview` review workflows) | No reviews |
| Audit records | Yes (audit events) | None ML-specific |

### Predictions must never (verified in code and docs)

- Certify material — suitability engine returns evidence-based outcomes, never certification
- Approve statutory compliance — policy compliance assessments are deterministic with human review
- Override a deterministic rule — ML assists; deterministic eligibility is evaluated first
- Automatically approve a supplier — organisation verification is a human/platform process
- Guarantee a transaction — no ML guarantee
- Invent missing material measurements — observations require actual evidence; EVIDENCE_MISSING outcome disclosed

The `/api/v1/policy/ml/models/{model_id}/approve` endpoint supports Approve / Deprecate / Retire lifecycle. No model has been approved.

## E5 — Model validation report and statuses

Statuses used:
- VALIDATED_FOR_EXPERIMENTAL_USE
- SHADOW_MODE
- INSUFFICIENT_DATA
- FAILED_VALIDATION
- NOT_EVALUATED
- APPROVED_FOR_LIMITED_OPERATION (only where documented acceptance requirements actually met)

### Per-model approval status

| Model / capability | Status | Justification |
|---|---|---|
| Property prediction | INSUFFICIENT_DATA | No training/validation/test observations |
| Anomaly detection | INSUFFICIENT_DATA | No observations to establish baselines/thresholds |
| Forecasting | INSUFFICIENT_DATA | No historical supply/demand time series |
| Predictive matching / ranking | INSUFFICIENT_DATA | No match outcome/conversion data |
| Predictive exchange (conversion/fulfilment risk/cost) | INSUFFICIENT_DATA | No transaction outcomes |
| Resource recovery recommendations | INSUFFICIENT_DATA | No recovery-outcome data |
| Material classification | INSUFFICIENT_DATA | No labelled material samples |

**Overall:** No model can be promoted to SHADOW_MODE, let alone APPROVED_FOR_LIMITED_OPERATION, until real industrial data is acquired (Workstream B), real documents processed (Workstream C), and per-category evidence established (Workstream D).

## Data requirements to unblock ML validation

1. Class A/B real industrial measurement datasets per material category (Workstream B gap).
2. Real industrial PDFs / laboratory reports processed into observations (Workstream C gap).
3. Per-category property definitions and standards mappings (Workstream D gap).
4. Train/validation/test splits by source/plant/organisation/time with leakage checks.
5. Baseline models trained and compared against candidate models.
6. Evaluation results recorded in `evaluation_results`; models registered in `model_registry`.
7. Models remain in shadow/experimental mode until independently validated.
