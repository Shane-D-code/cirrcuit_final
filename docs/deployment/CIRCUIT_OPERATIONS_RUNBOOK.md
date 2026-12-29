# CIRCUIT Operations Runbook

**Phase:** 12 — Deployment and Production Operations  
**Status:** DOCUMENTED — not yet exercised against a live deployment

---

## 1. Service overview

- Backend: FastAPI (`app.main:app`), serves `/api/v1`.
- Frontend: React/Vite production build, served statically.
- Database: PostgreSQL 18 + PostGIS 3.7.
- Storage: local filesystem document store (`DOCUMENT_STORAGE_PATH`).
- Background: ingestion job scheduler recovers and dispatches jobs on startup (`recover_and_dispatch_jobs` lifespan).

---

## 2. Daily operational checks

| Check | Command / endpoint | Expected |
|---|---|---|
| API liveness | `GET /api/v1/health` | 200 `{"status": ...}` |
| Readiness (DB + PostGIS) | `GET /api/v1/health/ready` | 200, `postgres: ok`, `postgis: enabled` |
| Backend logs | structured JSON logs | no repeated errors |
| Failed jobs | ingestion jobs with status `FAILED` | investigate and retry |

---

## 3. Common procedures

### Start the backend (development)
```
cd backend && .venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Run migrations
```
cd backend && .venv/bin/alembic upgrade head
```

### Retry a failed job
```
POST /api/v1/ingestion/jobs/{job_id}/retry   (authenticated)
```

### Cancel a job
```
POST /api/v1/ingestion/jobs/{job_id}/cancel
```

### Reprocess a document
```
POST /api/v1/ingestion/documents/{document_id}/reprocess
```

---

## 4. Incident response

| Symptom | First response |
|---|---|
| `/health/ready` returns 503 | Check PostgreSQL is running and PostGIS extension installed; check `DATABASE_URL`. |
| Login fails | Check `JWT_SECRET_KEY`, token expiry, cookie path, user active + organisation active. |
| Upload returns 415 | Check file extension/size against `MAX_UPLOAD_BYTES` limits. |
| Jobs stuck in `QUEUED`/`RUNNING` | Check scheduler ran on startup; retry or cancel the job. |
| Cross-tenant 404 unexpected | Confirm the requesting user's organisation matches the resource's organisation. |

---

## 5. Monitoring to configure

- Application logs (structured JSON) shipped to external log store.
- Database health and connection pool.
- Job queue depth and failure rate.
- Storage free space.
- Application readiness endpoint.

## 6. Not yet done

- Alerting thresholds not configured.
- External log shipping not configured.
- No error monitoring provider integrated.
- Staging deployment not performed, so this runbook is unverified against a live environment.
