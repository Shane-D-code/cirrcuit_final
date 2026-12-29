# CIRCUIT — Production API Test Matrix

**Audit date:** 2026-12-28/29
**Status:** PARTIAL — broad automated pytest coverage and targeted live HTTP smoke; NOT an exhaustive per-operation staging matrix.

## Summary

- OpenAPI operations: **439** (337 paths).
- Automated backend test suite: **599 passed, 3 skipped** (`pytest -q`, full run with ClamAV signatures).
- Live HTTP smoke checks executed on real uvicorn: health, readiness, register, login, auth/me, users/me at concurrency 1/10/25.
- Staging HTTP matrix: **BLOCKED** — no staging deployment exists.

## Coverage by domain (test evidence)

| Domain | Primary backend tests | Live HTTP smoke | Staging matrix | Status |
|---|---|---|---|---|
| Health / readiness | `test_health.py` | health, ready | not run | PASS local |
| Auth / sessions / CSRF / rate limits | `test_auth.py`, `test_auth_hardening.py` | register, login, me | not run | PASS local |
| Users / organisations / RBAC | `test_users.py`, `test_organisations.py`, `test_rbac_complete.py`, `test_phase2_governance.py` | users/me | not run | PASS local |
| Tenant isolation (application layer) | `test_tenant_isolation_complete.py`, `test_material_security.py`, `test_knowledge_graph_tenant_isolation_complete.py` | not run | not run | PASS app-level; DB RLS FAIL |
| Ingestion / storage / extraction / validation | `test_ingestion_*.py`, `test_extraction_quality_complete.py` | not run | not run | PASS local |
| Malware scanning / quarantine | `test_malware_scanning.py` (incl. real ClamAV EICAR) | not run | not run | PASS local |
| Async jobs / workers / outbox | `test_async_processing_e2e.py`, `test_ingestion_jobs.py`, `test_ingestion_orchestration.py`, `test_orchestration_recovery_complete.py` | not run | not run | PASS local |
| Material profiles / observations / statistics / comparability | `test_material_*.py`, `test_property_*.py`, `test_application_suitability.py` | not run | not run | PASS local |
| Matching / exchange / commercial / fulfilment | `test_matching_engine.py`, `test_exchange_listings.py`, `test_commercial_transaction.py`, `test_fulfilment_custody.py`, `test_historical_integrity.py` | not run | not run | PASS local |
| Policy / standards / reporting | `test_policy_*.py`, `test_standards.py`, `test_reporting.py` | not run | not run | PASS local |
| Knowledge graph | `test_graph_*.py`, `test_industrial_processes.py`, `test_pathways.py`, `test_resource_flows.py` | not run | not run | PASS local |
| ML intelligence | `test_ml_intelligence_*.py`, `test_policy_ml.py` | not run | not run | PASS on existing/synthetic tests; real-data BLOCKED |
| Database / migrations | `test_database_integrity_complete.py`, `test_migrations.py`, `alembic` commands | not run | `alembic check` FAIL | partial |
| Backup / restore | shell scripts + count comparison | local | not run | PASS local |

## Endpoint inventory indexing

The full 439-operation list is in `docs/API_ENDPOINT_INVENTORY.md`, sorted by method/path with tags and summaries, generated from the live app (`openapi-ops.json`). This audit did not fabricate per-operation PASS labels; an operation is only backed by tests if a corresponding test exists, and only six operations were directly exercised by the live HTTP smoke run above.

## Required next steps

1. Stand up staging with migrated DB, Redis, worker, malware scanner and provider stubs/live config.
2. Run an authenticated, tenant-scoped HTTP matrix over all 439 operations (positive, unauthorized, cross-tenant, validation error, rate-limit cases) and attach results.
3. Add OpenAPI schema diff gate in CI.
4. Re-run after RLS/migration remediation.
