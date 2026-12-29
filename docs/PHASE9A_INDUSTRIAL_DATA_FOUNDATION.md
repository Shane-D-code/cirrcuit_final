# CIRCUIT — Phase 9A: Industrial Data Intelligence Foundation

**Milestone:** 9A  
**Status:** Complete  
**Date:** 2026-12-28  
**Migration head:** `0033_ml_intelligence_foundation`

---

## 1. Objective

Establish the data, feature engineering, model evaluation and ML infrastructure
needed to support all subsequent predictive capabilities (9B-9E).

## 2. Dependency Audit (Step 1)

Completed and documented in `docs/PHASE9_ML_DEPENDENCY_AND_MODEL_AUDIT.md`.

**Key findings:**
- NumPy 2.5.5 available (transitive dependency, not declared)
- Pandas, scikit-learn, and all other ML libraries NOT installed
- Phase 8 ML infrastructure (model_registry, dataset_versions,
  evaluation_results) fully implemented and reusable
- No pretrained model weights available locally

**Dependencies added to `backend/requirements.txt`:**
- `numpy>=1.26,<3.0`
- `pandas>=2.2,<3.0`
- `scikit-learn>=1.5,<2.0`

## 3. Database Migration

**Migration:** `0033_ml_intelligence_foundation`

**New tables:**
- `prediction_records` — provenance for every ML prediction (type, inputs,
  model/dataset/feature versions, output, confidence, explanation, timestamp,
  status, human feedback). RLS-enabled with tenant isolation.
- `data_drift_records` — drift monitoring results per model/dataset/feature.
  RLS-enabled with tenant isolation.

**Extended tables:**
- `model_registry.model_type` check constraint extended with:
  `anomaly_detector`, `regressor`, `forecaster`, `ranker`

No existing tables were modified except the check constraint extension.

## 4. New Module: `app/modules/ml_intelligence/`

### 4.1 Models

- `PredictionRecord` — every ML prediction with full provenance
- `DataDriftRecord` — feature-level drift detection results

### 4.2 Repositories

- `PredictionRecordRepository` — CRUD with tenant isolation
- `DataDriftRepository` — CRUD with tenant isolation

### 4.3 Services

| Service | Responsibility |
|---|---|
| `DatasetService` | Dataset extraction, versioning, model registration, evaluation, prediction recording |
| `FeatureService` | Feature engineering for material, industrial, supply/demand, logistics |
| `AnomalyDetectionService` | Isolation Forest, LOF, Robust Z-score anomaly detection |
| `PropertyPredictionService` | Material property prediction (Random Forest) |
| `ClassificationService` | Rule-based classification, transformer evaluation |
| `ForecastingService` | Supply/demand time-series forecasting (naive, linear trend, seasonal naive) |
| `RecommendationService` | Material-to-application recommendations (hybrid deterministic + ML) |
| `PredictiveMatchingService` | Predictive matching ranking (deterministic first, ML second) |

### 4.4 API Endpoints

| Route | Description |
|---|---|
| `POST /api/v1/ml-intelligence/datasets/extract` | Extract versioned dataset from observations |
| `GET /api/v1/ml-intelligence/datasets` | List dataset versions |
| `POST /api/v1/ml-intelligence/models` | Register an ML model |
| `GET /api/v1/ml-intelligence/models` | List registered models |
| `POST /api/v1/ml-intelligence/features/extract` | Extract material features |
| `POST /api/v1/ml-intelligence/features/validate` | Validate feature data quality |
| `POST /api/v1/anomalies/univariate` | Univariate anomaly detection |
| `POST /api/v1/anomalies/multivariate` | Multivariate anomaly detection |
| `POST /api/v1/anomalies/grouped` | Grouped anomaly detection |
| `POST /api/v1/predictions/property/train` | Train property prediction model |
| `POST /api/v1/predictions/property/predict` | Predict material property value |
| `POST /api/v1/predictions/classify` | Classify material (rule-based) |
| `POST /api/v1/predictions/classify/evaluate-transformer` | Evaluate transformer classification |
| `POST /api/v1/forecasts/supply-demand` | Forecast supply/demand |
| `POST /api/v1/forecasts/backtest` | Rolling backtest for forecast quality |
| `POST /api/v1/recommendations/material-to-application` | Material-to-application recommendations |
| `GET /api/v1/recommendations/alternative-applications` | Alternative applications for a material |
| `POST /api/v1/matching/rank` | Rank match opportunities |
| `GET /api/v1/matching/supply-demand-opportunities` | Identify supply-demand opportunities |
| `GET /api/v1/prediction-records` | List prediction records |
| `GET /api/v1/prediction-records/{record_id}` | Get prediction record |
| `GET /api/v1/drift/records` | List drift records |
| `POST /api/v1/drift/detect` | Run drift detection |

