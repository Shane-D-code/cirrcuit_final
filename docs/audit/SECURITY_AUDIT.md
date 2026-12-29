# CIRCUIT — SECURITY AUDIT (Phase 0)

**Date:** 2026-12-27  
**Auditor:** Application Security Engineer  
**Repository:** `/Users/shantanu/Circuit`

---

## 1. Executive Summary

CIRCUIT implements a strong authentication foundation: Argon2id password hashing, short-lived JWT access tokens (15 min), rotating SHA-256-hashed refresh tokens with family revocation on reuse, HttpOnly secure cookies, organisation-scoped tenancy enforced at the service/repository layer, and an append-only audit table protected by a database trigger.

**Critical gaps:** No application-level rate limiting, no PostgreSQL Row Level Security (RLS) — tenant isolation is application-layer only, and no CSRF token mechanism (relying on SameSite=Lax cookies alone).

No existing authentication implementation was replaced or modified during this audit.

---

## 2. Authentication & Session Lifecycle

| Control | Implementation | File | Assessment |
|---|---|---|---|
| Password hashing | Argon2id (time_cost=3, memory_cost=65536, parallelism=4, hash_len=32, salt_len=16) | `backend/app/core/security.py` | **STRONG** — industry-standard parameters |
| Password verification | Constant-time compare via argon2 library | `security.py` | **STRONG** |
| Password rehash on upgrade | `password_needs_rehash()` checks on login | `auth_service.py:108` | **GOOD** — allows parameter upgrades |
| Access token | JWT HS256, 15-min expiry, issuer/audience claims, JTI, required claims | `security.py:62-81` | **STRONG** |
| Access token storage | In-memory Zustand store only (no localStorage/sessionStorage) | `frontend/src/stores/authStore.ts` | **STRONG** — XSS-resistant for token theft |
| Refresh token | Opaque random (secrets.token_urlsafe(48)), SHA-256 hashed at rest | `security.py:115-120` | **STRONG** — raw token never persisted |
| Refresh token storage | HttpOnly cookie, SameSite=Lax, secure flag in production | `api/v1/endpoints/auth.py:16-26` | **STRONG** — CSRF-resistant via HttpOnly |
| Refresh token rotation | New token on each refresh, old token revoked, `replaced_by_id` chain | `auth_service.py:203-213` | **STRONG** |
| Refresh token reuse detection | Reuse of revoked token revokes entire family + audit event | `auth_service.py:160-175` | **STRONG** |
| Logout | Revoke entire token family, clear cookie | `auth_service.py:225-247` | **STRONG** |
| Session restore | Startup restores session once from HttpOnly refresh cookie | Frontend AuthBootstrap | **GOOD** |
| Single-flight refresh | In-flight refresh promise deduplication on concurrent 401s | `frontend/src/services/api.ts:36-81` | **STRONG** — prevents token rotation races |
| Token claims | sub, org, role, type, jti, iat, exp, iss, aud — all required | `security.py:84-112` | **STRONG** |
| Token validation | Required claims enforced, type must be "access" | `security.py:92-97` | **STRONG** |
| User active check | `get_current_user` verifies `is_active` and organisation active | `dependencies.py:55-65` | **GOOD** |
| Role-based access | `require_roles()` dependency, checked per endpoint | `dependencies.py:70-81` | **GOOD** |

**Gap:** Access token lifetime (15 min) is relatively long for a high-security industrial platform. Consider reducing to 5-10 min with refresh rotation.

**Gap:** No token revocation list for access tokens (short lifetime mitigates this).

**Gap:** `last_login_at` updated on login but no failed-attempt tracking or account lockout.

---

## 3. CSRF Exposure

| Control | Implementation | Assessment |
|---|---|---|
| SameSite cookie | `samesite="lax"` on refresh cookie | **PARTIAL** — Lax protects against cross-site POST but not same-site |
| HttpOnly cookie | `httponly=True` | **STRONG** — prevents JS access to refresh token |
| CSRF token | None implemented | **GAP** — No CSRF token for state-changing operations |
| CORS | Allowlist from `CORS_ORIGINS` env, `allow_credentials=True` | **GOOD** — not wildcard |
| Referrer policy | `no-referrer` header | **GOOD** |

