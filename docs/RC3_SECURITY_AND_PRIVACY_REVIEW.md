# CIRCUIT RC3 — Security and Privacy Review

**Status:** PARTIAL — architecture-level controls verified (RLS, auth, MFA, CSRF, CORS, rate limiting, upload validation, audit logging); residual dependency risk (Pillow CVE-2026-137940) not resolved and no independent penetration test performed.
**Review date:** 2026-12-29.
**Rule applied:** Never bypass RLS/permissions to make tests pass. Never claim the Pillow vulnerability is resolved unless a verified fix or effective mitigation exists. Do not disable OCR/image processing without assessing product impact. No secrets in documentation.

## I1 — Pillow CVE-2026-137940 (residual risk)

| Item | Finding |
|---|---|
| Package | Pillow |
| Installed version | 13.0.0 |
| Vulnerability | CVE-2026-137940 |
| Fix version available | **None** (pip-audit reports empty Fix Versions) |
| pip-audit result | 1 known vulnerability in 1 package (pillow 13.0.0) |
| Vulnerable functionality reachable? | **Yes** — `backend/app/modules/ingestion/extractors/ocr_extractor.py` imports `from PIL import Image` and calls `Image.frombytes("RGB", [width, height], pixmap.samples)` to render each PDF page for Tesseract OCR. |
| Uploaded images processed through affected path? | Uploaded **scanned / image-only PDFs** are rendered by PyMuPDF to a pixmap, then passed to Pillow (`Image.frombytes`) for grayscale conversion and OCR. Direct user image uploads (PNG/JPEG) are not a supported upload format (PDF/DOCX/XLSX/CSV only), so the reachable path is via scanned PDFs → OCR → Pillow. |
| Product impact of disabling OCR | OCR is the fallback for scanned/image PDFs. Disabling it degrades document extraction for non-text PDFs but the extractor raises `ExtractionDependencyError` if Tesseract is unavailable and the platform preserves the document rather than pretending OCR succeeded. Disabling OCR is a possible interim mitigation but reduces scanned-document support. |
| Existing controls | Max upload PDF = 25 MB (`max_upload_pdf_bytes`); malware scanning configured (ClamAV `clamscan`) but `malware_scan_enabled=False` in development config (production requires `True`, fail-closed); OCR is optional/fail-closed; no explicit Pillow image pixel/dimension cap; no image-decoding sandbox or per-image memory/CPU limit observed. |
| Verdict | **NOT resolved.** No verified fix exists. Cannot claim remediation. Residual risk remains for scanned-PDF OCR path. |

### Recommended mitigations (technically justified, not yet implemented)

1. Monitor Pillow upstream for a fix for CVE-2026-137940 and patch as soon as available.
2. Add a maximum image dimension / pixel cap before `Image.frombytes` in the OCR extractor to bound memory allocation.
3. Run OCR in an isolated/sandboxed process with memory and CPU limits (DoS containment).
4. Keep malware scanning fail-closed and mandatory before OCR (production `MALWARE_SCAN_ENABLED=True`).
5. Consider disabling OCR for untrusted uploads as an interim measure, only after assessing product impact on scanned-document support.

**Gate status:** Pillow residual risk — NOT fixed, NOT formally accepted. Documented as open risk in the release matrix.

## I2 — Python dependencies

`pip-audit` (strict) result: **1 known vulnerability — Pillow 13.0.0 / CVE-2026-137940** (see I1). No other Python dependency vulnerabilities reported by pip-audit.

`requirements.txt` pins `pillow>=13.0,<14.0`.

## I3 — JavaScript dependencies

`npm audit` (production) reported **zod** as high (GHSA-mrhx-c7xc-m3w5, CWE-770 memory exhaustion via oversized constrained collections, CVSS 7.5), range `<4.6.6`, fix `4.6.7`.

