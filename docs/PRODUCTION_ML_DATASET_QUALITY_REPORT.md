# CIRCUIT — Production ML Dataset Quality Report

**Audit date:** 2026-12-28/29
**Status:** BLOCKED / FAIL for production ML — no real operational dataset of sufficient size exists in the dev database; dataset tooling and quality assessment code exist but have not been validated on real data.

## Operational data inventory (dev DB `circuit`, read-only)

| Dataset source | Rows | Assessment |
|---|---|---|
| material_concepts | 13 | Small reference-like set |
| material_profiles | 10 | Insufficient for model training/evaluation |
| observations | 37 | Insufficient for property models (service requires >=10 for one property; distribution/quality unknown) |
| supply_listings | 0 | Forecasting cannot train/evaluate |
| demand_listings | 0 | Forecasting cannot train/evaluate |
| orders | 0 | Ranking/commercial ML no labels |
| match_runs | 0 | No matching outcomes/labels |
| forecast_records | 0 | No persisted forecasts |
| model_registry | 0 | No models |
| dataset_versions | 1 | Registered metadata only; no evaluation datasets |
| evaluation_results | 0 | No evaluations |
| users / organisations | 22 / 23 | Identity data only, not ML training data |

## Dataset tooling present

- `DatasetService.extract_observation_dataset` with `_assess_data_quality` performs dataset extraction/quality assessment from observations; `list_datasets`, `register_model`, `create_evaluation`, `record_prediction`, `add_human_feedback` exist with backing tables.
- Existing tests `test_ml_intelligence_dataset.py` pass in the 599-test suite.
- Synthetic script `backend/scripts/validate_ml.py` constructs in-memory synthetic data; it is not a dataset quality measurement.

## Quality dimensions not yet assessable on real data

| Dimension | Expected control | Evidence status |
|---|---|---|
| Completeness | missing value rates, required property/unit/date fields | NOT MEASURED on real dataset |
| Accuracy | verification status, measurement method/standard, lab provenance | Only 37 observations, unlabelled sample; not measured reproduction accuracy |
| Consistency | unit normalization/comparability rules | Property comparability code/tests exist; no large-scale real audit |
| Duplicates / leakage | duplicate observations, temporal leakage, train/test separation | NOT MEASURED on real data |
| Representativeness | material classes, geographies, time coverage | NOT MEASURED; 0 listings means supply/demand domain absent |
| Label provenance/consent | source evidence, legal basis, PII/confidentiality | No consent/legal sign-off available |
| Versioning | dataset version immutability/hash | One `dataset_versions` row exists; production lineage not verified |
| Bias/fairness | geographic/supplier representation | NOT MEASURED |

## Risks

- Any model metrics computed on current small/dev data would be statistically meaningless and could mislead decisions.
- Synthetic property prediction test deliberately derives target from `confidence_score`, which is a feature; not representative of real material composition prediction.
- No dataset retention/PII/confidentiality policy verified for ML training.

## Next action

Define production dataset schema and consent/lineage requirements; ingest enough verified observations/listings/outcomes; automate quality gates (missingness, duplicates, distribution, leakage, provenance); record immutable dataset versions and real quality reports before training/evaluation.
