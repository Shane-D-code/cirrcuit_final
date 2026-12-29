# CIRCUIT Deployment Guide

**Phase:** 12 — Deployment and Production Operations  
**Status:** DOCUMENTED — staging deployment NOT yet performed  
**Rule:** No cloud provider assumed; no production readiness claimed without deployment evidence.

---

## 1. Supported deployment model

CIRCUIT is a modular monolith: a FastAPI backend (Python 3.12) and a React/Vite frontend, backed by PostgreSQL 18 + PostGIS 3.7 and local filesystem document storage. It is designed to run on a single host or on containerised infrastructure you provide. No cloud provider or managed service is assumed or required.

## 2. Environments

Separate configuration for:
- Local development
- Automated testing (isolated `circuit_test` database)
- Staging
- Production

## 3. Environment configuration

Backend (`backend/.env`, git-ignored, mode 600):
- `APP_ENV`, `DEBUG`, `API_PREFIX`
- `DATABASE_URL` / `TEST_DATABASE_URL` (must use `postgresql+psycopg://`)
- `JWT_SECRET_KEY` (≥32 chars, not `CHANGE_ME`), `JWT_ALGORITHM`
- `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`
- `REFRESH_COOKIE_SECURE` (true in production)
- `FRONTEND_URL`, `CORS_ORIGINS`
- `DOCUMENT_STORAGE_PATH`, upload size limits, job config

Frontend (`frontend/.env`):
- `VITE_API_BASE_URL`, `VITE_APP_NAME`

Production additionally requires `DEBUG=false` and `REFRESH_COOKIE_SECURE=true`. No production secret may be committed to source control.

## 4. Build process

```
make build        # compile backend modules + production frontend build
make lint         # ruff check + format + eslint (zero warnings)
make typecheck    # strict TypeScript
make test         # backend pytest + frontend vitest
```

Backend: `.venv/bin/python -m compileall app`; frontend: `npm run build`.

## 5. Migration process

```
make migrate          # alembic upgrade head (development)
make migrate-test     # alembic upgrade head (test database)
```

- Never automatically apply an unreviewed destructive migration to production.
- Review migration SQL before applying to production.
- Test downgrade/upgrade on a copy of production data first.

## 6. Deployment process

1. Build backend + frontend.
2. Run test suite (backend + frontend).
3. Apply reviewed migrations to the target database.
4. Start the backend (`uvicorn app.main:app`) and serve the frontend build.
5. Run health verification (`/api/v1/health`, `/api/v1/health/ready`).
6. Smoke test: login, upload, extraction, assessment, report generation.

## 7. Health verification

- `GET /api/v1/health` — liveness.
- `GET /api/v1/health/ready` — readiness (database + PostGIS); returns 503 when a dependency is unavailable.

## 8. Rollback process

- Revert to the previous application build.
- Revert migrations only after review; destructive rollbacks require explicit approval.
- Document the rollback in the operations runbook.

## 9. Not yet done

- Staging deployment has **not** been performed.
- No CI/CD pipeline configured.
- No container image (Docker) defined.
- No cloud infrastructure provisioned.

## 10. Related documents

- `docs/deployment/CIRCUIT_OPERATIONS_RUNBOOK.md`
- `docs/deployment/CIRCUIT_BACKUP_AND_RECOVERY.md`
- `docs/security/FINAL_PRODUCT_SECURITY_REVIEW.md`