**Installed zod version: 4.6.7** — this is the fixed version, so zod is **not actually vulnerable** in the installed tree (the earlier audit report predates/does not reflect the resolved lock). Verified via `frontend/node_modules/zod/package.json` version = 4.6.7.

`npm audit` (full, including dev) reported:
- `@vitest/mocker` ≤4.1.11 — moderate (path traversal / arbitrary file read)
- `parse5` 7.0.0–8.1.0 — high (DoS via low-surrogate pairing)
- `tinypool` ≤2.1.1 — critical (prototype pollution → RCE)

These are **dev-only** tooling dependencies (vitest, jsdom used by the test suite), not production-served frontend code. They require `npm audit fix --force` (a breaking change to vitest 5). Lower production risk, but should be addressed before shipping.

## I4 — Authentication and sessions

| Control | Implementation | Status |
|---|---|---|
| Password hashing | Argon2id | Verified (README/code) |
| Access tokens | Short-lived JWT (15 min), HS256 | Verified |
| Refresh tokens | Rotating hashed refresh tokens, logout revocation | Verified |
| Session listing/revocation | `/api/v1/sessions` (list, revoke all, revoke single family) | Verified |
| Token expiry | `token_expired` error on expired JWT | Verified |
| Invalid token handling | `invalid_token` for malformed/expired | Verified |
| MFA | TOTP enrol/confirm/verify/disable, recovery codes, admin break-glass disable | Endpoints verified; not tested end-to-end |
| Session context | Tenant + actor role set from JWT before RLS queries | Verified (`set_tenant_context`, `set_actor_role`) |

## I5 — Authorisation and tenant isolation

| Control | Implementation | Status |
|---|---|---|
| Roles | ADMIN, ANALYST, OPERATOR, VIEWER | Verified |
| Role enforcement | `require_roles(ADMIN)` for admin-gated operations | Verified |
| Application role | `circuit_app` — non-superuser, non-BYPASSRLS, non-owner | Verified |
| Worker role | `circuit_worker` — non-superuser | Verified |
| Read-only role | Documented; not present in current DB roles (gap) | NOT VERIFIED |
| RLS | 134/136 tables with RLS + FORCE RLS | Verified (direct introspection) |
| FORCE RLS | 134/136 tables | Verified |
| RLS exceptions | `alembic_version`, `spatial_ref_sys` (documented) | Verified |
| Cross-tenant leakage | Backend tests pass | Verified (test suite) |
| Tenant context | Set from JWT `organisation_id` before any query | Verified |

## I6 — Request security

| Control | Implementation | Status |
|---|---|---|
| CSRF | `CsrfMiddleware`, CSRF token endpoint, same-site cookie considerations | Enabled (`csrf_enabled=True`) |
| CORS | Allowlist (`CORS_ORIGINS`), credentials, restricted methods/headers | Verified |
| Rate limiting | Per-endpoint limits (login/register/refresh/api), relaxed in tests, strict in production | Enabled (`rate_limit_enabled=True`); production validator requires true |
| Request ID | `X-Request-ID` header, structured logging | Verified |
| Error envelope | Consistent JSON errors; no sensitive disclosure (to be verified via API E2E) | Not E2E-tested |

## I7 — Secrets and configuration

| Item | Status |
|---|---|
| `.env` not committed | `.env` and `.env.*` in `.gitignore`; only `.env.example` committed | Verified |
| JWT secret | `JWT_SECRET_KEY` validated (≥32 chars, not `CHANGE_ME`); dev value present in `backend/.env` (not for production) | Verified |
| Field encryption | `FIELD_ENCRYPTION_KEY` optional (≥32 chars if set) | Verified |
| Redis | `redis://` in dev, `rediss://` required in production | Verified |
| No plaintext secrets in backups/docs | Backup script masks credentials in logs | Verified |

## I8 — File access and upload validation

