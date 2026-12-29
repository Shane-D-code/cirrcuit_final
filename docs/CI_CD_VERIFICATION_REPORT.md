# CIRCUIT — CI/CD Verification Report

**Pipeline:** `.github/workflows/ci.yml`  
**Trigger:** push / pull request to `main`

## 1. Pipeline stages

| Job | Steps | Status |
|-----|-------|--------|
| lint | checkout, setup Python 3.12, install deps, `ruff check .`, `ruff format --check`; setup Node 20, `npm ci`, `npm run lint` | BLOCKED — `ruff check .` reports 44 pre-existing non-blocking errors in newer modules (`ruff format` is clean). Frontend lint passes. |
| typecheck | checkout, setup Node 20, `npm ci`, `npx tsc --noEmit` | VERIFIED (clean locally) |
| test | PostGIS + Redis services; checkout, setup Python 3.12, install deps, `pytest` against `circuit_test`; setup Node 20, `npm ci`, `npm run test` | VERIFIED (backend 588 pass + frontend 55 pass locally with Redis running + test rate limits) |
| security | `pip-audit`, `npm audit` | NOT EXERCISED locally |
| docker-build | Buildx, build backend / worker / frontend images | NOT EXERCISED locally (no Docker daemon) |
| deploy-staging | kubectl placeholder | PLACEHOLDER |
| e2e | Playwright/Cypress placeholder | PLACEHOLDER |
| approval | manual production-approval gate | GATE |
| deploy-production | kubectl placeholder | GATE |
| health-verify | curl health endpoint | GATE |
| rollback | on failure | DOCUMENTED |

## 2. Local verification

| Command | Result |
|---------|--------|
| `backend/.venv/bin/python -m pytest app/tests/` | 588 passed, 3 skipped, 0 failed |
| `backend/.venv/bin/python -m ruff check .` | 44 errors (pre-existing) |
| `backend/.venv/bin/python -m ruff format --check .` | clean |
| `cd frontend && npm run test` | 55 passed |
| `cd frontend && npx tsc --noEmit` | clean |
| `cd frontend && npm run lint` | clean |
| `cd frontend && npm run build` | succeeds |

## 3. CI blocking issue

The `lint` job will fail on `ruff check .` until the 44 pre-existing ruff errors are resolved. Recommended fix: `ruff check --fix` (safe fixes only), then manually resolve remaining F821/F841/F811/ISC004/B008/FURB192/SIM*/B017/S110/BLE001. Do not use `--unsafe-fixes`.

## 4. Test database in CI

The CI `test` job provides PostGIS (`postgis/postgis:16-3.4`) and Redis (`redis:7.2-alpine`) service containers and sets `TEST_DATABASE_URL`/`DATABASE_URL` to `circuit_test`. The conftest rate-limit configuration (600/min in test env) ensures the suite is not throttled when Redis is available in CI.

## 5. Release gates

Production deployment requires explicit approval via the `approval` (production-approval) gate. No production deployment has been authorised or performed.
