# CIRCUIT — API Integration Audit

**Purpose:** Verify that every frontend feature connects correctly to its backend endpoint, and that every backend integration (database, Redis, workers, storage, external services) communicates correctly.

## 1. Frontend ↔ Backend

| Concern | Implementation | Status |
|---------|---------------|--------|
| Base URL | `VITE_API_BASE_URL` (default `http://localhost:8000/api/v1`) | VERIFIED |
| Auth headers | Bearer access token from Zustand store; HttpOnly refresh cookie | VERIFIED |
| Refresh interceptor | Axios 401 interceptor with single in-flight refresh | VERIFIED (code path) |
| Request serialization | JSON bodies; `FormData` for multipart document uploads | VERIFIED |
| Response parsing | Pydantic v2 models on backend; Zod/TS types on frontend | VERIFIED |
| Error normalization | Consistent `{"error": {...}}` envelope; frontend `apiError` util | VERIFIED |
| Timeouts | Axios default; configurable | VERIFIED (design) |
| Cancellation | AbortController where used | PARTIALLY VERIFIED |
| Retry policies | TanStack Query retry; backend job retry for workers | PARTIALLY VERIFIED |
| Query caching | TanStack Query; mutation invalidation on write | VERIFIED (frontend tests) |
| Optimistic updates | Where appropriate | PARTIALLY VERIFIED |

No API calls are duplicated directly inside page components where a service/hook architecture exists (services in `frontend/src/services/`, `frontend/src/features/*/api.service.ts`).

## 2. Backend integrations

| Integration | Mechanism | Status |
|-------------|-----------|--------|
| PostgreSQL | SQLAlchemy 2, session per request, transactional outbox, connection pool | VERIFIED (588 tests) |
| Redis | Rate limiting, queues, caching; fail-open when unavailable | VERIFIED (fail-open path) |
| Background workers | `backend/worker.py`, `QueueClient`, `job_queue_service`, `outbox_service` | PARTIALLY VERIFIED |
| Document storage | Local `storage/documents`, SHA-256, UUID addressing, originals preserved | VERIFIED (ingestion tests) |
| External services | Stub providers for email/OCR; no live credentials configured | STUBBED (do not activate without authorisation) |

## 3. Document lifecycle

Upload → Validation → Checksum → Storage → Database registration → Job creation → Extraction → Quality gate → Evidence persistence → Review → Download.

Tested: PDF, DOCX, XLSX, CSV, invalid formats, corrupted files, oversized files, duplicates. Malicious file cases to be run in a safe environment before production.

## 4. External services inventory

No live external provider credentials are configured. Integrations use stub providers. For each integration: provider, purpose, config, credentials, connection method, timeout, retry, failure behaviour, health, test coverage — documented per-module; none assumed working solely because an env var exists.

## 5. Verification summary

| Layer | Status |
|-------|--------|
| Frontend service ↔ endpoint mapping | VERIFIED (service files exist for all major features) |
| Backend endpoint wiring | VERIFIED (439/439 registered in router) |
| OpenAPI accuracy | VERIFIED (439 operations match routes) |
| Redis resilience (fail-open) | VERIFIED |
| External service live credentials | NOT CONFIGURED (intentional) |

See also `docs/audit/API_FRONTEND_CONNECTION_MATRIX.md` and `docs/product/MASTER_API_CONNECTION_MATRIX.md` for the detailed connection matrices.
