# CIRCUIT — Production ML Drift Monitoring Report

**Audit date:** 2026-12-28/29
**Status:** NOT VERIFIED / BLOCKED — drift detection code model/service and API endpoints exist (`POST /api/v1/drift/detect`, `GET /api/v1/drift/records`, `DataDriftRecord` model/repository) but no scheduled production monitoring, real-data drift evaluation, thresholds calibration, or alerting was validated.

## Code-level inventory

| Component | Path | Observed capability |
|---|---|---|
| Drift model | `backend/app/modules/ml_intelligence/models/data_drift_record.py` | Stores drift records linked to models/features/datasets |
| Drift repository | `backend/app/modules/ml_intelligence/repositories/data_drift_repository.py` | Query/persist drift records |
| Drift API | `/api/v1/drift/detect`, `/api/v1/drift/records` (OpenAPI operations present) | Trigger detection and list records |
| Drift/evaluation tests | `test_ml_intelligence_*` and `test_policy_ml.py` in passing suite | Service/route tests pass in isolation; not real drift monitoring |

## What was NOT verified

- No scheduled job/cron/worker was configured or observed running drift detection.
- Dev DB has 0 model_registry / 0 evaluation_results / 0 forecast_records; no baseline distributions exist to compare against.
- No alert thresholds, notification routing, dashboard, or on-call runbook for drift alerts.
- No automated retraining/rollback triggered by drift.
- No feature-level statistical method/threshold documentation verified against production needs (e.g., PSI/KS/chi-square, window sizes, minimum sample sizes, label delay handling).
- No monitoring of prediction latency, error rates, input schema violations, or data freshness was validated in production/staging.

## Risk

HIGH for any production ML use: silent model decay or input distribution shifts would go undetected. Even with drift code present, absence of scheduling/alerting/baselines means no operational monitoring.

## Required next action

1. Establish real baseline datasets and registered model versions.
2. Define drift methods, windows, thresholds, and alert routing per model/feature.
3. Schedule drift job on worker/scheduler; persist records; add dashboard/alert to on-call.
4. Test drift scenarios on staging with injected distribution shift and verify alerts/retraining/rollback.
