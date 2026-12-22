# CIRCUIT Ingestion Orchestration Architecture

**Batch 02, Prompt 03 — Scientific Document Extraction Engine**

## 1. Overview

The ingestion orchestration layer manages the complete lifecycle of industrial document processing, from initial upload through scientific extraction, quality validation, and versioned persistence. It is built on top of the Batch 02 Prompt 01 ingestion infrastructure and Prompt 02 scientific extraction engine.

The orchestrator provides:

- **Persisted job state machine** with explicit state transitions
- **Stage-level execution tracking** with progress, duration, and error classification
- **Bounded retry with exponential backoff** for transient failures
- **Startup recovery** of interrupted jobs
- **Idempotent extraction creation** preventing duplicate records
- **Extraction versioning** with immutable historical results
- **Scientific quality gate** with findings and severity levels
- **Tenant isolation** across all operations
- **Cooperative cancellation** of in-progress jobs

## 2. Job State Machine

The ingestion job lifecycle uses the following states:

| State | Description |
|-------|-------------|
| `QUEUED` | Job accepted but not yet picked up by a worker |
| `RUNNING` | Job currently being processed by a worker |
| `RETRY_WAIT` | Job failed and is waiting for retry backoff |
| `COMPLETED` | Job completed successfully (terminal) |
| `PARTIAL` | Job completed with partial results (terminal) |
| `FAILED` | Job failed permanently (terminal) |
| `CANCEL_REQUESTED` | Cancellation requested, awaiting graceful stop |
| `CANCELLED` | Job cancelled (terminal) |

### State Transition Table

| From | To | Condition |
|------|-----|-----------|
| QUEUED | RUNNING | Worker claims job |
| QUEUED | CANCELLED | Cancellation requested |
| RUNNING | COMPLETED | All stages succeeded |
| RUNNING | PARTIAL | Extraction completed with quality warnings |
| RUNNING | FAILED | Permanent failure |
| RUNNING | RETRY_WAIT | Transient failure, retries remain |
| RUNNING | CANCEL_REQUESTED | Cancellation requested during processing |
| RETRY_WAIT | RUNNING | Retry backoff elapsed |
| RETRY_WAIT | CANCELLED | Cancellation requested during wait |
| FAILED | QUEUED | Manual retry |
| FAILED | RETRY_WAIT | Automatic retry (deprecated, use QUEUED) |
| CANCEL_REQUESTED | CANCELLED | Graceful stop completed |
| COMPLETED | — | Terminal state |
| PARTIAL | — | Terminal state |
| FAILED | — | Terminal state |
| CANCELLED | — | Terminal state |

Invalid transitions are rejected with `InvalidJobTransitionError`.

## 3. Processing Stages

Each job passes through the following stages, tracked as `JobStage` records:

| Stage | Description |
|-------|-------------|
| `DOCUMENT_VALIDATION` | Verify stored file integrity (checksum, size) |
| `FORMAT_EXTRACTION` | Extract content using format-specific extractor (PDF/DOCX/XLSX/CSV) |
| `TABLE_RECONSTRUCTION` | Reconstruct tables from extracted content |
| `OCR_FALLBACK` | OCR scanned/image-heavy pages |
| `SEMANTIC_EXTRACTION` | Identify materials, properties, quantities |
| `UNIT_NORMALISATION` | Normalise units to canonical forms |
| `EVIDENCE_VALIDATION` | Link measurements to provenance evidence |
| `QUALITY_GATE` | Scientific quality assessment |
| `PERSIST_EXTRACTION` | Persist results to database |

Stage transitions are persisted with timestamps, duration, attempt numbers, and error information.

## 4. Retry and Recovery

### Retry Policy

- **Retryable failures**: Transient database errors, filesystem access failures, unexpected processing errors
- **Non-retryable failures**: Unsupported format, corrupted document, password protection, invalid extraction structure
- **Maximum attempts**: Configurable (default: 3)
- **Backoff strategy**: Exponential backoff starting at 5 seconds, capped at 300 seconds
- **Retry scheduling**: Failed jobs transition to QUEUED with `next_retry_at` set; workers skip jobs whose retry time has not yet arrived

### Startup Recovery

On application startup, `recover_interrupted_jobs()`:

1. Identifies all `RUNNING` jobs from a previous process
2. Marks them as `FAILED` with error code `worker_interrupted`
3. Requeues them as `QUEUED` if retry attempts remain
4. Marks them as permanently failed if retry limit is exceeded

## 5. Idempotency and Concurrency

### Duplicate Prevention

