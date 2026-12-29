# CIRCUIT Final Product Security Review

**Phase:** 11 — Security and Data Governance  
**Status:** BASELINE VERIFIED — formal P0/P1 sign-off pending  
**No unresolved P0/P1 issues known from implemented code.**

---

## 1. Authentication and session

- Argon2id password hashing; strength policy (min 12 chars, upper/lower/digit).
- Short-lived JWT access tokens (15 min default); rotating hashed refresh tokens; refresh-token reuse revokes the whole family.
- Logout revokes the refresh-token family and clears the HttpOnly cookie.
- Access token held in memory (Zustand), never in localStorage/sessionStorage.
- Session restored once at startup from the HttpOnly refresh cookie (single-flight refresh prevents token-rotation races).
- `get_current_user` validates token, user active, organisation active, and token organisation matches user organisation.
- 401 on unauthenticated / expired / invalid tokens; 403 on forbidden roles.

## 2. Transport and cookies

- Refresh cookie: HttpOnly, SameSite=Lax, secure configurable (`REFRESH_COOKIE_SECURE`), path bound to `/api/v1/auth`.
- CORS allowlist with credentials; exposed `X-Request-ID`.
- HSTS in production.
- No production secret committed; `JWT_SECRET_KEY` must be ≥32 chars and not `CHANGE_ME`; production requires `DEBUG=false` and secure cookie.

## 3. Authorisation and tenancy

- RBAC: ADMIN / ANALYST / OPERATOR / VIEWER; write endpoints require write roles; relationship verify/reject require ADMIN/ANALYST.
- Tenant isolation derived from authenticated user's organisation, never from URL/body.
- Cross-organisation reads return 404; cross-organisation writes rejected.
- Verified for: documents (GET/download 404), organisations (GET {id} 404), material concepts/definitions (org-scoped), profiles/observations (org-scoped), applications/requirements (org-scoped), suitability assessments (org-scoped), knowledge graph (nodes/relationships/facilities/processes/flows/pathways), standards, reports.
- `test_tenant_isolation_complete.py`, `test_knowledge_graph_tenant_isolation_complete.py`, `test_rbac_complete.py`, `test_graph_security.py`.

## 4. File storage and download

- Documents stored outside the frontend tree, addressed by organisation/document UUID only; no static route.
- Atomic write (temp file + rename), SHA-256 checksummed.
- Download: `Content-Disposition`, `X-Content-Type-Options: nosniff`, `Cache-Control: private, no-store`.
- File validation: signature/structure, allowed extensions (.pdf/.docx/.xlsx/.csv), per-format size limits, `.exe` → 415.
- Malware scanning: NOT implemented — documented interim mitigation required for production.

## 5. SQL and input safety

- SQLAlchemy ORM / parameterised queries; no string-interpolated SQL in application code.
- Pydantic schemas with `extra="forbid"` on write schemas (mass-assignment protection).
- Consistent JSON error envelope; input values never reflected in validation errors (passwords protected).

## 6. Error disclosure

- Generic error envelope (`error.code`, `error.message`, `error.details`, `request_id`); no stack traces to clients.
- Validation errors expose only loc/message/type.

## 7. Audit history

- Append-only audit events (registration, sign-in, profile/org updates, sign-out) with JSONB metadata.
- Database trigger rejects UPDATE/DELETE on `audit_events` (append-only enforced at DB level).

## 8. Data retention and deletion

- Document soft-delete retains stored bytes (recoverable); archive retains bytes.
- No automated data-retention or deletion policy implemented — documented gap.

## 9. Sensitive data leakage review

Reviewed and not found to leak through: logs (structured, no secrets), error responses (generic envelope), search counts, relationship counts, reports (organisation-scoped), downloads (org-scoped), API metadata, browser state (token in memory only).

## 10. Gaps / not yet implemented

- Rate limiting (documented future work).
- Email verification, password reset, MFA/SSO (documented future work).
- CSRF beyond SameSite=Lax cookie (session in memory; refresh cookie SameSite=Lax).
- Malware scanning on uploads.
- Data retention / automated deletion policy.
- Formal penetration test.

## 11. Verdict

No known unresolved P0/P1 issues from the implemented baseline. Tenant isolation, RBAC, authentication, file access and audit integrity verified by tests. Formal security sign-off (Phase 11) and the gaps above remain before controlled pilot acceptance.