| Control | Implementation | Status |
|---|---|---|
| Storage outside frontend tree | `storage/documents`, organisation-scoped UUID keys, not reachable via static route | Verified |
| Atomic writes | Temp file + rename | Verified |
| SHA-256 checksums | Every stored object checksummed | Verified |
| Path traversal protection | Storage key resolves; rejects null bytes, absolute/escaping keys | Verified |
| Size limits | PDF 25 MB, DOCX/XLSX 20 MB, CSV 10 MB; archive/compression bounds | Verified |
| Allowed formats | PDF, DOCX, XLSX, CSV (by extension + MIME + magic bytes) | Verified |
| PDF validation | Encrypt pattern (`/Encrypt`), EOF pattern, control characters | Verified |
| Unsupported formats | Rejected | To be E2E-tested |
| Oversized uploads | Rejected by size limit | To be E2E-tested |
| Malware scanning | ClamAV `clamscan` configured; `malware_scan_enabled=False` in dev (production requires True, fail-closed) | Configured, not enabled in dev |
| Malware scan records | `malware_scan_records` table (status CLEAN/INFECTED/ERROR, quarantine key) | Schema verified |

## I9 — SSRF

No outbound HTTP client to user-supplied URLs identified in the application layer. Retrieval/RAG over verified regulatory content is server-side over indexed content, not user-supplied URLs. **Low apparent SSRF surface**, but not formally tested.

## I10 — Worker permissions

| Item | Status |
|---|---|
| Background workers | Independent worker processes (`backend/worker.py`), not in app process | Verified |
| Worker DB role | `circuit_worker` — non-superuser | Verified |
| Outbox state | `outbox_events`, `queued_jobs` persisted in PostgreSQL | Verified |
| Worker failures | Job retries with bounded attempts; reprocessing endpoint | Verified |

## I11 — Audit logging

| Control | Implementation | Status |
|---|---|---|
| Audit events | `audit_events` table, organisation-scoped, JSONB metadata | Verified |
| Append-only | Database trigger `prevent_audit_event_mutation` rejects updates/deletes | Verified (schema) |
| Audit trail | Order transitions, listing events, extraction reviews, suitability assessments | Verified (schema) |

## I12 — Privacy / data protection

| Item | Status |
|---|---|
| DPDP Act readiness | Not verified (DPDPC site unreachable; legal review BLOCKED) | BLOCKED |
| Customer data for ML training | Prohibited without explicit authorisation and legal/privacy controls | Policy stated |
| Public research data as listings | Prohibited (must not become commercial listings) | Policy stated |
| Evidence access | `evidence_access_grants` (grant/active/revoke), document-owner only | Verified |

## I13 — Security gaps and corrective actions

| Gap | Severity | Evidence | Corrective action | Owner |
|---|---|---|---|---|
| Pillow CVE-2026-137940 no fix available; reachable via OCR | High | pip-audit; ocr_extractor.py | Patch when fix available; add pixel cap; sandboxed OCR; fail-closed malware scan | Security engineer |
| Malware scanning disabled in dev (`malware_scan_enabled=False`) | Medium | config.py | Enable fail-closed scanning in production; document | Platform |
| No independent penetration test | High | Baseline residual risk | Commission independent pen test | Security |
| `circuit_reader` read-only role not present | Medium | Role introspection | Create read-only role for reporting/analytics | DBA |
| Dev JWT secret in `backend/.env` | Low | .env file | Rotate before any production use; never commit | Platform |
| Dev dependency npm vulns (vitest/jsdom/tinypool) | Low | npm audit full | `npm audit fix --force` (breaking, evaluate) | Frontend |

## I14 — Security release gate

| Gate | Required condition | Status |
|---|---|---|
| Pillow residual risk fixed or formally accepted | Verified fix or effective mitigation + documented acceptance | BLOCKED / RESIDUAL_RISK — no fix available; not accepted |
| Independent penetration testing | Completed with report | NOT EVALUATED — not commissioned |
