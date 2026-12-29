# CIRCUIT — Production ML Deployment Readiness

**Audit date:** 2026-12-28/29
**Status:** NOT READY / BLOCKED.

## Readiness checklist

| Gate | Evidence | Status |
|---|---|---|
| Real training/evaluation datasets | 0 listings/orders/forecasts/models; 10 profiles/37 observations | FAIL/BLOCKED |
| Real-world model evaluation | Only synthetic validation (`ml-validation.json`) | FAIL/BLOCKED |
| Model registry populated/approved | `model_registry` 0 rows in dev | FAIL/BLOCKED |
| Model artefacts versioned/checksummed/stored | `PropertyPredictionService.predict_property` uses mean baseline; no trained artefact loaded; no model store | NOT IMPLEMENTED/UNVERIFIED |
| Model card approval | `PRODUCTION_ML_MODEL_CARD_INVENTORY.md` drafts only | FAIL |
| Human-in-the-loop safeguards | Forecast warning for <30 days, predictions separate from verified observations; anomaly review workflow exists; no real operational validation | PARTIAL |
| Deterministic eligibility preserved in matching | Synthetic test proves ML cannot add ineligible matches; heuristic not trained model | PASS for safety constraint |
| Drift monitoring/alerts | Code endpoints only; no scheduled job/baselines/alerts | FAIL/BLOCKED |
| Monitoring/metrics/rollback | No staging ML deployment, no metrics/rollback | NOT VERIFIED |
| Performance/load of ML endpoints | Not benchmarked; no staging | NOT VERIFIED |
| Security/authz of ML endpoints | Covered by backend API/tenant isolation tests at app layer; DB RLS fails | PARTIAL/FAIL |
| Deployment pipeline for ML jobs/workers | No real staging/production deployment pipeline | BLOCKED |
| Legal/privacy basis for ML training data | Not available | BLOCKED |

## Current runtime behavior summary

- Forecasting is computed on demand using historical listings; insufficient history (<7 days) raises error; warns when <30 days.
- Anomaly detection runs statistical/scikit-learn methods over existing observations with optional persistence; human review statuses exist.
- Property prediction's inference endpoint returns historical mean ± std, not a trained model; training endpoint returns metrics for random forest over metadata features.
- Predictive ranking first filters deterministic eligibility; ML heuristic only reorders eligible candidates when >=10 eligible; eligibility cannot be overridden.

## Decision

Do not market or operate these components as validated production ML. Treat them as experimental decision-support with explicit "synthetic/unvalidated" labeling. Production ML deployment requires real data, approved model cards, registry/artefact management, drift monitoring, staging load/security validation, and legal sign-off.

**ML deployment readiness: BLOCKED.**
