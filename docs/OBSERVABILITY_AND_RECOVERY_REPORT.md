# CIRCUIT — Observability and Recovery Report

**Logging:** Structured logging (`circuit.app`, `circuit.http`, `circuit.ratelimit` loggers) with `request_id` correlation.  
**Health endpoints:** `GET /api/v1/health` (liveness), `GET /api/v1/health/ready` (readiness — database + PostGIS).  
**Audit events:** Append-only audit log with dot-namespaced actions, JSONB metadata, `request_id` on every response.

## 1. Observability

| Concern | Implementation | Status |
|---------|---------------|--------|
| Structured logging | JSON-structured log records with event names | VERIFIED (middleware logs every request) |
| Request IDs | `X-Request-ID` header; generated if missing/invalid; echoed on response | VERIFIED |
| Correlation IDs | `request_id_context` propagated through the request | VERIFIED |
| Health endpoint | `/api/v1/health` — service, version, environment, timestamp | VERIFIED |
| Readiness endpoint | `/api/v1/health/ready` — database `SELECT 1`, PostGIS extension version; 503 if unavailable | VERIFIED |
| Liveness | Implicit via health endpoint + process | VERIFIED |
| Worker health | Worker entrypoint `backend/worker.py` | PARTIALLY VERIFIED (entrypoint exists; no dedicated health endpoint) |
| Database health | Readiness check queries `pg_extension` for PostGIS | VERIFIED |
| Redis health | Rate limiter fail-open logs `rate_limit_redis_failed` | PARTIALLY VERIFIED (failure path logged; no explicit Redis health endpoint) |
| Queue health | Outbox + queued_jobs delivery status recorded | PARTIALLY VERIFIED |
| Error tracking | Middleware catches unhandled exceptions, logs exception, returns generic 500 with `request_id` | VERIFIED |
| Audit events | `/api/v1/audit-events` lists recent events per organisation | VERIFIED |
| Metrics | No dedicated metrics endpoint (Prometheus) instrumented | GAP |
| Alerting | No alerting rules configured | GAP |
| OpenTelemetry | `OTEL_*` settings present, `OTEL_ENABLED=false` by default | CONFIGURED, not enabled |

## 2. Recovery

| Concern | Implementation | Status |
|---------|---------------|--------|
| Database backup | `scripts/backup_db.sh` | PRESENT (not exercised) |
| File storage backup | `storage/documents` (local) | PRESENT (not exercised) |
| Recovery exercise | `scripts/restore_verify.sh` | PRESENT (not executed against disposable env) |
| Recovery point / time | Not measured | GAP |
| Data integrity after restore | Not verified | GAP |
| Incident response | `docs/INCIDENT_RESPONSE_RUNBOOK.md` | PRESENT |
| Fail-safe behaviour | Rate limiter fails open; middleware returns 500 instead of hanging; Redis unavailable doesn't drop jobs silently | VERIFIED |

## 3. Known gaps

| Gap | Severity |
|-----|----------|
| No Prometheus metrics endpoint | MEDIUM |
| No alerting rules | MEDIUM |
| Restore exercise not performed against disposable environment | MEDIUM (pre-production) |
| Recovery point / time not measured | LOW |
| Worker health endpoint not exposed | LOW |

## 4. Pre-production requirement

Per the mission: "Perform an actual restore exercise using a disposable environment. Validate database backup, file storage backup, recovery point, recovery time, data integrity after restore." This has not yet been executed.
