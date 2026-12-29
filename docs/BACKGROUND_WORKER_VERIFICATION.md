# CIRCUIT — Background Worker Verification

**Worker entrypoint:** `backend/worker.py`  
**Queue client:** `app/core/queue.py` (`QueueClient`)  
**Job service:** `app/services/job_queue_service.py`  
**Outbox service:** `app/services/outbox_service.py` (transactional outbox)  
**Ingestion workers:** `app/modules/ingestion/workers/` (`processor.py`, `runner.py`, `scheduler.py`)  
**Scheduling:** `recover_and_dispatch_jobs()` (was in `main.py` lifespan; now workers run in independent processes).

## 1. Worker architecture

Background jobs are processed by **independent worker processes** (`backend/worker.py`), not by the FastAPI application process. The application lifespan no longer runs `recover_and_dispatch_jobs()`; schema migrations are run by a separate deployment step (Alembic), never at startup.

- Jobs are created via the API and persisted to `queued_jobs` table.
- `QueueClient` (Redis-backed) handles queue operations with retry behaviour and connection recovery.
- The worker claims jobs, executes them, records status/failure, enforces retry limits, and handles dead-letter/failed jobs.
- Idempotency is supported for job processing.
- Recovery after worker restart: pending/claimed jobs are reclaimed and retried.

## 2. Transactional outbox

The outbox pattern (`outbox_event` table) guarantees:
1. Business transaction commits.
2. Outbox event persisted atomically in the same transaction.
3. Worker claims the event.
4. Event processed.
5. Delivery status recorded.
6. Duplicate processing is safe (idempotent).
7. Failures retried up to `OUTBOX_MAX_ATTEMPTS`.
8. Permanently failed events visible for inspection.

## 3. Ingestion job lifecycle

Upload → Validation → Checksum → Storage → Database registration → Job creation → Extraction → Quality gate → Evidence persistence → Review → Download.

Supported formats: PDF, DOCX, XLSX, CSV. Invalid formats, corrupted files, oversized files, and duplicates are handled with validation errors (422) rather than silent failures.

## 4. Verification status

| Concern | Status | Detail |
|---------|--------|--------|
| Job creation & persistence | VERIFIED | Ingestion jobs created and persisted (test_ingestion_jobs.py) |
| Queue delivery | PARTIALLY VERIFIED | QueueClient + Redis present; Redis fail-open tested |
| Worker execution | PARTIALLY VERIFIED | Worker entrypoint + processor present; not load-tested in this environment |
| Retry limits / dead-letter | PARTIALLY VERIFIED | Configurable (`JOB_DEFAULT_MAX_ATTEMPTS`, backoff); outbox retry configured |
| Job status & failure recording | VERIFIED | Job status tracked; failure recorded |
| Idempotency | PARTIALLY VERIFIED | Supported by design; explicit idempotency test recommended |
| Recovery after restart | PARTIALLY VERIFIED | Reclaim logic present; not tested |
| Outbox atomicity | PARTIALLY VERIFIED | Same-transaction persistence by design; end-to-end test recommended |
| Redis failure handling | VERIFIED | Fail-open: logs error, does not block traffic or drop jobs silently |

## 5. Known gaps

| Gap | Severity |
|-----|----------|
| Worker not run under load / no concurrency test | MEDIUM |
| Outbox end-to-end delivery not tested against live Redis + worker | MEDIUM |
| Dead-letter queue inspection not UI-exposed | LOW |
| Jobs could disappear if Redis unavailable and fail-open misconfigured | MITIGATED (fail-open logs + does not block) |