**Gap:** No CSRF protection token. With `SameSite=Lax`, cross-site form submissions are blocked, but same-site attacks and some cross-site techniques (e.g., via top-level navigation) may still succeed. For an industrial platform with sensitive data, consider adding CSRF tokens or `SameSite=Strict`.

**Gap:** The refresh cookie path is scoped to `/api/v1/auth` only — this limits exposure but also means the cookie isn't sent to other API paths (by design; access token is Bearer header).

---

## 4. CORS

| Setting | Value | File | Assessment |
|---|---|---|---|
| `allow_origins` | From `CORS_ORIGINS` env (default `http://localhost:5173`) | `core/config.py:39` | **GOOD** — allowlist, not wildcard |
| `allow_credentials` | `True` | `main.py:65` | Required for cookie auth |
| `allow_methods` | GET, POST, PATCH, PUT, DELETE, OPTIONS | `main.py:66` | **GOOD** |
| `allow_headers` | Authorization, Content-Type, X-Request-ID | `main.py:67` | **GOOD** |
| `expose_headers` | X-Request-ID | `main.py:68` | **GOOD** |
| `max_age` | 600 seconds | `main.py:69` | **GOOD** |
| HSTS | `max-age=63072000; includeSubDomains` in production | `middleware.py:84-87` | **GOOD** |

**Gap:** CORS origins are configured via comma-separated env var. No validation that origins use HTTPS in production.

---

## 5. Cookie Security

| Attribute | Value | File | Assessment |
|---|---|---|---|
| Name | `circuit_refresh_token` | `security.py:17` | **GOOD** — non-descriptive |
| HttpOnly | `True` | `auth.py:21` | **STRONG** |
| Secure | `refresh_cookie_secure` (False in dev, True required in prod) | `auth.py:22` | **GOOD** — production enforced by config validator |
| SameSite | `lax` | `auth.py:23` | **PARTIAL** — consider Strict |
| Path | `/api/v1/auth` | `auth.py:25` | **GOOD** — tightly scoped |
| Max-age | `refresh_token_expire_days * 24 * 60 * 60` (7 days) | `config.py:111-112` | **GOOD** |

**Gap:** `refresh_cookie_secure=False` in development — acceptable for local dev but must be True in production (enforced by config model validator).

**Gap:** No `__Host-` or `__Secure-` cookie prefix for additional isolation.

---

## 6. RBAC (Role-Based Access Control)

| Role | Permissions | File |
|---|---|---|
| `ADMIN` | All actions including org management, global resources | `endpoints/*` |
| `ANALYST` | Write access to most resources, standards review | `endpoints/*` |
| `OPERATOR` | Write access to ingestion, material intelligence, graph | `endpoints/*` |
| `VIEWER` | Read-only access | `endpoints/*` |

**Implementation pattern:**
- `require_roles(*allowed_roles)` dependency in `dependencies.py`
- Per-endpoint role checks in material_intelligence (`_require_write_role`), knowledge_graph (`_require_write_role`, `_require_review_role`), standards (`_require_write`, `_require_review`)
- Organisation-scoped: all queries filtered by `current_user.organisation_id`
- Cross-org lookups return 404 (not 403) to avoid leaking existence

**Gap:** VIEWER role has no explicit endpoint restrictions beyond write-role checks — VIEWER can read everything in their org but cannot write. This is correct.

**Gap:** No resource-level granularity within an organisation (e.g., "can read but not delete documents" for OPERATOR). OPERATOR can archive/delete documents — may be too permissive for some orgs.

---

## 7. Organisation Isolation (Tenancy)

| Aspect | Implementation | File | Assessment |
|---|---|---|---|
| Tenant derivation | From authenticated user's `organisation_id` claim/record | `dependencies.py:55-65` | **STRONG** — never from URL or body |
| Cross-org GET | Returns 404 (not 403) to avoid existence leakage | `organisation_service.py:75-80` | **GOOD** |
| Cross-org document access | `get_for_organisation()` filters by org_id | `ingestion_service.py` | **STRONG** |
| Cross-org graph access | All graph queries filtered by `organisation_id` | `knowledge_graph/services/*.py` | **STRONG** |
| Cross-org material access | Profile/concept organisation checks | `material_intelligence endpoints` | **STRONG** |
| Duplicate detection | Scoped to caller's organisation | `ingestion_service.py:204` | **STRONG** |
| Global resources | `organisation_id=NULL` visible to all orgs | `material_concepts`, `standards` | **GOOD** — documented |
| DB-level RLS | None | — | **CRITICAL GAP** — app-layer only |

