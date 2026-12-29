# RC4 Intelligence module repair

## Result

**PARTIALLY_VERIFIED.** The Intelligence pages and backend services exist, but this run did not demonstrate every page's live API interaction. The full backend suite passed **629 tests, 4 skipped**. The frontend production build and typecheck passed. No trained model, metric, forecast, anomaly or recommendation is asserted here without persisted evidence.

## Capability classification

| Capability | Current classification | Evidence/limit |
|---|---|---|
| Material quality profile and historical statistics | Statistical method | Backed by stored material observations; no full browser journey checked |
| Anomaly detection | Statistical/deterministic method | Service and review APIs exist; no new anomaly claimed |
| Property prediction | Statistical baseline, with optional trained regressor | No rule-qualified public-data model verified in this run; tenant data and approval required |
| Supply/demand forecast | Statistical method | Existing forecasting service; no fresh accuracy claim |
| Recovery recommendations | Deterministic compatibility/recommendation logic | Do not label as trained ML without model provenance |
| Predictive exchange conversion/fulfilment | Baseline/deterministic unless model reports a real version | Fulfilment risk is a fixed baseline score in current service; no real outcome calibration established |
| Model governance | Registry-backed | Registry and dataset APIs exist; no browser approval flow verified |
| Classifier | Optional TabPFN dependency/model | No new classifier result claimed; previous score investigation and source leakage checks are outside this repair's verified evidence |

## API and UI notes

The backend router mounts model dataset/forecast/recommendation/prediction/drift/quality/exchange services. The `ModelGovernancePage` and associated hooks call registry APIs. The actual route families are defined in `backend/app/api/v1/endpoints/ml_intelligence/` and `/materials`, `/forecasts`, `/recommendations`, `/exchange`, `/drift`, and `/predictions`.

The user-requested reference-model approval restrictions are not changed in RC4: global approvals must remain platform-operator-only and row-level security must remain unchanged. No policy or RLS migration was applied.

## Verification and remaining work

Frontend: lint, typecheck and build pass; test run has two failures (document test mocks and app navigation expectation). Backend: 629 passed, 4 skipped. Browser execution for each intelligence page was blocked because Playwright's Chromium executable is not installed and this environment could not install it. There are no new model artifacts or migrations from this RC4 repair.

Before calling this module verified, run each page against a live API, inspect success/empty/error states, and prove persisted prediction/forecast/review records. For trained property models, evaluate with source-paper grouped repeated cross-validation and reject any candidate that does not consistently beat its mean baseline and have average R² above zero.