- **Job creation**: `POST /ingestion/documents/{document_id}/extract` returns the existing active job if one exists, rather than creating a duplicate
- **Extraction results**: Each extraction creates a new `ExtractionResult` version; previous versions are preserved
- **Job claiming**: `claim_for_processing()` uses `SELECT FOR UPDATE SKIP LOCKED` to prevent concurrent execution

### Concurrency Safety

- Database-level row locking via `SELECT FOR UPDATE`
- Per-document organisation isolation on all repository queries
- Tenant-scoped repositories ensure cross-organisation access is impossible

## 6. Extraction Versioning

Each extraction run creates a new `ExtractionVersion` record:

| Field | Description |
|-------|-------------|
| `pipeline_version` | Pipeline version string |
| `extractor_versions` | JSON map of extractor versions used |
| `ocr_engine` | OCR engine name (if OCR was used) |
| `ocr_engine_version` | OCR engine version |
| `config_fingerprint` | Configuration hash for reproducibility |
| `triggered_by` | Trigger source (user/system) |
| `triggered_by_user_id` | User who triggered the extraction |
| `creation_timestamp` | When the extraction was created |
| `is_active` | Whether this is the active version |

Only one version per document is active at a time. Previous versions are preserved for historical comparison.

## 7. Scientific Quality Gate

The quality gate evaluates extraction results across multiple dimensions:

| Check | Description |
|-------|-------------|
| Extraction completed | Verifies extraction did not fail |
| Pages processed | Verifies all pages have extractable text |
| Tables reconstructed | Verifies table extraction completed |
| Materials identified | Verifies material candidates found |
| Properties have evidence | Verifies measurements link to evidence |
| Units valid | Verifies units can be normalised |
| Numeric values plausible | Checks for extreme outliers |
| OCR confidence | Verifies OCR pages have confidence scores |
| No contradictions | Detects conflicting measurements |

### Quality Outcomes

| Outcome | Description |
|---------|-------------|
| `PASS` | All checks passed, no findings |
| `PASS_WITH_WARNINGS` | Warnings found but no blocking issues |
| `NEEDS_REVIEW` | Findings requiring human review |
| `FAIL` | Fatal errors preventing use |

Each finding includes a code, severity, description, related evidence/property IDs, and whether it blocks downstream use.

## 8. API Endpoints

### Job Management

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/ingestion/jobs` | GET | List organisation jobs with pagination |
| `/api/v1/ingestion/jobs/{job_id}` | GET | Get job details |
| `/api/v1/ingestion/jobs/{job_id}/stages` | GET | Get stage-level execution history |
| `/api/v1/ingestion/jobs/{job_id}/retry` | POST | Retry a failed/partial job |
| `/api/v1/ingestion/jobs/{job_id}/cancel` | POST | Cancel a running/queued job |

### Document Extraction

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/ingestion/documents/{document_id}/extract` | POST | Start extraction |
| `/api/v1/ingestion/documents/{document_id}/reprocess` | POST | Request reprocessing |
| `/api/v1/ingestion/documents/{document_id}/extraction` | GET | Get latest extraction result |
| `/api/v1/ingestion/documents/{document_id}/extraction/history` | GET | Get versioned extraction history |
| `/api/v1/ingestion/documents/{document_id}/extraction/compare?from={id}&to={id}` | GET | Compare two extraction versions |
| `/api/v1/ingestion/documents/{document_id}/materials` | GET | Get extracted materials |
| `/api/v1/ingestion/documents/{document_id}/properties` | GET | Get extracted properties |
| `/api/v1/ingestion/documents/{document_id}/quality-findings` | GET | Get quality findings |
| `/api/v1/ingestion/documents/{document_id}/evidence/{evidence_id}` | GET | Get specific evidence record |

All endpoints require authentication and enforce organisation-level isolation.

## 9. Security and Tenant Isolation

- All repository queries filter by `organisation_id` from the authenticated user's session
- Cross-organisation job access returns 404 (no existence leakage)
- Cross-organisation extraction access is impossible
- Cross-organisation version comparison is impossible
- Retry and cancellation cannot target another organisation's jobs
- All state-changing operations enforce ADMIN/ANALYST/OPERATOR roles
- User-provided metadata cannot influence filesystem paths (UUID-based storage keys)
- Error responses contain safe codes only — no stack traces

## 10. Known Limitations

- In-process background execution: no distributed worker, single instance only
- Retry backoff is processed by the same backend instance; no cross-instance coordination
- No virus/malware content scanning beyond format validation
- Quality gate uses deterministic rules, not machine learning
- No outbox/event bus for cross-service communication
