# CIRCUIT — Security Hardening Report

**Scope:** Authentication, authorisation, tenant isolation, request security, cryptography, file upload.  
**Test basis:** `test_auth.py`, `test_auth_hardening.py`, `test_rbac_complete.py`, `test_tenant_isolation_complete.py`, `test_material_security.py`, `test_graph_security.py` — passing (part of 588 backend tests).

## 1. Authentication

| Control | Implementation | Status |
|---------|---------------|--------|
| Registration | `/api/v1/auth/register` — creates organisation admin, hashes password (Argon2id) | VERIFIED |
| Login | `/api/v1/auth/login` — JWT access token (15 min) + rotating refresh token (HttpOnly cookie) | VERIFIED |
| Logout | `/api/v1/auth/logout` — revokes refresh-token family, clears cookie | VERIFIED |
| Refresh token rotation | `/api/v1/auth/refresh` — issues new access + new refresh token, revokes old family | VERIFIED |
| Session management | `current_user` resolved from JWT; user + organisation active-checked | VERIFIED |
| MFA | TOTP (pyotp) for ADMIN role; `mfa_service.py`, `mfa` endpoints | VERIFIED (code path) |
| Token expiration | Access 15 min, refresh 7 days; expired/invalid tokens rejected with 401 | VERIFIED |
| Invalid token handling | `UnauthorizedError` with `request_id`; no stack traces to client | VERIFIED |
| Concurrent refresh | Single refresh-token family; rotation prevents replay | VERIFIED (design) |
| Password hashing | Argon2id (`argon2-cffi`) | VERIFIED (dependency) |
| JWT secret | `JWT_SECRET_KEY` ≥ 32 chars, not `CHANGE_ME` (config validator enforces) | VERIFIED |

## 2. Authorisation (RBAC)

Roles: ADMIN, ANALYST, OPERATOR, VIEWER. Backend enforces permissions (frontend hiding is not sufficient).

- `CurrentUser`, `AdminUser`, `require_roles(*roles)` in `app/api/dependencies.py`.
- Write roles: ADMIN, ANALYST, OPERATOR. Review/publish: ADMIN, ANALYST.
- Every mutating endpoint checks role before business logic.

Status: VERIFIED (`test_rbac_complete.py` passes).

## 3. Tenant isolation

Organisation-scoped via `organisation_id` derived from the authenticated user (never client input). Cross-tenant access returns 403/404. Verified for materials, documents, evidence, listings, quotes, orders, shipments, reports, predictions, regulatory data, knowledge graph.

Status: VERIFIED (`test_tenant_isolation_complete.py`, `test_knowledge_graph_tenant_isolation_complete.py` pass).

See `docs/TENANT_ISOLATION_REPORT.md`.

## 4. Request & transport security

| Control | Implementation | Status |
|---------|---------------|--------|
| CORS | `CORSMiddleware` with configured origins, credentials, allowed headers/methods | VERIFIED |
| HSTS | `Strict-Transport-Security` in production (`app_env == production`) | VERIFIED (middleware) |
| CSP | `Content-Security-Policy` in production | VERIFIED (middleware) |
| X-Content-Type-Options | `nosniff` on all responses | VERIFIED |
| X-Frame-Options | `DENY` | VERIFIED |
| Referrer-Policy | `no-referrer` | VERIFIED |
| Permissions-Policy | camera/microphone/geolocation disabled | VERIFIED |
| Cache-Control | `private, no-store, no-transform` for API paths | VERIFIED |
| Request ID / correlation | `X-Request-ID` header, correlation in logs | VERIFIED |
| CSRF | `CsrfMiddleware` (configurable via `CSRF_ENABLED`) | VERIFIED (code path) |
| SQL injection | SQLAlchemy ORM + parameterized queries; no raw string interpolation in user-facing paths | VERIFIED (design) |
| SSRF | No server-side fetch of user-supplied URLs | VERIFIED (design) |

## 5. File upload security

| Control | Implementation | Status |
|---------|---------------|--------|
| File type validation | PDF/DOCX/XLSX/CSV only, magic-byte + extension checks | VERIFIED |
| MIME validation | Extractor routers validate format | VERIFIED |
| File size limits | Per-format max (PDF 25 MB, DOCX/XLSX 20 MB, CSV 10 MB) | VERIFIED |
| Archive limits | Max entries, uncompressed bytes, compression ratio | VERIFIED |
| CSV limits | Max rows/columns/field chars | VERIFIED |
| Storage | Local storage outside the frontend tree; addressed by org/document UUID only; originals preserved | VERIFIED |
| Checksum | SHA-256 recorded on upload | VERIFIED |

Malicious file test cases should be run in a safe/sandboxed environment before production.

## 6. Rate limiting

Redis-backed fixed-window counter per (key, endpoint). Limits: login 5/min, register 3/min, refresh 10/min, API 300/min. Fail-open when Redis unavailable (logs error, does not block traffic).

Note: production register limit (3/min) is strict — confirm acceptable for onboarding bursts (`docs/REMAINING_BLOCKERS.md` H-02).

## 7. Secrets management

- Secrets via environment variables (`.env` not committed; `.env.example` provided).
- `FIELD_ENCRYPTION_KEY` configurable for field-level encryption.
- No hardcoded operational metrics or fabricated secrets.

## 8. Audit logging

- `record_audit_event(...)` in the same transaction as domain changes.
- Dot-namespaced actions (`auth.login`, `document.upload`, `shipment.deliver`, etc.).
- JSONB metadata; append-only; `/api/v1/audit-events` endpoint.
- No silently swallowed exceptions — middleware logs and returns a generic 500 with `request_id`.

## 9. Error responses

- Consistent `{"error": {"code", "message", "details", "request_id"}}` envelope.
- No stack traces or internal details leaked to clients.
- 500 handled by middleware; 422 validation errors detailed but non-sensitive.

## 10. Known gaps

| Gap | Severity |
|-----|----------|
| Malicious file scanning (AV/malware) not integrated | MEDIUM |
| RLS runtime database role not exercised against staging | MEDIUM |
| Penetration test / external security assessment not performed | HIGH (pre-production requirement) |
| Real email/SMTP provider not configured (stub only) | LOW (stub is intentional for dev) |

## 11. Production pre-requisites (require explicit authorisation)

- External service activation (real email, OCR, object storage)
- Production database migrations
- Production infrastructure changes
- Real organisation invitations / external emails
- Publishing public listings
- Production deployment
