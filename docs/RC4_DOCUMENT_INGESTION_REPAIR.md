# RC4 document ingestion repair

## Result

**PARTIALLY_VERIFIED.** The queued steel slag PDF was present in file storage and in the database, but its queue row had been claimed by the PostgreSQL fallback and then claimed a second time in the worker. That left the durable job pending and the ingestion job at `QUEUED`. The worker now resumes a fallback-claimed row. On the repaired worker run the 24,594,021-byte PDF reached document/job `COMPLETED` and 100% progress.

The actual document is 88 pages and image-only (native text extraction found no text). Tesseract returned OCR text for 87 pages on the production path. A read-only run of the repaired semantic pipeline produced 2 material candidates and 593 measurement candidates, but most measurements were low-confidence number/prose false positives. It produced no structured tables. On visually inspected PDF page 47, the source table contained water absorption, volumetric expansion and tensile-strength values; the current default OCR/table path missed those rows. No material/property values from those candidates were persisted as verified observations. Human review is required.

## State and safety

- Persisted result: `EXTRACTED`, review status `pending`; summary reports 88 pages, OCR available, 0 tables, 0 persisted measurements, 0 extracted materials.
- `extraction_versions`, extracted properties and evidence records for this extraction: none.
- Malware scanning is disabled in the current development config. ClamAV executables exist, but the local signature directory contains no supported database; `clamscan` reports it cannot open a database. The document was **not established malware-clean**.
- No migration or data deletion was performed. The one unstarted development queue row was moved back to pending after inspection (zero attempts and no start timestamp) so the worker could process it.

## Changes

- `backend/app/core/worker.py`: distinguish Redis-delivered pending rows from rows already claimed by PostgreSQL fallback; avoid the second claim that stranded work.
- `backend/app/modules/ingestion/extraction/pipeline.py`: rebuild semantic input from OCR-updated page text, so image-only PDF OCR reaches semantic extraction.
- `backend/app/tests/test_async_processing_e2e.py`: regression for PostgreSQL-fallback claim processing.
- `backend/app/tests/test_ingestion_pipeline.py`: regression for OCR page text reaching semantic extraction.

## Coverage and limits

Verified: the actual 88-page scanned PDF can be read and processed through the queue; the job state is persisted to completion; OCR fallback reaches semantic extraction. Native extraction, OCR text and selected source pages were inspected. The OCR system does not yet safely produce verified chemical/physical properties or structured table rows from this file.

Not verified in this run: small/multi-page/large/scanned/table/invalid/duplicate/unsupported/adversarial PDF matrix, download and preview in browser, retry UI, deletion and retention controls. These require a configured malware database and browser runtime. Do not treat `COMPLETED` as extraction correctness or a clean malware verdict.

## Reproduction

```bash
cd backend
.venv/bin/pytest -q app/tests/test_async_processing_e2e.py::test_worker_processes_job_claimed_by_postgres_fallback app/tests/test_ingestion_pipeline.py
```

The complete backend suite passed on this worktree: **629 passed, 4 skipped**. The running worker used the current development environment; it emitted intermittent Redis socket timeout logs while still processing through the durable PostgreSQL fallback.
