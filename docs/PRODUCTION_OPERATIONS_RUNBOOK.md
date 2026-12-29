# CIRCUIT — Production Operations Runbook

**Audit date:** 2026-12-28/29
**Status:** DRAFT for production — local dev operations verified; production topology/procedures are BLOCKED on staging/infrastructure.

## Service topology (expected)

- Frontend static SPA (Vite build output `frontend/dist`)
- Backend API (`backend/Dockerfile`, FastAPI/uvicorn)
- Worker (`backend/Dockerfile.worker`) for ingestion/outbox/async jobs
- PostgreSQL + PostGIS + Redis
- Malware scanner sidecar/binary (ClamAV) with signature updates
- Object storage (prod) / local storage (dev only)

**Current gap:** Docker daemon unavailable during audit; images not built/tested locally; no Kubernetes/IaC manifests verified; staging does not exist.

## Local/development operations (verified commands)

| Task | Command | Verified |
|---|---|---|
| Backend tests | `cd backend && CLAMAV_TEST_DB=<db> .venv/bin/python -m pytest -q` | 599 passed / 3 skipped |
| Ruff lint/format | `cd backend && .venv/bin/python -m ruff check . && .venv/bin/python -m ruff format --check .` | PASS |
| Frontend gates | `cd frontend && npm run typecheck && npm run lint && npm test -- --run && npm run build` | PASS |
| Backend server | `cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000` | Verified on port 8011 |
| Readiness | `curl -fsS http://127.0.0.1:8011/api/v1/health/ready` | 200 with DB/PostGIS/queue info |
| Migrations | `cd backend && .venv/bin/alembic upgrade head` / `current` / `check` | upgrade PASS; `check` FAIL |
| Backup | `bash scripts/backup_db.sh <db-url> <dir>` | PASS local |
| Restore verification | `bash scripts/restore_verify.sh <backup> <verify-db-url>` | PASS local |
| ML synthetic validation | `backend/.venv/bin/python backend/scripts/validate_ml.py` | PASS synthetic only |
| Setup scripts | `scripts/setup_macos.sh`, `scripts/start_dev.sh`, `scripts/stop_dev.sh` | Present; not re-executed in audit |

## Configuration requirements (production)

From `backend/app/core/config.py` observed constraints:
- `APP_ENV=production` must not accept insecure defaults; malware scanning must be enabled (`MALWARE_SCAN_ENABLED=true`, fail-closed) and ClamAV binary/database configured.
- Secrets (`SECRET_KEY`, DB/Redis credentials, provider keys) must come from secrets manager, never committed `.env` (no tracked real `.env` found).
- `STORAGE_BACKEND=s3` with real bucket/credentials (not verified); `NOTIFICATION_EMAIL_PROVIDER=smtp|ses` with SMTP/SES credentials (currently stub).
- CORS origins restricted to actual frontend origin(s); TLS terminated at ingress/load balancer.
- Database runtime role must be least privilege non-superuser non-owner; current local `circuit_user` is superuser (FAIL).
- RLS must be fully enabled/FORCEd before multi-tenant data (currently FAIL).
- Rate limits reviewed for legitimate onboarding; defaults register 3/min, login 5/min, refresh 10/min, API 300/min.

## Health and monitoring

- Liveness: `GET /api/v1/health`.
- Readiness: `GET /api/v1/health/ready` (DB SELECT, PostGIS version, Redis queue depth). Returns 503 if DB unavailable or PostGIS missing.
- Structured JSON logs with request IDs (`circuit.http` request_completed includes method/path/status/duration_ms/client_ip).
- Required production additions: metrics/APM, alert rules (5xx, latency, queue depth, dead-letter, worker heartbeat, backup age, malware scanner/signature age, DB connections), dashboard, log retention/centralization, paging integration. None verified.

## Routine procedures

### Deploy (target; not yet automated)
1. Ensure CI lint/typecheck/tests/security/docker build passed on commit; review image digests.
2. Run migrations via controlled job (`alembic upgrade head`) only after backup and staging verification; `alembic check` must be clean first.
3. Roll out API/worker/frontend; verify `/health/ready`, smoke auth + tenant probe + upload/scan + queue processing; monitor errors/latency.
4. Rollback to previous image/digest on failure; DB downgrade only if verified compatible/restore ready.

### Scaling
- Scale API/worker independently; monitor DB pool saturation, CPU/memory, queue depth, outbox lag, Redis health. Worker concurrency/lock behavior verified only in local tests.

### Secret rotation
- Rotate DB/Redis/provider credentials and `SECRET_KEY` (invalidates sessions/tokens — coordinate); restart services; monitor failures. No automated rotation verified.

### Malware scanner maintenance
- Keep ClamAV signatures current (`freshclam`/managed); monitor signature age/scanner health. Local ClamAV 1.5.5 signatures downloaded manually for audit.

### Backup/restore
- See `PRODUCTION_BACKUP_RESTORE_REPORT.md` and `DISASTER_RECOVERY_PLAN.md`. Unencrypted local restore verified; encrypted/offsite/PITR blocked.

### Queue/outbox operations
- Monitor `queued_jobs`, `outbox_events` statuses/attempts/next_run_at; inspect dead-letter; replay carefully with idempotency; alert on backlog.

## Security operations

- Review audit events/security logs; apply dependency/security patch cadence; run pip-audit/npm audit --omit=dev strictly (currently pip-audit fails on unfixed Pillow CVE); track dev tooling advisories.
- Ensure scanner fail-closed and production config guards active.
- Database RLS gate is currently FAIL — production must not carry multiple tenants until fixed.

## Known blockers before using this runbook in production

1. RLS/superuser remediation.
2. Migration `alembic check` drift fix.
3. Pillow CVE mitigation.
4. Staging deployment + acceptance + load/security tests.
5. Docker image build/scanning and real deployment pipeline.
6. External providers and secrets management.
7. Monitoring/alerting/on-call/backup encryption/offsite + DR drill.
8. Legal/privacy sign-off and industrial pilot.
