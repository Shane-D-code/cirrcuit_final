# CIRCUIT RC4 application functionality status

## Acceptance status

The application is **not fully verified**. The repair fixed a real background-worker queue bug, connected OCR text to semantic extraction for scanned PDFs, corrected the standards filter contract, prevented empty listing submissions and corrected SVG warnings. Core browser journeys and several CRUD workflows remain unverified or unavailable.

| Module | Status | Evidence / remaining blocker |
|---|---|---|
| Authentication | PARTIALLY_VERIFIED | A new development account logged in, refreshed and logged out. The existing user's 401 cannot be diagnosed without that account's identity/credential check; no auth bypass was used. |
| Documents | PARTIALLY_VERIFIED | Actual 88-page PDF reached completed job state after worker fix. OCR candidates are not accurate enough for verified property persistence; ClamAV signatures unavailable; preview/download/retry UI not browser-tested. |
| Compliance and standards | PARTIALLY_VERIFIED | Lowercase `unverified` contract fixed and backend suite passed. Full CRUD, sources, obligations and assessments not browser E2E-tested. |
| Network | PARTIALLY_VERIFIED | APIs and list screens exist; create/edit UI missing from current pages; facility update route absent. SVG warnings fixed. |
| Exchange | PARTIALLY_VERIFIED | Invalid supply/demand submissions now stop with field feedback; valid persistent listing and matching journey not run. |
| Matching | BLOCKED | No real compatible candidates were passed through the browser journey; any deterministic ranking must be labeled deterministic. |
| Transactions and fulfilment | BLOCKED | Quote-to-order-to-shipment-to-receipt persistence not exercised. |
| Intelligence | PARTIALLY_VERIFIED | Backend suite and frontend build pass; services include statistical/deterministic functions. Every Intelligence page was not browser-tested. No fresh model metrics are claimed. |
| Database persistence | PARTIALLY_VERIFIED | Queue job completion persisted; no complete cross-module reload journey. |
| Tenant/role isolation | PARTIALLY_VERIFIED | Existing backend tests passed; complete browser role/tenant matrix not run. |

## Intelligence classification

| Feature | Classification |
|---|---|
| Quality statistics, forecast baselines | statistical method |
| Anomaly detection/recovery compatibility | deterministic/statistical method, depending on service path |
| Property regression | trained model only when a tenant-trained artifact is approved; otherwise historical mean baseline |
| Family classification | optional trained classifier when TabPFN weights/model are available and registered |
| Fulfilment risk | fixed baseline score; no real outcome calibration established |
| Reference-model sharing | not changed; platform-operator-only global approval and existing RLS must be preserved |

## Modified files in this repair

- `backend/app/core/worker.py`
- `backend/app/modules/ingestion/extraction/pipeline.py`
- `backend/app/tests/test_async_processing_e2e.py`
- `backend/app/tests/test_ingestion_pipeline.py`
- `backend/app/tests/test_standards.py`
- `frontend/src/features/overview/useOverviewMetrics.ts`
- `frontend/src/features/listings/CreateSupplyListingPage.tsx`
- `frontend/src/features/listings/CreateDemandListingPage.tsx`
- `frontend/src/assets/illustrations/circular-resource-cycle.tsx`

Many other modified files were already present in the worktree, including broad frontend design edits. They were preserved and were not attributed to this RC4 repair.

## Database and migration

No migration number or schema change was introduced. No database was dropped or recreated and no production data was touched. The inspected source document is in the development database and reached a persisted completed job state. The single zero-attempt queue row was reset from an unstarted claim to pending to recover it.

## Reproduction

```bash
cd backend && .venv/bin/pytest -q
cd frontend && npm run lint && npm run typecheck && npm run test && npm run build
```

Results: backend **629 passed, 4 skipped**; frontend lint/typecheck/build passed; frontend tests **53 passed, 2 failed**. Ruff full-repository scan reported 101 findings in existing code; targeted Ruff for files changed in this repair passed. No commit or push was made.

## Remaining critical work

1. Configure a valid ClamAV signature database and reprocess only after safe scan is available.
2. Improve and validate OCR table extraction against the actual source page before storing verified measurements.
3. Fix the two frontend test failures without changing their assertions.
4. Add facility update API and Network create/edit interfaces.
5. Run browser E2E tests for standard lifecycle, regulatory assessment, real listing match, quote/order/shipment/receipt and each Intelligence screen with persisted reload checks.
6. Confirm the original account's active/verified status and password using authorized credentials; the observed generic login 401 is intentionally nondisclosing.
