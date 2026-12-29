# CIRCUIT — Production Deployment Guide

**Phase 7 — Production Hardening, Infrastructure and Release Readiness**
**Status:** Draft for industrial pilot
**Applies to:** CIRCUIT modular monolith (Python/FastAPI backend + React frontend)

This guide describes how to deploy CIRCUIT to a controlled real-world industrial pilot.
It assumes a single-node or small-cluster deployment with a managed PostgreSQL and object
storage where practical. It does **not** introduce unnecessary infrastructure complexity;
the modular monolith architecture is preserved.

> CIRCUIT is not claimed production-ready until the pilot evidence described in
> [docs/PILOT_READINESS.md](#pilot-readiness-report) is available. Use this guide to stand
> up the pilot environment, not to open the platform to untrusted public traffic.

---

## 1. Architecture at a glance

```
Browser (HTTPS) --> nginx reverse proxy --> FastAPI backend (modular monolith)
                                              --> PostgreSQL (managed)
                                              --> Redis (queues, rate limit, cache)
                                              --> Object storage (documents)
Backend worker (independent process) reads Redis queues, writes job state to PostgreSQL.
```

- **Backend:** one deployable unit (FastAPI). Schema migrations are run by a separate
  migration job, never by the application or workers (Module D).
- **Worker:** independent process (`python worker.py`) that claims jobs from Redis-backed
  queues and executes them with retries, exponential backoff, timeouts and dead-letter
  handling (Module A).
- **Frontend:** Vite production build served as static files from nginx/CDN.
- **Database:** PostgreSQL 18 + PostGIS 3.7. Managed offering preferred (RDS, Cloud SQL,
  AlloyDB). Application role `circuit_user` with least privilege.
- **Cache/queue:** Redis. Managed offering preferred (ElastiCache, Memorystore, Redis
  Cloud). Redis is the dispatch queue only; PostgreSQL is the source of truth for job
  state.

---

## 2. Environments

| Environment | Purpose | Backend | Frontend | DB | Notes |
|-------------|---------|---------|----------|----|-------|
| Development | Local dev | `make backend` | `make frontend` | local Postgres | Docker optional (`docker compose`) |
| Staging | Pre-production verification | Docker image | Docker image | managed/staging | Mirrors production config |
| Production (pilot) | Controlled industrial pilot | Docker image | Docker image | managed | Hardened config, TLS, secure cookies |

Promote binaries/images through the environments; do not rebuild between stages.

---

## 3. Container images

Images are defined in:

- `backend/Dockerfile` — backend (FastAPI + uvicorn)
- `backend/Dockerfile.worker` — background worker
- `frontend/Dockerfile` — frontend (Vite build served by nginx)
- `docker/nginx/circuit.conf` — reverse proxy

`docker-compose.yml` provides a local dev/staging stack (PostgreSQL, Redis, backend,
worker, frontend, proxy). In production, replace PostgreSQL/Redis with managed services
and deploy the images to your cluster.

Build and push (CI, job 6 "Docker builds"):

```bash
docker build -t registry.example.com/circuit/backend:latest -f backend/Dockerfile .
docker build -t registry.example.com/circuit/worker:latest -f backend/Dockerfile.worker .
docker build -t registry.example.com/circuit/frontend:latest -f frontend/Dockerfile .
```

---

## 4. Configuration

All configuration is environment-driven. See [docs/ENVIRONMENT_CONFIGURATION.md](#environment-configuration-guide)
for the full variable reference.

Critical production settings:

| Variable | Production value | Purpose |
|----------|------------------|---------|
| `APP_ENV` | `production` | Enables fail-fast validation |
| `DEBUG` | `false` | Disables debug output |
| `REFRESH_COOKIE_SECURE` | `true` | Secure refresh cookie |
| `REDIS_URL` | `rediss://...` | TLS to Redis in production |
| `FIELD_ENCRYPTION_KEY` | ≥32 chars | Field-level encryption |
| `JWT_SECRET_KEY` | ≥32 chars, from secret manager | JWT signing |
| `RATE_LIMIT_ENABLED` | `true` | Abuse controls |
| `CSRF_ENABLED` | `true` | Double-submit CSRF |
| `OTEL_ENABLED` | `true` (with OTLP endpoint) | Observability |

Never commit real `.env` files. `.env` files are git-ignored. Secrets must come from a
managed secret store (AWS Secrets Manager, GCP Secret Manager, Vault) in production and be
injected as environment variables at container startup.

---

## 5. Database (Module D)

### 5.1 Migrations (do not auto-run)

The application **never** runs `Base.metadata.create_all()` or auto-migrates at startup.
Schema changes are applied only through Alembic by a dedicated migration job, separate
from the application and worker deployments:

```bash
alembic upgrade head          # against DATABASE_URL (production database)
```

Run migrations **before** rolling out a new application version that depends on the new
schema, and verify with `alembic check` (no drift) afterwards.

### 5.2 Connection pooling

Pool settings are tuned via environment (`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`,
`DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`) and applied in `app/db/session.py`. Defaults are
sized for a single backend instance; adjust for your replica count so total connections
stay below the database's max_connections.

Use `pool_pre_ping` to discard dead connections. The runtime role must not own the schema
or be able to drop the append-only audit trigger (separate migration owner).

### 5.3 Backups and restore verification

- `scripts/backup_db.sh` — compressed, optionally encrypted database backup to local dir
  or object storage. Schedule daily (and before migrations).
- `scripts/restore_verify.sh` — restores a backup into a throwaway database, runs smoke
  checks (tables, PostGIS, connectivity), then drops it. Schedule weekly.

See [docs/BACKUP_RECOVERY_RUNBOOK.md](#backup-and-recovery-runbook) for the full runbook.

---

## 6. Reverse proxy (nginx)

`docker/nginx/circuit.conf` provides:

- TLS termination point (configure certificates at your ingress/load balancer).
- Security headers: HSTS, CSP, X-Content-Type-Options, X-Frame-Options, Referrer-Policy,
  Permissions-Policy.
- `Cache-Control: no-cache, no-store` on HTML.
- Routes `/api/v1/*` to the backend; serves the frontend SPA from `/usr/share/nginx/html`.
- `/healthz` liveness for load balancers.

In production, terminate TLS at the load balancer/ingress and pass `X-Forwarded-Proto`
so the backend sets Secure/HSTS correctly.

---

## 7. Deployment steps (pilot)

1. Provision managed PostgreSQL (PostGIS) and Redis.
2. Create the `circuit_user` role and `circuit` database; apply migrations (`alembic upgrade head`).
3. Generate/secrets: `JWT_SECRET_KEY`, `FIELD_ENCRYPTION_KEY`, DB password; inject via secret manager.
4. Build and push backend, worker, frontend images.
5. Deploy backend + worker with production env vars (`APP_ENV=production`, `DEBUG=false`,
   `REFRESH_COOKIE_SECURE=true`, `RATE_LIMIT_ENABLED=true`, `CSRF_ENABLED=true`).
6. Deploy frontend + nginx proxy behind TLS.
7. Verify `GET /api/v1/health` and `GET /api/v1/health/ready` return ok.
8. Run the smoke-test suite (register, login, document upload, cross-tenant 404s).
9. Obtain production approval, then declare the pilot environment live.

---

## 8. Rollback

- Application: roll back the backend/worker/frontend container image to the previous
  tag; migrations are additive and not reverted unless a schema change is explicitly
  rolled back with `alembic downgrade <revision>`.
- Database: restore from the most recent verified backup (see runbook) only as a last
  resort; prefer forward-fix.

---

## 9. Readiness before pilot

Do not declare pilot readiness until:

- [ ] Migrations apply cleanly (`alembic upgrade head`, `alembic check` no drift for new tables).
- [ ] Backups are taken and restore-verified (`scripts/restore_verify.sh`).
- [ ] Health/ready endpoints return ok behind TLS with secure cookies.
- [ ] Cross-tenant security tests pass (IDOR, privilege escalation).
- [ ] Backup restoration and incident-response procedures exercised.
- [ ] Pilot evidence (3 sellers, 3 buyers, 2 transporters, 5 traceable shipments) collected.

See the [pilot readiness report](#pilot-readiness-report) for the full checklist.
