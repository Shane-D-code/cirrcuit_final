# CIRCUIT — Infrastructure Integration Report

**Infrastructure:** Docker, Docker Compose; backend container, frontend container, worker container, PostgreSQL 18 + PostGIS, Redis, Alembic migrations.  
**Deployment files:** `docker-compose.yml`, `backend/Dockerfile`, `backend/Dockerfile.worker`, `frontend/Dockerfile`, `docker/nginx/circuit.conf`.  
**CI/CD:** `.github/workflows/ci.yml` (lint, typecheck, test, security, docker-build, staging deploy, E2E, approval gate, production deploy, rollback).

## 1. Service integration status

| Connection | Mechanism | Verified |
|------------|-----------|----------|
| Frontend ↔ Backend | Axios `apiClient` with `withCredentials: true`, base URL `VITE_API_BASE_URL` (default `http://localhost:8000/api/v1`); 401 interceptor with single in-flight refresh; HttpOnly refresh cookie | VERIFIED (frontend tests pass; OpenAPI 439 ops) |
| Backend ↔ PostgreSQL | SQLAlchemy 2 sync engine (psycopg 3), connection pool (DB_POOL_SIZE/MAX_OVERFLOW/POOL_TIMEOUT/POOL_RECYCLE), session per request, transactional outbox | VERIFIED (588 backend tests against `circuit_test`) |
| Backend ↔ Redis | Redis for rate limiting, queues, caching; fail-open when unavailable | VERIFIED (Redis running locally; rate limit enforced; fail-open path tested) |
| API ↔ Background workers | `app/core/queue.py` (QueueClient), `backend/worker.py`, `app/services/job_queue_service.py`, `app/services/outbox_service.py` (transactional outbox) | PARTIALLY VERIFIED (code present; queue tables migrated; worker entrypoint exists) |
| Transactional outbox | `outbox_event` table; business transaction + outbox event persisted atomically; worker claims/processes/records delivery; duplicate-safe retry | PARTIALLY VERIFIED (schema + service present; end-to-end worker delivery test recommended) |
| Document storage | Local storage (`storage/documents`), SHA-256 checksum, original files preserved, UUID addressing | VERIFIED (ingestion tests) |
| Notifications | `notification_service.py`, `notification_template_repository.py`, email provider (stub), delivery attempts | PARTIALLY VERIFIED (stub provider; real SMTP not configured) |

## 2. Docker / Compose

- `docker-compose.yml` orchestrates backend, frontend, worker, PostgreSQL, Redis.
- `backend/Dockerfile` and `backend/Dockerfile.worker` for the API and worker processes.
- `frontend/Dockerfile` for the frontend (Vite build + serve).
- `docker/nginx/circuit.conf` for nginx reverse proxy.
- Background jobs run in independent worker processes (`backend/worker.py`), NOT in the application process (per `main.py` lifespan comment).

> Docker daemon was not available in this environment, so image builds were not exercised here. CI `docker-build` job builds all three images.

## 3. Environment configuration

- `backend/.env` (local dev) + `backend/.env.example` (template).
- `frontend/.env.example`.
- `docs/ENVIRONMENT_CONFIGURATION.md` documents required variables.

## 4. Backup & recovery

- `scripts/backup_db.sh`, `scripts/restore_verify.sh`.
- `docs/BACKUP_RECOVERY_RUNBOOK.md`, `docs/deployment/CIRCUIT_BACKUP_AND_RECOVERY.md`.
- An actual restore exercise using a disposable environment is recommended before production.

## 5. Known gaps

| Gap | Severity |
|-----|----------|
| Docker images not built in this environment (no Docker daemon) | LOW (CI builds them) |
| Restore exercise not performed against disposable environment | MEDIUM (pre-production) |
| Real email/SMTP provider not configured | LOW (stub intentional) |
| Worker outbox end-to-end delivery not load-tested | MEDIUM |