**Gap:** Application-layer tenancy is well-implemented but a single bug in any service/repository could bypass it. PostgreSQL RLS should be added as defence-in-depth.

**Gap:** `material_concepts.organisation_id` is nullable — global concepts visible to all orgs. Organisation-scoped concepts are only visible to their org. This is correct but requires careful query construction (null OR match).

---

## 8. IDOR (Insecure Direct Object Reference)

| Endpoint | Protection | File | Assessment |
|---|---|---|---|
| `GET /organisations/{id}` | Org ID must match caller's org, else 404 | `organisation_service.py:75-80` | **STRONG** |
| `GET /ingestion/documents/{id}` | Filtered by `actor.organisation_id` | `ingestion_service.py:475` | **STRONG** |
| `GET /material-intelligence/profiles/{id}` | `_ensure_profile_read_access()` checks org | `material_intelligence.py:188-195` | **STRONG** |
| `GET /knowledge-graph/nodes/{id}` | `get_node(node_id, organisation_id)` | `knowledge_graph/services/graph_node_service.py` | **STRONG** |
| `GET /knowledge-graph/facilities/{id}` | `get_facility(facility_id, org_id)` | `knowledge_graph/services/facility_service.py` | **STRONG** |
| `GET /reports/{id}` | `get_report(report_id, org_id)` | `reporting/services/report_service.py` | **STRONG** |
| `GET /standards/{id}` | `get_standard(standard_id, org_id)` | `standards/services/standard_service.py` | **STRONG** |

**Gap:** `material_intelligence.py:446-449` checks `assessment.organisation_id != current_user.organisation_id` → 403. This leaks existence (403 vs 404 inconsistency with other endpoints). Should return 404 for consistency.

---

## 9. File Upload Security

| Control | Implementation | File | Assessment |
|---|---|---|---|
| File type restriction | Extension-based (PDF, DOCX, XLSX, CSV) | `validators/file_validator.py:151-160` | **GOOD** |
| File signature validation | Magic bytes checked (%PDF-, PK, etc.) | `file_validator.py:179-210, 213-363` | **STRONG** |
| MIME type validation | Declared MIME checked against allowed set | `file_validator.py:163-176` | **GOOD** |
| Size limits | Per-format max bytes from config | `config.py:48-51`, `file_validator.py` | **GOOD** |
| CSV limits | Max rows (100k), columns (256), field chars (1M) | `file_validator.py:366-424` | **GOOD** |
| Archive bomb protection | Max entries (2000), max uncompressed (150MB), compression ratio (100x) | `file_validator.py:248-300` | **STRONG** |
| Encrypted file rejection | PDF /Encrypt pattern, OOXML flag_bits & 0x1 | `file_validator.py` | **STRONG** |
| Path traversal | Storage key resolution rejects `..` and null bytes | `storage/local.py:49-59` | **STRONG** |
| Atomic write | Temp file + os.replace rename | `storage/local.py:92-122` | **STRONG** |
| SHA-256 checksum | Computed during stream, verified after storage | `ingestion_service.py:127-157, 259-267` | **STRONG** |
| Storage outside frontend tree | `PROJECT_ROOT / "storage" / "documents"` | `config.py:44` | **GOOD** |
| No static file serving | Files only via download endpoint with auth | `ingestion.py:178-208` | **GOOD** |

**Gap:** `.exe` files return 415 (unsupported media type) — verified in smoke test. Good.

**Gap:** No virus/malware scanning of uploaded files. For an industrial platform receiving documents from partners, consider ClamAV integration.

**Gap:** No file content type verification beyond signature (e.g., a PDF with embedded scripts would pass signature validation).

---

## 10. File Download Permissions

