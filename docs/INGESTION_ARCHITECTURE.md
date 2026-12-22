# CIRCUIT Ingestion Architecture

**Batch 02, Prompt 01 — Industrial Document Ingestion Infrastructure**
**Status:** implemented (v0.1.0)
**Owner:** backend platform team
**Related:** `docs/ARCHITECTURE.md`, `docs/DATABASE_SCHEMA.md`, `docs/API_CONTRACTS.md`, `docs/SECURITY.md`

## 1. Purpose

This document describes CIRCUIT's industrial document ingestion infrastructure: the first layer of the
Industrial Data Ingestion Engine. It allows authenticated, organisation-scoped users to upload PDF,
DOCX, XLSX and CSV documents; validates and securely stores the originals; registers them in
PostgreSQL; and creates and tracks persisted ingestion jobs through a verify-only pipeline that
prepares documents for scientific extraction in Prompt 02.

Prompt 01 intentionally performs **no chemical or material-property extraction, no OCR, no LLM calls,
and no table parsing**. Extracted scientific content is out of scope for this batch.

## 2. Module layout

The ingestion domain lives in `backend/app/modules/ingestion/`, following the existing
API → Dependencies → Service → Repository → SQLAlchemy Model → PostgreSQL layering:

```text
app/modules/ingestion/
├── __init__.py
├── models/           # IndustrialDocument, IngestionJob, DocumentProcessingEvent + enums
├── repositories/     # tenant-scoped repositories (organisation_id in every WHERE clause)
├── services/         # IngestionService: upload, reads, archive, soft-delete, jobs, events
├── storage/          # DocumentStorage ABC + LocalDocumentStorage filesystem adapter
├── validators/       # FileValidationLimits, signature/structure/MIME/size validation
├── processors/       # BasicIngestionProcessor: verify-only ingestion pipeline (Prompt 01)
├── workers/          # IngestionJobRunner, BackgroundJobScheduler, startup recovery
├── schemas/          # Pydantic API schemas
└── tests/            # validation, storage, API and job-engine tests
```

The ingestion router is mounted under `/api/v1/ingestion` in `app/api/v1/router.py`. Ingestion models
are imported in `alembic/env.py` so Alembic autogeneration sees the new tables. Startup runs
`recover_and_dispatch_jobs()` to requeue jobs interrupted by a previous restart.

## 3. Upload architecture

### 3.1 Request flow

