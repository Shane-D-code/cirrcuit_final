# CIRCUIT — Production API Audit

**Audit date:** 2026-12-28/29
**Status:** PASS for contract generation/local smoke tests; PARTIAL for exhaustive per-endpoint runtime acceptance (no staging).

## OpenAPI inventory (freshly generated from live FastAPI app)

| Metric | Value |
|---|---|
| Paths | 337 |
| Operations | 439 |
| GET | 209 |
| POST | 181 |
| PATCH | 40 |
| DELETE | 9 |
| Evidence | `openapi-ops.json` (439 `[method, path, tags, summary]` entries) |

The canonical machine-generated endpoint list is in `docs/API_ENDPOINT_INVENTORY.md` (updated with this audit's refresh).

## Runtime smoke and benchmark (real uvicorn, local disposable DB)

Server: `uvicorn app.main:app --host 127.0.0.1 --port 8011 --workers 1` with `DATABASE_URL=.../circuit_migration_verify` and rate limits raised for measurement.

| Endpoint | Check | Result |
|---|---|---|
| `GET /api/v1/health` | 200 liveness, 30/30 requests | PASS (~0.66 ms mean c=1, 2,829 rps c=25) |
| `GET /api/v1/health/ready` | 200 readiness: database ok, PostGIS 3.7.1 | PASS |
| `POST /api/v1/auth/register` | 201 for 11 sequential probe users | PASS (p50 27.2 ms) |
| `POST /api/v1/auth/login` | 200 + JWT + refresh cookie | PASS |
| `GET /api/v1/auth/me` | 200 authenticated, 30/60/100 requests across c=1/10/25 | PASS, p99 39.5 ms at c=25 |
| `GET /api/v1/users/me` | 200 authenticated | PASS, p99 38.2 ms at c=25 |

No non-2xx responses occurred in benchmark runs after rate-limit override. Health readiness included queue depth from shared local Redis and `active_workers: []`.

## API controls observed in code/tests

- JWT access tokens with configurable expiry/signing; refresh tokens stored hashed and rotated; reuse revokes token family; refresh cookie HttpOnly/SameSite; logout clears cookie; CSRF token endpoint for cookie-auth flows (`test_auth_hardening.py`).
- Rate limiting scopes register/login/refresh/general API; test env relaxes limits; production defaults strict.
- Registration validation (email, password strength >=12 with lower/upper/digit, field stripping/forbid extra fields), atomic org+admin creation, duplicate registration concurrency handling.
- Tenant-scoped application queries covered by `test_tenant_isolation_complete.py`, `test_material_security.py`, `test_knowledge_graph_tenant_isolation_complete.py`; database RLS itself FAILS (see `RLS_RUNTIME_VERIFICATION.md`).
- Malware scanning on ingestion; fail-closed in production config.

## Gaps / failures

1. Only a subset of the 439 operations was exercised in this audit's live HTTP smoke test; the rest rely on pytest suites (which are mostly service/API tests) and are not a staging acceptance run.
2. No API contract compatibility/diff gate against a deployed previous version.
3. No staging load test, WAF, API gateway, or external TLS termination tests.
4. OpenAPI server count may change if app code changes; regenerate before release.

## Risk and next action

- HIGH: Multi-tenant API-level authorization can still be undermined by missing DB RLS as defense-in-depth (R-01).
- MEDIUM: Full endpoint acceptance on staging, contract tests, authz fuzzing, and rate-limit/abuse validation are required.
- Next: deploy staging, run generated endpoint matrix against it, add OpenAPI diff and authz regression tests.