## 5. Data Sources Identified

| Source | Tables | Records (production DB) |
|---|---|---|
| Material profiles | `material_profiles` | 10 |
| Property observations | `material_property_observations` | 37 |
| Material concepts | `material_concepts` | 13 |
| Organisations | `organisations` | 23 |
| Users | `users` | 22 |
| Supply listings | `supply_listings` | 0 |
| Demand listings | `demand_listings` | 0 |
| Match results | `match_results` | 0 |
| Orders | `orders` | 0 |
| Shipments | `shipments` | 0 |

**Note:** Supply/demand listings, match results, orders, and shipments have no
records in the current database. Forecasting, recommendation, and matching
services are implemented but will return "insufficient data" results until
operational data accumulates.

## 6. Feature Engineering

Features are computed only from actual source data:

**Material characteristics:** chemical composition, physical properties,
particle characteristics, moisture, loss on ignition, observation reliability,
laboratory provenance.

**Industrial context:** material category, origin facility, geographic region,
intended application, production characteristics.

**Supply and demand:** listing quantities, availability dates, historical
transactions (when available).

**Logistics:** origin/destination, distances, freight costs, handling costs
(when available).

Data leakage prevention: no future transaction outcomes or assessments are
used as features.

## 7. Dataset Registry

Reuses Phase 8's `dataset_versions` table. Tracks:
- Dataset name, version, source, creation time
- Schema, feature definitions, record count
- Data quality results, train/validation/test split
- Label provenance, approval status

## 8. Model Evaluation Standards

Every predictive model must have:
- A baseline
- A defined target
- A documented dataset
- A reproducible evaluation
- Appropriate metrics
- Error analysis
- Model version, dataset version, deployment decision

Supports train/validation/test separation, time-aware splits for forecasting,
cross-validation, leakage detection, model comparison, reproducible experiments.

## 9. Test Results

**New tests:** 27 tests across 5 test files:
- `test_ml_intelligence_dataset.py` — dataset/service tests
- `test_ml_intelligence_anomaly.py` — anomaly detection tests
- `test_ml_intelligence_prediction.py` — property prediction and classification tests
- `test_ml_intelligence_forecast.py` — forecasting tests
- `test_ml_intelligence_recommendations.py` — recommendation tests
- `test_ml_intelligence_matching.py` — predictive matching tests

**Full suite:** 567 passed, 3 skipped (540 original + 27 new). No regressions.

## 10. Acceptance Criteria

- [x] Dependency audit completed
- [x] Existing ML infrastructure documented
- [x] Dataset sources identified
- [x] Data quality pipeline implemented
- [x] Dataset versioning implemented (Phase 8 reuse)
- [x] Feature definitions documented
- [x] Evaluation infrastructure ready
- [x] Model registry reused
- [x] No unnecessary packages installed
- [x] No training performed on unverified data

## 11. Deferred Items

| Item | Reason |
|---|---|
| XGBoost/LightGBM/CatBoost property prediction | No labelled training data |
| Prophet/ARIMA forecasting | No historical listing time series |
| DistilBERT/MatSciBERT classification | No labelled material examples |
| LambdaMART ranking | No matching/relevance training data |
| PaddleOCR / LayoutLMv3 | Not needed; no commercial licence clarity |