```
HTTP POST /api/v1/ingestion/documents (multipart/form-data)
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│ 1. Authentication & RBAC (ADMIN/ANALYST/OPERATOR roles)     │
│ 2. Stream upload to temp file while hashing (SHA-256) and   │
│    enforcing the per-format size limit while streaming      │
│ 3. File validation: extension, MIME, magic signatures,      │
│    OOXML/ZIP structure, CSV encoding, ZIP bomb limits       │
│ 4. Duplicate detection by SHA-256 within the organisation   │
│ 5. Atomic storage write (temp file + os.replace)            │
│ 6. IndustrialDocument row + IngestionJob row (QUEUED)       │
│ 7. Processing events persisted (uploaded, validated, queued)│
│ 8. Background job scheduled (FastAPI BackgroundTasks /      │
│    replaceable worker interface)                            │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Streaming and memory

Uploaded chunks are streamed to a temporary file outside the frontend tree; the SHA-256 digest is
computed incrementally and the per-format size limit is enforced while streaming. No complete
uploaded file is ever read into application memory. Temporary files are cleaned up in a `finally`
block, including on validation or storage failure (compensating delete of any stored object).

### 3.3 Storage layout

Storage lives in a directory configured by `DOCUMENT_STORAGE_PATH` (default `<project>/storage/documents`),
outside the publicly accessible frontend tree. No static HTTP route serves it. Objects are addressed
by UUID-only keys:

```text
<storage_root>/<organisation_uuid>/<document_uuid>/original
```

User-provided filenames never participate in filesystem paths; they are kept as database metadata
only. Keys are validated on resolution (UUID components, literal `original` filename, `is_relative_to`
root check) to prevent path traversal.

Writes are atomic: bytes stream to a hidden temp file in the same directory with `os.O_EXCL`, are
`fsync`-ed, then renamed into place with `os.replace`, followed by a directory fsync.

## 4. File validation engine

`app/modules/ingestion/validators/file_validator.py` validates on disk after streaming, never
trusting the filename or browser-supplied MIME type:

| Check | PDF | DOCX | XLSX | CSV |
|-------|-----|------|------|-----|
| Extension → format | ✓ | ✓ | ✓ | ✓ |
| Declared MIME vs expected | ✓ | ✓ | ✓ | ✓ |
| File signature (magic bytes) | `%PDF-` | `PK` ZIP | `PK` ZIP | text, no NUL |
| Container structure | xref + `%%EOF` | required OOXML entries | required OOXML entries | UTF-8 parseable |
| XML parts parse | — | `word/document.xml` | `xl/workbook.xml` | — |
| Encryption rejection | `/Encrypt` | ZIP flag 0x1 | ZIP flag 0x1 | — |
| Empty file | ✓ | ✓ | ✓ | ✓ |
| Size limit (streaming) | 25 MB | 20 MB | 20 MB | 10 MB |
| Archive entry count | — | 2,000 | 2,000 | — |
| Compression ratio bomb | — | 100× | 100× | — |
| Max CSV rows / columns | — | — | — | 100,000 / 256 |

Limits are configurable through `backend/.env` (`MAX_UPLOAD_PDF_BYTES`, etc.) and defaults match
the specification. Rejections return structured error codes (`file_signature_mismatch`,
`mime_type_mismatch`, `file_too_large`, `empty_file`, `encrypted_document`,
`archive_limit_exceeded`, `unsupported_file_format`, `invalid_encoding`, `malformed_document`)
with HTTP 413/415/422 as appropriate. Stack traces and filesystem paths are never returned to
clients.

## 5. Storage abstraction

`app/modules/ingestion/storage/base.py` defines the `DocumentStorage` interface:

- `build_storage_key(organisation_id, document_id)` — UUID-derived, collision-free
- `save(stream, organisation_id, document_id, max_bytes, chunk_size)` — atomic, hashed, size-limited
- `open(storage_key)` — binary read for authorised internal services
- `delete(storage_key, purge=)` — physical deletion only with `purge=True`
- `exists(storage_key)`
- `get_metadata(storage_key)` — size + SHA-256 recomputed from stored bytes
- `purge_document(organisation_id, document_id)` — explicit retention purge

`LocalDocumentStorage` implements it on the filesystem. A future S3-compatible adapter can replace it
without changing the ingestion service (`get_document_storage()` is selected by
`STORAGE_BACKEND`; only `local` is implemented).

Storage is never exposed through static HTTP routes. Downloads go through
`GET /api/v1/ingestion/documents/{document_id}/download`, which checks authentication, organisation
ownership and document status, then streams bytes with a safe `Content-Disposition` and
`X-Content-Type-Options: nosniff`.

## 6. Database models

New tables (migration `0002_ingestion`, down-revises `0001_initial`):

| Table | Purpose |
|-------|---------|
| `industrial_documents` | Document registry (one row per accepted upload) |
| `ingestion_jobs` | Persisted ingestion processing jobs |
| `document_processing_events` | Immutable ingestion lifecycle events |

### 6.1 IndustrialDocument

`id` (UUID PK), `organisation_id` (FK organisations, RESTRICT), `uploaded_by` (FK users, RESTRICT),
`original_filename`, `storage_key` (unique), `mime_type`, `detected_format` (enum PDF/DOCX/XLSX/CSV),
`file_extension`, `file_size_bytes`, `sha256_checksum` (length-64 check), `status`
(ACTIVE/ARCHIVED/DELETED), `processing_status` (UPLOADED/QUEUED/PROCESSING/COMPLETED/PARTIAL/FAILED),
`upload_source`, `document_category`, `description`, `source_reference`, `created_at`, `updated_at`,
`deleted_at` (nullable soft-delete timestamp).

Indexes: `organisation_id`, `created_at`, `sha256_checksum`, `processing_status`, `status`,
`(organisation_id, sha256_checksum)`, `(organisation_id, created_at)`, plus a partial unique index
`uq_industrial_documents_org_sha_active` on `(organisation_id, sha256_checksum) WHERE status <> 'DELETED'`
which enforces duplicate-detection semantics at the database level while allowing re-upload after
soft-delete.

Relationships: `jobs` (cascade delete), `events` (cascade delete).

### 6.2 IngestionJob

`id`, `organisation_id`, `document_id` (FK industrial_documents CASCADE), `job_type`,
`status` (QUEUED/RUNNING/COMPLETED/PARTIAL/FAILED/CANCELLED), `progress_percentage` (0–100 check),
`current_stage`, `attempt_count`, `max_attempts`, `error_code`, `error_message`, `duration_ms`,
`started_at`, `completed_at`, `created_at`, `updated_at`.

Valid state transitions are enforced by `validate_job_transition()`:
QUEUED → RUNNING/CANCELLED; RUNNING → COMPLETED/PARTIAL/FAILED/CANCELLED; FAILED → QUEUED (bounded
retry); COMPLETED/PARTIAL/CANCELLED are terminal. A completed job cannot return to RUNNING.

### 6.3 DocumentProcessingEvent

`id`, `organisation_id`, `document_id`, `job_id` (nullable, SET NULL), `event_type`, `stage`,
`message`, `event_metadata` (JSONB), `created_at`. Event types:
DOCUMENT_UPLOADED, DOCUMENT_VALIDATED, DOCUMENT_QUEUED, DOCUMENT_PROCESSING_STARTED,
DOCUMENT_PROCESSING_COMPLETED, DOCUMENT_PROCESSING_FAILED. Events are append-only and preserve the
full processing history.

All repository reads are tenant-scoped: every query filters by `organisation_id` derived from the
authenticated user's organisation, never from request parameters.

## 7. Ingestion job engine

Job creation is separated from job execution:

1. The API commits the document row and a QUEUED job row in one transaction.
2. `BackgroundJobScheduler.schedule()` enqueues execution (FastAPI background task by default;
   `INGESTION_AUTO_PROCESS=false` disables it, e.g. in tests).
3. `IngestionJobRunner.run_job()` atomically claims a QUEUED job (`FOR UPDATE SKIP LOCKED`),
   transitions it to RUNNING, executes the verify-only pipeline, and commits stage transitions:

   `VERIFY_STORAGE` → `VERIFY_METADATA` → `REGISTER_INGESTION` → `COMPLETED`.

   The Prompt 01 processor confirms the stored file exists, verifies its size and SHA-256 against
   the registry, and checks format metadata. No content extraction happens here.
4. On failure the job moves to FAILED with a safe error code; retryable errors with
   `attempt_count < max_attempts` are requeued to QUEUED (bounded, no infinite retries).
5. `recover_interrupted_jobs()` runs at startup: RUNNING jobs from a previous run are failed with
   `worker_interrupted` and requeued when attempts remain.

All state mutations use explicit transaction boundaries; a job is marked complete only after its
required operations succeed. Jobs are idempotent: re-running a terminal job is a no-op.

**Limitations of in-process execution:** background tasks run inside the FastAPI process (daemon
threads when auto-processing is on). They are suitable for this local prototype but do not survive
a hard process kill mid-job beyond the startup recovery path, offer no cross-instance
distribution, and have no backpressure. The runner/scheduler interface is deliberately narrow so a
dedicated worker (Celery/RQ/etc.) can replace it later without changing the service layer.

## 8. API contracts

All endpoints require authentication; upload/archive/delete require ADMIN/ANALYST/OPERATOR roles;
reads require any authenticated role within the same organisation.

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/v1/ingestion/documents` | POST | Upload a document (201 created, 409 duplicate) |
| `/api/v1/ingestion/documents` | GET | Paginated, filterable, searchable document list |
| `/api/v1/ingestion/documents/{id}` | GET | Document metadata + latest job |
| `/api/v1/ingestion/documents/{id}/download` | GET | Stream original bytes (ownership checked) |
| `/api/v1/ingestion/documents/{id}/archive` | POST | Archive without deleting stored bytes |
| `/api/v1/ingestion/documents/{id}` | DELETE | Soft-delete (retains stored original) |
| `/api/v1/ingestion/jobs` | GET | Organisation's jobs, paginated |
| `/api/v1/ingestion/jobs/{id}` | GET | Single job with error details |
| `/api/v1/ingestion/documents/{id}/jobs` | GET | Jobs for a document |
| `/api/v1/ingestion/documents/{id}/events` | GET | Chronological processing events |

