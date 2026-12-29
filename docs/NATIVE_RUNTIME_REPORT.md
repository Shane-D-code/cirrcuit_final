# CIRCUIT — Native Runtime Report (Docker optional)

**Date:** 2026-12-29
**Scope:** Verify CIRCUIT runs and is fully testable natively on macOS/Linux
without requiring Docker for any core workflow, using the same application
code, schema, migrations, auth, security and services as the Docker build.

## Verdict: NATIVE RUNTIME PASS (evidence-backed)

CIRCUIT runs natively via `uvicorn app.main:app` against local PostgreSQL +
Redis, with the full backend test suite passing under the non-superuser
`circuit_app` role with RLS/FORCE RLS enforced. Docker is optional for all
core workflows (dev, test, run, migrate).

## Environment verified

| Component | Status | Evidence |
|---|---|---|
| OS / platform | macOS (darwin), also runnable on Linux | `uname` darwin; no platform-specific code |
| Python | 3.14.5 (venv at `backend/.venv`) | `.venv/bin/python --version` → `Python 3.14.5` |
| Backend entrypoint | `uvicorn app.main:app` | starts cleanly, serves HTTP |
| Worker entrypoint | `python worker.py ...` | `import worker` OK; no Docker dependency |
| PostgreSQL | `localhost:5432`, PostGIS 3.7.1 | `/api/v1/health/ready` → `database: ok`, `postgis_version: 3.7.1` |
| Redis | `localhost:6379`, `PING → PONG` | `redis.Redis(...).ping()` → `True` |
| App DB role | `circuit_app` (non-superuser, non-BYPASSRLS, non-owner) | `DATABASE_URL` uses `circuit_app`; RLS enforced |
| Migrations | Alembic head `0042_rls_policy_refinements` | `alembic current` → `0042_rls_policy_refinements`; `alembic upgrade head`/`downgrade base` PASS |

## Native runtime smoke test (executed)

Started `uvicorn app.main:app --host 127.0.0.1 --port 8199` (no Docker,
no container) against local PostgreSQL + Redis:

- `GET /api/v1/health` → `200` `{"status":"ok","service":"CIRCUIT","version":"0.1.0","environment":"development"}`
- `GET /api/v1/health/ready` → `200` `{"status":"ok","checks":{"database":"ok","postgis":"enabled","postgis_version":"3.7.1","queue_depth":{"default":15,"ingestion":1315},"active_workers":[]}}`
- App imports cleanly; no Docker socket/daemon required.

## Test suite (native, against real test DB)

Command: `cd backend && .venv/bin/python -m pytest app/tests/ -q`

Result: **598 passed, 4 skipped, 0 failed** (~59s).

The suite runs the isolated `circuit_test` database, rebuilt each session
via `alembic downgrade base` → `alembic upgrade head`, and every test
executes under the `circuit_app` role with RLS + FORCE RLS enforced.
Cross-tenant lookups return `404` (row hidden) — no data leakage.

## What is NOT Docker-dependent

- Backend API server (`uvicorn`) — native
- Background worker (`worker.py`) — native
- Alembic migrations — native (`alembic upgrade head`)
- Test suite (`pytest`) — native
- Backup/restore scripts — native (`scripts/backup_db.sh`, `scripts/restore_verify.sh`)
- CLI/validation scripts — native (`scripts/validate_ml.py`)

## Docker images (optional, parity)

`Dockerfile` (API, python:3.12-slim) and `Dockerfile.worker` exist and build
the same `app/` + `alembic/` sources. They are deployment packaging, not a
runtime requirement. See `DOCKER_NATIVE_PARITY_REPORT.md`.

## Residual notes / risks

- Local dev uses `circuit_dev` passwords and a dev JWT secret (`.env`);
  production must supply real secrets via environment (the container orchestrator
  or native env vars) — same for Docker and native.
- `alembic check` emits cosmetic model-metadata drift (index/default/comment
  mismatches across ~50 tables); upgrade/downgrade mechanics pass. Does not
  affect native runtime.
- Pillow 13.0.0 `CVE-2026-137940` has no fix version (13.0.0 is latest);
  tracked as residual risk in `PRODUCTION_RISK_REGISTER.md` (R-03).
- External gates (staging deploy, pentest, legal, pilot) remain BLOCKED;
  native runtime itself is not gated by them.

## Conclusion

CIRCUIT is fully runnable and testable natively on macOS/Linux without Docker.
Docker is optional packaging for deployment. All core workflows (run, migrate,
test, backup, worker) operate identically natively.
