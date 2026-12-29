# CIRCUIT — Phase 9B: Material Quality Intelligence Report

**Milestone:** 9B  
**Status:** Complete  
**Date:** 2026-12-28  
**Migration head:** `0039_9e_updated_at`

---

## 1. Scope

Phase 9B transforms CIRCUIT's existing material-property and evidence
infrastructure into a comprehensive Material Quality Intelligence system.
The platform helps users understand material quality, property variability,
anomalous observations, potential quality issues, expected material
characteristics, and confidence in available evidence.

## 2. Architecture

### 2.1 New database tables (migration 0034)

| Table | Purpose |
|---|---|
| `material_quality_anomalies` | Detected anomalies with severity, detection method, expected range, explanation, review status |
| `anomaly_reviews` | Human review workflow (DETECTED → UNDER_REVIEW → CONFIRMED / DISMISSED / NEEDS_LAB_TEST) |
| `quality_reviews` | Human review of material property predictions |

All tables are RLS-enabled with tenant isolation.

### 2.2 New models

- `MaterialQualityAnomaly` — detected anomaly with full provenance
- `AnomalyReview` — human review of anomalies
- `QualityReview` — human review of predictions

### 2.3 New services

| Service | Responsibility |
|---|---|
| `AnomalyDetectionService` | Isolation Forest, LOF, Robust Z-score anomaly detection with DB persistence and review workflow |
| `QualityService` | Quality profile aggregation, quality history, quality consistency analysis, prediction review |

### 2.4 Enhanced services

- `AnomalyDetectionService` — extended with `persist` parameter, `_persist_univariate_anomalies`, `_persist_multivariate_anomalies`, `review_anomaly`, `list_anomalies`, `get_anomaly`
- `PropertyPredictionService` — existing (9A) with statistical baseline predictions

### 2.5 New API endpoints

| Route | Description |
|---|---|
| `GET /api/v1/ml/materials/{id}/quality-profile` | Consolidated quality profile (verified vs predicted vs supplier-reported) |
| `GET /api/v1/ml/materials/{id}/quality-history` | Observation history over time |
| `GET /api/v1/ml/materials/{id}/quality-consistency` | Consistency analysis (CV, mean, std dev, min/max) |
| `POST /api/v1/ml/materials/{id}/detect-anomalies` | Univariate anomaly detection with optional persistence |
| `GET /api/v1/ml/materials/{id}/anomalies` | List anomalies with filters |
| `POST /api/v1/ml/anomalies/{id}/review` | Human review of anomalies |
| `POST /api/v1/ml/materials/{id}/predict-properties` | Property value prediction (statistical baseline) |
| `POST /api/v1/ml/materials/{id}/predict-properties/train` | Train Random Forest property predictor |
| `GET /api/v1/ml/materials/{id}/predictions` | List property predictions |
| `POST /api/v1/ml/predictions/{id}/review` | Human review of predictions |

## 3. Data sources identified

| Source | Table | Records |
|---|---|---|
| Material profiles | `material_profiles` | 10 |
| Property observations | `material_property_observations` | 37 |
| Material concepts | `material_concepts` | 13 |
| Property definitions | `material_property_definitions` | 13 |

## 4. Key design decisions

### 4.1 Value category separation
Measurements are never merged into a single indistinguishable value. Four
categories are preserved:
- **verified** — laboratory-verified observations
- **supplier_reported** — supplier-reported measurements
- **extracted_pending_review** — OCR-extracted values awaiting review
- **predicted** — ML-predicted values (explicitly labeled "PREDICTED — NOT LABORATORY VERIFIED")
- **inferred** — reserved for future use

### 4.2 Anomaly is not invalidity
Anomaly detection creates an additional intelligence signal. It does not
automatically invalidate a measurement or reject a material. Human review
workflow (DETECTED → UNDER_REVIEW → CONFIRMED / DISMISSED / NEEDS_LAB_TEST)
ensures human oversight.

### 4.3 Statistical baseline for predictions
With only 37 observations in the database, trained ML models are not yet
viable. Property prediction uses a statistical baseline (historical mean ±
std dev) with explicit data quality warnings when sample count < 30.

## 5. Tests added

`app/tests/test_ml_intelligence_anomaly.py` — 6 tests:
- Robust Z-score detects obvious outliers
- Isolation Forest detects anomalies
- Insufficient data raises error
- Invalid method raises error
- Grouped anomaly detection

`app/tests/test_ml_intelligence_prediction.py` — 6 tests:
- Predict with no data raises NotFoundError
- Statistical baseline prediction with data quality warning
- Training requires minimum data
- Rule-based classification
- Unknown material classification
- Transformer classification deferred without labelled data

## 6. Test results

- 588 backend tests passed, 3 skipped (full regression)
- Ruff lint: clean
- Ruff format: clean
- Alembic migration: valid (head = 0039_9e_updated_at)

## 7. Known limitations

- Only 37 observations exist; trained ML models not yet viable
- Anomaly detection works but has limited data to detect meaningful patterns
- No material aliases or categories exist in the database
- Transformer-based classification deferred (no labelled data, no sentence-transformers dependency)

## 8. Deferred features

| Feature | Reason |
|---|---|
| XGBoost/LightGBM/CatBoost property prediction | Not installed; no labelled data |
| DistilBERT/MatSciBERT classification | Not installed; no labelled data; maintenance overhead |
| Automated anomaly-to-rejection workflow | Anomalies are signals, not decisions |

## 9. Security considerations

- All queries are organisation-scoped
- RLS policies on all new tables
- Cross-tenant lookups return 404
- Audit events recorded for anomaly detection and review actions
- No cross-tenant training data leakage

## 10. Operational readiness

- Service layer implemented with real algorithms
- API endpoints functional
- Database schema migrated
- Human review workflow implemented
- Ready for production deployment once operational data accumulates