Errors use the standard CIRCUIT envelope `{"error": {"code", "message", "details", "request_id"}}`;
stack traces and storage paths are never leaked.

## 9. Duplicate detection

Uploads are deduplicated by SHA-256 checksum **within an organisation**:

- The existing document is not overwritten and no duplicate storage is created.
- The response is HTTP 409 with the existing document's ID, filename and processing status
  (returned only to authorised callers of that organisation).
- The duplicate attempt is audited as `document.duplicate_rejected`.
- Different organisations cannot discover each other's documents through checksum lookup: every
  duplicate check is filtered by `organisation_id`.
- A soft-deleted document releases its checksum, permitting re-upload (partial unique index
  excludes `status = 'DELETED'` rows).

## 10. Tenant isolation

- Every repository method filters by `organisation_id` from the authenticated user's session.
- Download, metadata, archive and delete all resolve the document through an
  organisation-scoped lookup; other organisations receive 404 (no existence leakage).
- Storage keys contain organisation UUIDs and are validated against the storage root, so one
  organisation cannot address another's objects.
- The partial unique checksum index is scoped to `organisation_id`.

## 11. Security controls

- File extension and browser MIME type are never trusted; signatures and container structure are verified.
- ZIP bombs are rejected by entry count, uncompressed size and compression ratio.
- Password-protected/encrypted PDF and OOXML documents are rejected with a clear error.
- Original filenames are sanitised and stored only as metadata; filesystem paths use UUIDs.
- Atomic writes with temp-file + rename; temp files cleaned up on failure.
- No static route serves storage; downloads require ownership and status checks.
- Error responses contain safe codes only — no stack traces or internal paths.
- Uploads and state changes are audited (organisation, actor, action, entity, metadata).
- Rate/size limits are enforced while streaming.

