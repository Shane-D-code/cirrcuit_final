# CIRCUIT — Production End-to-End Acceptance Report

**Audit date:** 2026-12-28/29
**Status:** PARTIAL — local API/service E2E tests pass; no staged browser-to-database E2E acceptance and no real pilot workflow performed.

## Verified locally

| Flow | Evidence | Result |
|---|---|---|
| Register org+admin → login → authenticated `/auth/me` → `/users/me` | Real uvicorn HTTP smoke on disposable DB (`performance-benchmark.json`) | PASS |
| Health/readiness with DB+PostGIS | Real uvicorn HTTP smoke | PASS |
| Document upload → validation → malware scan → queue → worker → `COMPLETED` | `test_async_processing_e2e.py::test_real_upload_is_persisted_queued_and_processed_by_worker` (real SessionLocal DB) | PASS |
| Clean/infected document scanning, quarantine, fail-closed, retries, real EICAR | `test_malware_scanning.py` 7 passed | PASS |
| Worker retry/backoff/dead-letter/timeout + outbox publish/retry | `test_async_processing_e2e.py` | PASS |
| Material profile/observations/statistics/comparability, matching, commercial transaction, fulfilment/custody, policy, reporting, graph | Backend test suites (599 passed / 3 skipped overall) | PASS at service/API test level |
| Frontend build/unit tests | Typecheck/lint/55 tests/build | PASS at component level |
| Backup → restore into throwaway DB → smoke + full table count compare | `backup-restore-evidence.json` | PASS local |

## Not verified / blocked

1. **No browser-driven E2E** against a running frontend+backend stack for critical user journeys (onboarding, upload, matching, orders, admin).
2. **No staging end-to-end acceptance** with production-like config, real external providers, TLS, worker, and object storage.
3. **No real industrial pilot transaction** across two real organisations with real material data.
4. **No real ML workflow evaluation** — dev DB contains 0 listings/orders/forecasts/models (see ML reports).
5. **RLS acceptance fails** at database layer even though app-layer isolation tests pass; end-to-end multi-tenant security is therefore not accepted.
6. Docker unavailable; container orchestration path untested.

## Verdict

Local functional E2E evidence is strong for core backend async/document flows and API auth; full production E2E acceptance is **NOT COMPLETE**.
