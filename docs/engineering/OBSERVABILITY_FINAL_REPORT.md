# Observability Final Report

## 1. Structured Logging

The backend uses structured JSON logging via `app/core/logging.py` (`JsonFormatter`). Each log line includes:

| Field | Description |
|-------|-------------|
| `timestamp` | ISO 8601 timestamp |
| `level` | Log level (INFO, WARNING, ERROR, etc.) |
| `logger` | Logger name (e.g., `circuit.ingestion.service`) |
| `message` | Log message |
| `event` | Event type |
| `request_id` | Correlated request ID |
| Extra fields | Context-specific fields (job_id, document_id, etc.) |

Logs are written to stdout as single-line JSON, suitable for log shipping agents (Fluentd, Vector, etc.).

### Sensitive Data Protection

Logs do NOT include:
- Passwords
- Access tokens / refresh tokens
- Cookies
- Secrets
- Raw industrial document content
- Personal information

## 2. Request Tracing

### Request ID Generation

`app/core/middleware.py` (`RequestContextMiddleware`):
- Generates a `X-Request-ID` header when absent from the request
- Echoes the request ID back in the response
- All logs emitted during request processing include the `request_id` field
- Request IDs are propagated to related error logs via `request_failed` logging

### Traceability

Operators can use `X-Request-ID` to:
- Correlate API requests with backend log entries
- Investigate failed API operations end-to-end
- Trace a request through ingestion, extraction, and orchestration stages

## 3. Job Observability

The ingestion job system (`app/modules/ingestion/`) provides observability for operators:

| Observable | Source |
|------------|--------|
| Job state (QUEUED, RUNNING, FAILED, PARTIAL, COMPLETED) | `IngestionJob.status` |
| Processing stage | `JobStage` records |
| Progress percentage | `IngestionJob.progress_percentage` |
| Retry count | `IngestionJob.retry_count` |
| Next retry time | `IngestionJob.next_retry_at` |
| Failure category | `IngestionJob.error_code` / `error_message` |
| Cancellation state | Job status transition to CANCELLED |
| Recovery outcome | `recover_interrupted_jobs()` requeues RUNNING jobs |

Errors are logged via `logger.exception()` with `extra` context (job_id, event type) but do not expose sensitive internal information.

## 4. Health Checks

Two health endpoints are available:

| Endpoint | Description |
|----------|-------------|
| `GET /api/v1/health` | Liveness check - returns service status |
| `GET /api/v1/health/ready` | Readiness check - verifies database connectivity and PostGIS extension |

### Liveness vs Readiness

- **Liveness** (`/health`): Does NOT depend on external dependencies. Returns successfully as long as the application process is running. Will not falsely fail due to temporary dependency unavailability.
- **Readiness** (`/health/ready`): Checks database connectivity and PostGIS extension availability. Accurately reports unavailable dependencies.

The frontend `PlatformStatusCard` polls `/health/ready` every 60 seconds.

## 5. Audit Events

Audit events are recorded via `GraphReviewEvent` and `AuditEvent` models for governance-relevant actions:

| Event Type | Model |
|------------|-------|
| Authentication-sensitive changes | `AuditEvent` |
| Role changes | `AuditEvent` |
| Document lifecycle | `AuditEvent` |
| Observation review | `GraphReviewEvent` / `AuditEvent` |
| Observation supersession | `AuditEvent` |
| Application assessment changes | `AuditEvent` |
| Relationship verification | `GraphReviewEvent` |
| Relationship rejection | `GraphReviewEvent` |
| Resource flow changes | `AuditEvent` |
| Global reference data changes | `AuditEvent` |

Audit records are append-only at the application level. Database-level triggers enforce immutability where configured.

## 6. Assessment

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Logs are structured | ✅ | JSON formatter, single-line output |
| Sensitive data not logged | ✅ | Reviewed logging code; no secrets/tokens/passwords |
| Request IDs are traceable | ✅ | `RequestContextMiddleware` generates/propagates `X-Request-ID` |
| Jobs are diagnosable | ✅ | Job state, stages, progress, retry count, error codes all observable |
| Health checks accurate | ✅ | Liveness (no dep) vs Readiness (DB + PostGIS) separation |
| Governance actions auditable | ✅ | `AuditEvent` and `GraphReviewEvent` models capture governance actions |

## 7. Remaining Gaps

- No external log shipping (Prometheus, Loki, ELK, etc.) configured — documented as production requirement in `docs/SECURITY.md`
- No metrics export (Prometheus endpoint) — application-level metrics only
- No distributed tracing (OpenTelemetry/Jaeger) — request IDs provide basic correlation
- No alerting rules defined