| Control | Implementation | File | Assessment |
|---|---|---|---|
| Auth required | `CurrentUser` dependency | `ingestion.py:182-188` | **STRONG** |
| Organisation isolation | `get_for_organisation(actor.organisation_id, document_id)` | `ingestion_service.py:487-491` | **STRONG** |
| Cross-org download | Returns 404 | `ingestion_service.py` | **STRONG** |
| Secure headers | `X-Content-Type-Options: nosniff`, `Cache-Control: private, no-store` | `ingestion.py:202-207` | **GOOD** |
| Content-Disposition | Sanitized filename with UTF-8 fallback | `ingestion.py:78-87` | **GOOD** |
| Streaming | Chunked read (64KB) with finally close | `ingestion.py:190-198` | **GOOD** |

**Gap:** Download of soft-deleted documents (status=DELETED) — `get_for_organisation` with `include_deleted=True` is only used for purge, not download. Download correctly returns 404 for deleted docs. Good.

**Gap:** Report PDF download (`/reports/{id}/download`) — `reports.py:123-150` uses `get_report_pdf` which should check organisation isolation. Need to verify `ReportService.get_report_pdf` enforces org scoping.

---

## 11. Audit-Event Integrity

| Control | Implementation | File | Assessment |
|---|---|---|---|
| Append-only DB trigger | `prevent_audit_event_mutation()` raises exception on UPDATE/DELETE | `0001_initial_schema.py:226-241` | **STRONG** — DB-level enforcement |
| Repository has no mutating methods | Only `add()` and `list_for_organisation()` | `audit_event_repository.py` | **STRONG** |
| Organisation ID on every event | `organisation_id` NOT NULL, FK to organisations | `audit_event.py:24-28` | **STRONG** |
| Actor tracking | `actor_user_id` with SET NULL on user delete | `audit_event.py:29-34` | **GOOD** |
| JSONB metadata | Flexible event context | `audit_event.py:39-45` | **GOOD** |
| Indexes | (organisation_id, created_at), (entity_type, entity_id), (actor_user_id) | `audit_event.py:20-22` | **GOOD** |
| Auth events logged | register, login, logout, refresh reuse, profile update, org update, document upload/download/archive/delete | Multiple services | **STRONG** |

**Gap:** `graph_review_events` has no append-only trigger. It's audit-adjacent (tracks graph node/relationship reviews) and should be similarly protected.

**Gap:** No audit event for failed login attempts (security monitoring gap).

**Gap:** No audit event for permission denials (403/404).

---

## 12. API Rate Limiting

| Control | Implementation | Assessment |
|---|---|---|
| Rate limiting | None implemented | **CRITICAL GAP** |
| Brute-force protection | No failed-attempt tracking, no account lockout | **CRITICAL GAP** |
| Endpoint throttling | No per-endpoint or per-user rate limits | **CRITICAL GAP** |

**Gap:** No rate limiting anywhere. Login endpoint is vulnerable to brute-force password guessing. Upload endpoint is vulnerable to DoS via large file uploads (though size limits help). This is identified as future work in `docs/SECURITY.md`.

**Recommendation:** Implement rate limiting via middleware (e.g., slowapi or redis-based sliding window) with different limits per endpoint type (auth: 5/min, upload: 10/min, general: 100/min).

---

## 13. Secrets Handling

| Secret | Storage | File | Assessment |
|---|---|---|---|
| `JWT_SECRET_KEY` | `backend/.env` (mode 600, git-ignored) | `config.py` | **GOOD** — validated ≥32 chars, not CHANGE_ME |
| Database password | `backend/.env` (mode 600, git-ignored) | `config.py` | **GOOD** |
| Refresh token | HttpOnly cookie, never in localStorage | `authStore.ts` | **GOOD** |
| Access token | In-memory Zustand only | `authStore.ts` | **GOOD** |

**Gap:** `backend/.env` contains `JWT_SECRET_KEY=circuit-dev-secret-key-long-enough-for-purposes` — a development secret. Must be replaced with a strong random secret in production. `make setup` generates a 64-hex random secret.

**Gap:** No secrets rotation mechanism.

**Gap:** No environment variable validation for production beyond DEBUG and REFRESH_COOKIE_SECURE.

---

## 14. Database Access Permissions

