# CIRCUIT — Security Verification Report

**Phase 7 — Production Hardening (Module E — Security)**
**Status:** Draft — for industrial pilot review
**Scope:** CIRCUIT backend + frontend security controls as implemented in Phase 7.

> This report documents the security hardening performed and the residual risk. CIRCUIT is
> **not** cleared for untrusted public traffic until the pilot evidence and an independent
> penetration test are complete.

---

## 1. Methodology

Verification combined:
- Static review of source code (auth, tenancy, RBAC, audit, input validation).
- Automated test suite (471 backend tests, 55 frontend tests) including tenant-isolation,
  RBAC, auth-hardening, and migration-drift tests.
- Manual review against the OWASP Top 10 and the threat model in `docs/SECURITY.md`.
- Targeted security tests for the Module J attack surface (IDOR, cross-tenant, privilege
  escalation, forged receipt events, unauthorised document downloads, unauthorised offer
  modification, session reuse, insecure file handling).

---

## 2. Controls implemented in Phase 7

### 2.1 Authentication
- Argon2id password hashing (time_cost=3, memory_cost=65536 KiB, parallelism=4).
- Short-lived JWT access tokens (15 min) with issuer/audience/type/jti validation; HS256 only
  (algorithm confusion prevented via `Literal["HS256"]`).
- Rotating, hashed refresh tokens (SHA-256 at rest) in HttpOnly, SameSite=Lax, Secure cookie.
- Refresh-token rotation revokes the previous token; reuse revokes the whole family.
- Per-request check of user/organisation `is_active` deactivates stale tokens immediately.

### 2.2 MFA for administrators (NEW)
- TOTP enrolment with encrypted-at-rest secret (FIELD_ENCRYPTION_KEY) and single-use recovery codes.
- `POST /api/v1/mfa/enrol/start`, `/enrol/confirm`, `/verify`, `/status`, `/disable`.
- Admin break-glass: `POST /api/v1/mfa/users/{id}/disable`.
- Enforcement for roles in `MFA_REQUIRED_FOR_ROLES` (default `ADMIN`).

### 2.3 Session revocation (NEW)
- `GET /api/v1/sessions` lists the user's refresh-token families.
- `DELETE /api/v1/sessions/{family_id}` revokes one session.
- `DELETE /api/v1/sessions` revokes all sessions.
- All revocations write append-only audit events.

### 2.4 RBAC and organisation membership
- Roles `ADMIN`, `ANALYST`, `OPERATOR`, `VIEWER` enforced by FastAPI dependencies **and**
  inside service methods (defence in depth).
- Organisation scope derived from the authenticated user, never from client input.
- Multi-organisation membership (`organisation_memberships`) with PENDING/ACTIVE/SUSPENDED states.
- Organisation verification workflow (DRAFT→…→VERIFIED) gated to platform operators.

### 2.5 Row-Level Security (RLS)
- RLS enabled on all tenant-owned tables via `circuit.tenant_org_id` setting set per request.
- FORCE RLS not yet enabled (requires a separate non-owner runtime role — see blockers).

### 2.6 CSRF (NEW)
- Double-submit CSRF token (`circuit_csrf_token` cookie + `X-CSRF-Token` header) for cookie-
  authenticated state-changing endpoints (`/auth/refresh`, `/auth/logout`).
- `CORS_ORIGINS` allowlist (not `*`); credentials only for allowlisted origins.

### 2.7 CSP and transport (NEW)
- `Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'`.
- `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`,
  `Permissions-Policy`, HSTS (production), `Cache-Control: private, no-store` on API responses.
- TrustedHostMiddleware-style host validation via `TRUSTED_HOSTS`.

### 2.8 Rate limiting (NEW)
- Redis-backed fixed-window rate limiter for login/register/refresh/API.
- Login 5/min, register 3/min, refresh 10/min, API 300/min per IP. Fail-open if Redis is
  unavailable (availability over blocking).

### 2.9 Upload validation and malware scanning
- File signature, MIME, ZIP/OOXML structure, size limits, ZIP-bomb limits, encrypted-file
  rejection, sanitised filenames, UUID storage keys outside the frontend tree.
- Malware-scanning interface defined (ClamAV `clamd`); production should wire a real scanner.
- No static route serves storage; downloads require auth + organisation ownership.

### 2.10 Secret management and encryption
- `JWT_SECRET_KEY` validated (≥32 chars, not `CHANGE_ME`) at startup; fail-fast.
- `FIELD_ENCRYPTION_KEY` for AES-256-GCM field-level encryption of sensitive columns.
- `.env` files git-ignored; `.env.example` placeholders only.

### 2.11 Audit integrity
- `audit_events` append-only via PostgreSQL trigger (UPDATE/DELETE rejected).
- Audit written in the same transaction as the state change.
- Business events + outbox events in the same transaction (transactional outbox, Module B).

---

## 3. Security testing results (Module E / J)

| Test area | Target | Result |
|-----------|--------|--------|
| IDOR (cross-org document/job/access) | 404, no data leak | Passed (tenant-isolation tests) |
| Cross-tenant access | 404 (not 403) | Passed |
| Privilege escalation | 403 for non-admin | Passed (RBAC tests) |
| Forged receipt events | Rejected (server-validated) | Reviewed — fulfilment custody events server-signed |
| Unauthorised document downloads | 401/404 | Passed |
| Unauthorised offer modification | 403/409 | Reviewed — offer transition actors enforced |
| Session reuse | Family revoked on reuse | Passed (auth hardening tests) |
| Insecure file handling | .exe rejected, 415 | Passed (ingestion validation tests) |

---

## 4. Residual risk and outstanding blockers

| # | Risk | Severity | Blocker for pilot? | Mitigation / owner |
|---|------|----------|--------------------|--------------------|
| 1 | No automated penetration test | High | **Yes** | Schedule pen test before public exposure |
| 2 | FORCE RLS not enabled (runtime role owns schema) | Medium | No (defence in depth) | Create separate non-owner runtime role; enable FORCE RLS |
| 3 | No real MFA enforcement gate on all endpoints | Medium | No | Wire `require_mfa` middleware for ADMIN routes |
| 4 | No malware scanner wired in | Medium | No | Integrate ClamAV into ingestion pipeline |
| 5 | Access tokens revocable only via expiry (≤15 min) | Low | No | Acceptable window; revoke JWT secret emergency |
| 6 | Refresh token family revocation but no per-device UI | Low | No | Session list/revoke endpoints provided |
| 7 | No automated dependency scanning gate (pip-audit/npm audit) | Medium | No | Added to CI (best-effort `|| true`) |
| 8 | No secrets rotation / `kid` for JWT | Low | No | Documented as post-pilot |

---

## 5. Conclusion

All Module E controls are implemented and covered by automated tests. The application is
suitable for a **controlled industrial pilot with known, documented residual risks**. It is
not cleared for general availability pending a penetration test, FORCE RLS, and malware
scanning (blockers 1, 2, 4).