Known limitation: this prototype runs on a single FastAPI instance with in-process background jobs;
production deployment should replace the scheduler with a dedicated worker and add virus scanning
and ClamAV-style content inspection.

## 12. Storage configuration

| Env var | Default | Purpose |
|---------|---------|---------|
| `STORAGE_BACKEND` | `local` | Storage adapter selection |
| `DOCUMENT_STORAGE_PATH` | `<project>/storage/documents` | Filesystem root, outside the frontend tree |
| `UPLOAD_CHUNK_SIZE_BYTES` | `1048576` | Streaming chunk size |
| `MAX_UPLOAD_PDF_BYTES` | `26214400` (25 MB) | PDF size limit |
| `MAX_UPLOAD_DOCX_BYTES` | `20971520` (20 MB) | DOCX size limit |
| `MAX_UPLOAD_XLSX_BYTES` | `20971520` (20 MB) | XLSX size limit |
| `MAX_UPLOAD_CSV_BYTES` | `10485760` (10 MB) | CSV size limit |
| `INGESTION_MAX_ATTEMPTS` | `3` | Max job attempts |
| `INGESTION_AUTO_PROCESS` | `true` | Auto-run queued jobs in-process |

## 13. Future object-storage migration

The `DocumentStorage` interface is implementation-agnostic. To migrate to S3-compatible object
storage: add an adapter implementing `save`/`open`/`delete`/`exists`/`get_metadata`/`purge_document`,
select it via `STORAGE_BACKEND`, and no ingestion-service code changes are required. Atomicity and
checksum verification semantics carry over.

## 14. Prompt 02 integration points

Prompt 02 (scientific extraction) should integrate at these stable interfaces:

- `IndustrialDocument` rows (id, storage_key, sha256_checksum, detected_format) identify extractable
  documents; `processing_status = COMPLETED` marks ingestion-verified documents.
- `GET /api/v1/ingestion/documents/{id}/download` returns the original bytes for extraction.
- `DocumentProcessingEvent` provides the ingestion provenance timeline to attach extraction events to.
- `app/modules/ingestion/processors/` is where format-specific extractors (PDF text, DOCX XML,
  XLSX sheets, CSV rows) should be added, behind the same `BasicIngestionProcessor`-style interface
  used by `IngestionJobRunner`. The runner already stages jobs
  (`VERIFY_STORAGE` → `VERIFY_METADATA` → `REGISTER_INGESTION`); Prompt 02 can add an extraction
  stage between metadata verification and success registration.

## 15. Known limitations

- In-process background execution: no distributed worker, no backpressure, single-instance only.
- No virus/malware content scanning beyond format validation.
- No OCR, image analysis, or chemical extraction in this batch.
- Partial unique index allows re-upload of checksums belonging to soft-deleted documents (by design).
- Job retry is immediate (no backoff); retryable set covers storage I/O errors only in this batch.