| Aspect | Implementation | Assessment |
|---|---|---|
| Database URL scheme | `postgresql+psycopg://` enforced | **GOOD** |
| Connection pooling | pool_size=5, max_overflow=10, pool_recycle=1800 | `session.py` | **GOOD** |
| Test database | `circuit_test` (must end in `_test`) | `conftest.py` | **GOOD** — isolation |
| DB user permissions | `circuit_user` — need to verify DB-level grants | — | **NEEDS_VERIFICATION** |
| RLS | None enabled | **CRITICAL GAP** |

**Gap:** Need to verify PostgreSQL role permissions for `circuit_user` — should not have superuser privileges, should only have access to needed tables.

---

## 15. Security Headers

| Header | Value | File | Assessment |
|---|---|---|---|
| `X-Content-Type-Options` | `nosniff` | `middleware.py:78` | **GOOD** |
| `X-Frame-Options` | `DENY` | `middleware.py:79` | **GOOD** |
| `Referrer-Policy` | `no-referrer` | `middleware.py:80` | **GOOD** |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` | `middleware.py:81-83` | **GOOD** |
| `Strict-Transport-Security` | `max-age=63072000; includeSubDomains` (production only) | `middleware.py:84-87` | **GOOD** |
| `X-Request-ID` | Correlation ID on all responses | `middleware.py:77` | **GOOD** |

---

## 16. Error Handling & Information Disclosure

| Control | Implementation | File | Assessment |
|---|---|---|---|
| Validation errors | Location/message/type only, no input values reflected | `exceptions.py:105-127` | **STRONG** — passwords never echoed |
| App errors | Consistent `{error: {code, message, details, request_id}}` envelope | `exceptions.py:60-73` | **GOOD** |
| 500 errors | Generic "internal_error" message, no stack trace to client | `middleware.py:52-59` | **GOOD** |
| Request ID | Correlation ID on all responses including errors | `middleware.py:29-36` | **GOOD** |
| Cross-org existence | Returns 404 not 403 | `organisation_service.py` | **GOOD** |

**Gap:** Assessment existence leaks via 403 vs 404 inconsistency (material_intelligence.py:446-449).

---

## 17. Security Findings Summary

| # | Finding | Severity | Location | Recommendation | Requires Migration |
|---|---|---|---|---|---|
| S1 | No API rate limiting | CRITICAL | All endpoints | Add rate limiting middleware (slowapi/redis) | No |
| S2 | No PostgreSQL RLS | CRITICAL | All organisation-scoped tables | Enable RLS + policies as defence-in-depth | Yes |
| S3 | No CSRF token | HIGH | `auth.py` cookie auth | Add CSRF tokens or SameSite=Strict | No |
| S4 | No failed-attempt tracking / lockout | HIGH | `auth_service.py` login | Add login attempt tracking | Yes (new table) |
| S5 | No virus scanning on upload | MEDIUM | `ingestion_service.py` upload | Integrate ClamAV or similar | No |
| S6 | Assessment 403 leaks existence | MEDIUM | `material_intelligence.py:446-449` | Return 404 for consistency | No |
| S7 | `graph_review_events` no append-only trigger | MEDIUM | `0008_batch04_knowledge_graph.py` | Add trigger like audit_events | Yes |
| S8 | `resource_flows.source_material_id` no FK | MEDIUM | `resource_flows` table | Add FK to material_concepts/material_profiles | Yes |
| S9 | `resource_flows.evidence_reference` no FK | MEDIUM | `resource_flows` table | Add FK to evidence_records | Yes |
| S10 | Float for scientific measurements | MEDIUM | `material_property_observations` | Consider Numeric type | Yes |
| S11 | Dev JWT secret in .env | MEDIUM | `backend/.env` | Rotate for production | No |
| S12 | No `deleted_at` on most tables | LOW | Most tables | Status flags acceptable | No |
| S13 | No `__Host-`/`__Secure-` cookie prefix | LOW | `auth.py` | Add cookie prefixes | No |
| S14 | Access token 15-min lifetime | LOW | `security.py` | Consider 5-10 min | No |

**Critical findings requiring immediate attention before Phase 1:** S1 (rate limiting) and S2 (RLS).
