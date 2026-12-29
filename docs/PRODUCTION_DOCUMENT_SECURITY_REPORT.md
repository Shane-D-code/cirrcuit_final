# CIRCUIT — Production Document Security Report

**Audit date:** 2026-12-28/29
**Status:** PASS for local malware scanning + validation pipeline; PARTIAL for production operations (no live object storage/AV signature automation).

## Implemented controls

| Control | Implementation | Verification |
|---|---|---|
| Filename sanitization | `sanitize_filename` in `backend/app/modules/ingestion/validators/file_validator.py` (NFKC normalize, basename-only safe display name) | ingestion validation tests |
| Format/extension/MIME consistency | Extension→format detection; declared MIME validated against allowed MIME per format; processor re-checks detected format vs stored `mime_type`/`file_extension` | ingestion validation/pipeline tests |
| Archive protection | ZIP/OOXML checks for expansion size, entry count/ratio (compression bomb), and OOXML content type vs extension | `test_ingestion_validation.py` |
| Malware scanning | `ClamAVScanner` in `backend/app/core/malware_scan.py`; scan record model/table (`malware_scan_records`, migration `0040_malware_scanning`); quarantine of infected uploads; retries/timeout; fail-closed when scanner unavailable | `test_malware_scanning.py` 7 passed |
| Real EICAR detection | ClamAV 1.5.5 local binary with signatures at temp `clamav/db`; EICAR test executed with `CLAMAV_TEST_DB` | PASS in full suite run |
| Fail-closed processing | Ingestion worker refuses to process document unless clean scan record exists when scanning enabled; production settings reject `MALWARE_SCAN_ENABLED=false` | code + tests + config validation |
| Evidence access grants | Evidence access grant routes; tenant/owner scoping tests | backend tests |
| Audit trail | Audit events for scan/processing/reviews; append-only trigger (test fixture observed DELETE blocked and uses TRUNCATE for cleanup) | tests |

## Test results

`CLAMAV_TEST_DB=/private/var/.../opencode/clamav/db backend/.venv/bin/python -m pytest app/tests/test_malware_scanning.py -q`: 7 passed (clean scan, infected/quarantine, scanner error fail-closed, retry, production config guard, real EICAR detection).

## Gaps / risks

1. **No live object storage** — default `STORAGE_BACKEND=local`; S3 path has not been exercised against real S3/MinIO credentials. Local storage is not suitable for multi-instance production without shared storage/object store.
2. **ClamAV freshness automation not verified** — local signatures were downloaded manually for testing; production needs `freshclam`/sidecar updater, monitoring of signature age, and health alerting.
3. **Resource limits / sandboxing** — no container sandbox in local environment; parser resource limits (memory/CPU) and isolated worker execution need staging validation.
4. **No independent document-security pentest** — malformed document/fuzzing and parser exploits not independently tested.
5. **OCR/document provider credentials absent** — extraction uses local libraries (PyMuPDF/parsers); no live paid OCR provider was configured or tested.

## Verdict

Document malware scanning and upload validation are implemented and verified locally including real EICAR; production document security is **NOT READY** until object storage, signature update automation, sandboxing/resource isolation, and independent security testing are completed on staging.
