# CIRCUIT Security

**Status:** Batch 01 foundation — local-development controls only.
**Important:** CIRCUIT is **not** claimed to be production-secure. This document lists what is
implemented, what is explicitly not implemented, and what must be completed before handling real
industrial or personal data over the internet.

## 1. Implemented safeguards

### 1.1 Credentials and password handling

- Passwords are hashed with **Argon2id** via `argon2-cffi` (`time_cost=3`, `memory_cost=65536 KiB`,
  `parallelism=4`, 32-byte hash, 16-byte salt). Raw passwords are never stored or logged.
- Password policy for registration: 12–128 characters, at least one lowercase letter, one uppercase
  letter and one digit. Login accepts any non-empty password up to 128 characters and always runs
  the same generic failure path.
- Successful login rehashes the password if Argon2 parameters have become outdated.
- Login failures return a single generic `401 invalid_credentials` message for unknown email, wrong
  password or inactive user, reducing account enumeration. The response does not set a cookie.
- Validation errors never echo submitted input values; the handler strips Pydantic's `input` field so
  passwords cannot be reflected in a response or captured in client error UI.
- No default/hardcoded accounts or credentials exist. The only test password literal lives in the
  test fixtures and has no meaning outside the isolated test database.

### 1.2 Token handling

- **Access tokens:** JWT signed with HS256 using `JWT_SECRET_KEY`. Claims include `sub`, `org`,
  `role`, `type="access"`, `jti`, `iat`, `exp`, `iss="circuit"`, `aud="circuit-api"`. Decoding
  requires all claims, validates signature, expiry, issuer, audience, token type and UUID parsing.
  Lifetime defaults to 15 minutes (`ACCESS_TOKEN_EXPIRE_MINUTES`).
- **Refresh tokens:** opaque `secrets.token_urlsafe(48)` values (384 bits of entropy), delivered only
  in an HttpOnly cookie. Only a SHA-256 hex digest is persisted (`refresh_tokens.token_hash`). Raw
  refresh tokens are never stored, logged or returned in JSON.
- **Cookie flags:** `HttpOnly`, `SameSite=Lax`, `Path=/api/v1/auth`, max-age 7 days, and `Secure`
  when `REFRESH_COOKIE_SECURE=true`. Configuration validation **requires** `Secure` in production.
- **Rotation:** each refresh locks the token row with `SELECT … FOR UPDATE`, revokes it
  (`revoked_at`, `replaced_by_id`) and issues a new token in the same family.
- **Reuse detection:** replaying a revoked token revokes all active tokens in the family and records
  `auth.refresh_token_reuse_detected`.
- **Logout:** revokes the family server-side, clears the cookie and returns `204`; idempotent.
- **Access-token storage in the browser:** in-memory Zustand only. Never written to `localStorage`,
  `sessionStorage`, IndexedDB or URLs. Axios attaches it per request; refresh is single-flight to
  prevent concurrent rotation races.
- **Server-side invalidation:** although access JWTs are stateless, every authenticated request
  reloads the user and organisation and checks `is_active`. Deactivated users/organisations are
  rejected immediately with `invalid_token`.
- **Algorithm confusion:** `JWT_ALGORITHM` is typed as `Literal["HS256"]`; token decoding uses only
  the configured algorithm, never an algorithm chosen from the token header.

### 1.3 Configuration and secrets

- `JWT_SECRET_KEY` must be ≥ 32 characters and not `CHANGE_ME`; settings validation fails at startup
  otherwise.
- Database URLs must use `postgresql+psycopg://`.
- In production, `DEBUG` must be false and `REFRESH_COOKIE_SECURE` must be true.
- `.env` files are git-ignored (`.gitignore` includes `.env`, `.env.*` with `.env.example`
  exceptions, plus service-specific files). `.env.example` files contain only placeholders.
- `scripts/setup_macos.sh` generates random local DB/JWT secrets, writes `backend/.env` with mode
  `600`, and does not print the values.
- `alembic.ini` contains no database URL; Alembic reads settings from the environment.
- No API keys, third-party tokens or cloud credentials exist in this batch.

### 1.4 Authorisation and tenant isolation

- All endpoints except health, registration, login, refresh and logout require a valid Bearer token.
- Roles: `ADMIN`, `ANALYST`, `OPERATOR`, `VIEWER`. Admin-only operations: `POST /organisations`,
  `PATCH /organisations/me`, `GET /organisations/{id}`. Role checks exist in a FastAPI dependency and
  are repeated inside `OrganisationService` (defence in depth).
- Authorisation uses the user's current database role, not the role claim copied into an access
  token, so a stale token cannot retain removed privileges.
- Organisation scope is always taken from the authenticated user record. No endpoint accepts an
  `organisation_id` in a write body.
- Cross-tenant `GET /organisations/{id}` returns `404 organisation_not_found` regardless of whether
  the target exists, avoiding existence disclosure.
- Audit-event listing is filtered to the caller's organisation.
- Request schemas forbid extra fields (`extra="forbid"`), preventing mass assignment of `role`,
  `organisation_id`, `is_active`, `is_verified`, `password_hash`, etc.

### 1.5 Phase 2: Multi-organisation authorisation and tenant isolation

- **Multi-organisation membership:** Users may belong to multiple organisations through
  `organisation_memberships` (PENDING → ACTIVE → SUSPENDED / REVOKED / EXPIRED). The active tenant
  context is derived from the membership the user has switched to, not from `users.organisation_id`
  alone.
- **Organisation switching:** Users can switch their active tenant context to any organisation where
  they hold an ACTIVE membership. Switching is validated backend-only; the frontend cannot inject a
  tenant ID.
- **Invitations:** Organisation administrators can invite users by email with a role and expiry.
  Invitation tokens are hashed at rest (SHA-256), single-use, and time-bound. Acceptance creates an
  ACTIVE membership. Expired invitations cannot be accepted.
- **Roles enforced on the backend:** Membership creation, update, revocation, invitation management,
  verification review, permit review, and evidence access grant operations are all gated to ADMIN
  (platform operator) or organisation administrators as appropriate, enforced both by FastAPI
  dependencies and inside service methods (defence in depth). Never depend on frontend hiding.
- **Organisation verification:** DRAFT → SUBMITTED -> UNDER_REVIEW -> VERIFIED / REJECTED → SUSPENDED.
  Verification is performed only by authorised platform operators (ADMIN). Unverified organisations
  cannot access restricted Exchange capabilities (`can_access_exchange` is false unless VERIFIED).
- **Permits:** Permit expiry is checked at the service layer. Expired permits block applicable
  operations. Permit requirements are configurable by material, activity, and applicable regulation
  via `requirement_metadata` (JSONB); no legal assumptions are hardcoded.
- **Evidence access grants:** Time-bound, revocable grants of access to specific documents for
  defined parties, optionally scoped to a specific transaction. Access history is recorded through
  append-only audit events. Private laboratory reports, exact addresses, and contact information are
  not exposed by default.

### 1.6 Row-Level Security (RLS) — defence in depth

- RLS is enabled on all tenant-owned tables: `organisations`, `users`, `organisation_memberships`,
  `organisation_invitations`, `evidence_access_grants`, `permits`, `facilities`,
  `industrial_documents`, `ingestion_jobs`, `document_processing_events`, `audit_events`.
- Tenant context is derived from the authenticated membership via the `circuit.tenant_org_id`
  PostgreSQL setting, set transaction-scoped on each authenticated request and reset after the
  request. The frontend never supplies a tenant ID.
- Explicit SELECT/INSERT/UPDATE/DELETE policies restrict rows to the current tenant organisation.
- INSERT policies permit registration and other unauthenticated flows where no tenant context exists
  yet (context IS NULL).
- FORCE RLS is intentionally not applied yet; it requires a separate non-owner runtime role before it
  can be enabled safely (see SECURITY.md outstanding requirements).
- Cross-tenant access tests verify that a user cannot read or write another organisation's rows.

### 1.7 Injection and input handling

- All SQL goes through SQLAlchemy 2 ORM/Core expressions with bound parameters. No string-built SQL
  contains user input. Migrations use static DDL.
- Path/query/body data is typed and validated by Pydantic v2 (UUIDs, enums, email, lengths, regex
  slug, query limits).
- Error handlers do not expose SQL errors, stack traces, filesystem paths or secrets to clients.
- Server-side logs are structured JSON. Passwords, request bodies, cookies and Authorization headers
  are never logged. Exception tracebacks are logged server-side only.

### 1.6 Transport and browser boundary

- CORS is an explicit origin allowlist (`CORS_ORIGINS`), not `*`, and allows credentials only for
  those origins. Methods and request headers are restricted.
- Baseline response headers: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: no-referrer`, `Permissions-Policy` disabling camera/microphone/geolocation, and
  HSTS when `APP_ENV=production`.
- Every response has a constrained `X-Request-ID` for correlation; unsafe client-supplied IDs are
  replaced.
- The frontend renders React-escaped text by default; no `dangerouslySetInnerHTML` is used.
- The access token is not persisted in Web Storage; the refresh cookie is HttpOnly and inaccessible
  to JavaScript.

### 1.7 Auditability

- `audit_events` records actor, organisation, action, entity, JSONB metadata and UTC timestamp.
- A PostgreSQL trigger rejects `UPDATE` and `DELETE` on `audit_events`; the repository exposes only
  insert and organisation-scoped list operations.
- Audit events are written in the same transaction as the related state change, so they cannot
  silently diverge from a committed change.
- Tests verify append-only enforcement and absence of cross-tenant audit leakage.

### 1.8 Local service scripts

- `setup_macos.sh` does not suppress errors (`set -euo pipefail`) and refuses to run on non-macOS.
- `start_dev.sh` checks prerequisites, env files, running PIDs, occupied ports, and Alembic head
  before starting; it prints log tails on failure and cleans up processes it started.
- `stop_dev.sh` verifies the recorded PID's command line matches the expected CIRCUIT process before
  sending signals, so a stale PID is not used to kill an unrelated process.

## 2. Threat model summary (Batch 01 scope)

| Threat | Current mitigation | Residual risk / production requirement |
|---|---|---|
| Password database disclosure | Argon2id with per-password salt; unique 32-byte hashes | Tune Argon2 parameters to production hardware and review annually |
| Credential stuffing / brute force | Generic errors, Argon2 cost, 12-char policy | **No rate limiting, lockout, CAPTCHA or breached-password checks** — add at edge/API before exposure |
| Stolen access token (XSS) | Token in memory only, short 15-min lifetime, no Web Storage persistence | Any XSS can use the token while the page is open; add strict CSP, dependency audit, output encoding review |
| Stolen refresh token | HttpOnly/Secure/SameSite cookie, hashed at rest, rotation + reuse detection + family revocation | No device/session management UI, no absolute session cap beyond rolling expiry, no cookie `__Host-` prefix yet |
| CSRF on cookie refresh/logout | `SameSite=Lax`, CORS allowlist, POST-only state change, access token required for other operations | No anti-CSRF token; `SameSite=Lax` is the primary control. Add CSRF token or strict Origin checks for production |
| Refresh token replay from logs | Raw token never logged; only SHA-256 stored | Ensure future logging/proxies never capture cookies; add redaction tests |
| Tenant escape (IDOR) | Org scope from auth identity; 404 on mismatch; tests for org isolation | No PostgreSQL RLS yet; application bugs could still leak if a new repository omits the scope filter |
| SQL injection | ORM/Core bound parameters only | Keep migration/query review discipline; no raw SQL with user input |
| Privilege escalation | `extra="forbid"`, DB-derived role checks, admin-gated org writes, no role write endpoint | User administration/invitations not implemented; future endpoints need equivalent tests |
| Stale access token after deactivation | DB lookup checks `is_active` on user and organisation for every request | Token remains cryptographically valid but rejected while DB is reachable; no real-time revocation list needed at this scale |
| Malicious audit tampering | Append-only trigger, no update/delete API | DB owner can still drop the trigger; separate runtime role/privileges and external log shipping are production requirements |
| Unsafe document uploads | File signatures, ZIP/OOXML structure, MIME checks, size limits while streaming, encrypted-file rejection, ZIP-bomb limits, sanitised filenames, UUID storage keys outside the frontend tree | No antivirus/content scanning yet; add for production exposure |
| Storage exposure | No static route serves storage; downloads require auth + organisation ownership + status check; keys never returned to clients | Single local storage adapter; object-storage migration path documented in INGESTION_ARCHITECTURE.md |
| Ingestion job escape | Tenant-scoped job rows, `FOR UPDATE SKIP LOCKED` claiming, bounded retries, startup recovery of interrupted jobs | In-process background execution; replace with a dedicated worker before multi-instance deployment |
| XSS in frontend | React escaping, no raw HTML injection, strict TS/ESLint | No CSP header yet; Swagger UI uses CDN assets and needs CSP review before public exposure |
| Clickjacking | `X-Frame-Options: DENY` | Add `frame-ancestors` via CSP |
| MITM / insecure transport | Local HTTP only in development | TLS termination, HSTS preload, secure cookies, no plain HTTP in production are mandatory |
| Dependency supply chain | Lockfile committed; small dependency set | No automated `pip-audit`/`npm audit`/Dependabot gate in CI yet |
| Error leakage | Sanitised envelope, stack traces only server-side, no input echo | Review logs for sensitive fields whenever new modules log domain data |

## 3. Outstanding production-hardening requirements

Do not expose this build to untrusted networks until the following are addressed:

1. **TLS and secure cookies:** deploy behind HTTPS, set `APP_ENV=production`,
   `REFRESH_COOKIE_SECURE=true`, `DEBUG=false`, HSTS, and consider a `__Host-` cookie name/prefix.
2. **Secret management:** move `JWT_SECRET_KEY` and DB credentials out of `.env` into a managed
   secret store; support key rotation and a `kid` header for JWT rollover.
3. **Rate limiting and abuse controls:** limit login/register/refresh per IP and account, add
   lockout/backoff and monitoring/alerting. Consider breached-password screening.
4. **CSRF hardening:** add an anti-CSRF token (double-submit or synchronised) or enforce strict
   `Origin`/`Referer` checks on cookie-authenticated endpoints; review `SameSite` and cookie prefix.
5. **Content Security Policy:** serve the SPA with a restrictive CSP (`default-src 'self'`,
   `frame-ancestors 'none'`, `object-src 'none'`, etc.) and self-host or allowlist Swagger UI assets.
   Add `X-Permitted-Cross-Domain-Policies` and review caching headers (`Cache-Control: no-store` on
   authenticated/API responses).
6. **Account lifecycle:** email verification, password reset, admin user invitations, role
   management UI with audit, MFA/SSO for administrators, and session/device management.

## 4. Material Intelligence Security

### 4.1 Organisation isolation

- All material intelligence endpoints enforce organisation scoping. Queries include the
  caller's `organisation_id` derived from the authenticated user. Cross-organisation access
  returns `404 organisation_not_found` to avoid existence leakage.
- Material profiles and observations are scoped to the authenticated user's organisation.
- Global reference (`GLOBAL_REFERENCE`) profiles are read-only for ordinary tenant users
  (VIEWER role). Write access (CREATE, UPDATE) requires `ANALYST` or `ADMIN` role.
- Facility and batch profiles are scoped to the associated facility/reference and are not
  accessible across organisations.

### 4.2 Role-based access control for material intelligence

| Operation | VIEWER | ANALYST | OPERATOR | ADMIN |
|---|---|---|---|---|
| `GET /profiles` | ✓ (own org only) | ✓ (own org only) | ✓ (own org only) | ✓ (all orgs) |
| `POST /profiles` | ✗ | ✓ | ✓ | ✓ |
| `GET /profiles/{id}` | ✓ (own org only) | ✓ (own org only) | ✓ (own org only) | ✓ (all orgs) |
| `PATCH /profiles/{id}` | ✗ | ✓ | ✓ | ✓ |
| `GET /profiles/{id}/observations` | ✓ (own org only) | ✓ (own org only) | ✓ (own org only) | ✓ (all orgs) |
| `POST /profiles/{id}/observations` | ✗ | ✓ | ✓ | ✓ |
| `GET /observations/{id}` | ✓ (own org only) | ✓ (own org only) | ✓ (own org only) | ✓ (all orgs) |
| `PATCH /observations/{id}/review` | ✗ | ✓ | ✓ | ✓ |
| `POST /observations/{id}/supersede` | ✗ | ✓ | ✓ | ✓ |
| `POST /observations/compare` | ✓ (own org only) | ✓ (own org only) | ✓ (own org only) | ✓ (all orgs) |
| `GET /profiles/{id}/statistics` | ✓ (own org only) | ✓ (own org only) | ✓ (own org only) | ✓ (all orgs) |
| `GET /profiles/{id}/completeness` | ✓ (own org only) | ✓ (own org only) | ✓ (own org only) | ✓ (all orgs) |

### 4.3 Provenance and evidence protection

- Evidence records and observation provenance are scoped to the organisation.
- Source documents uploaded by one organisation are not visible to another.
- `evidence_record_id` links are not exposed across organisational boundaries.
- Audit events for material intelligence operations are organisation-scoped.

### 4.4 Tenant isolation tests

- Tests verify that a user cannot access another organisation's material profiles.
- Tests verify that a user cannot access another organisation's property observations.
- Tests verify that cross-organisation comparability requests return `404`.
- Tests verify that statistics and completeness are scoped to the user's organisation.

## 5. Industrial Knowledge Graph Security (Batch 04)

### 5.1 Organisation isolation

- Every graph query enforces organisation access derived from the authenticated user's
  `organisation_id`. Client-supplied tenant IDs are never trusted.
- Cross-organisation graph lookups return `404` (not `403`) to avoid disclosing existence of
  another organisation's facilities, processes or relationships.
- Global reference nodes (`organisation_id IS NULL`) are shared read-only according to their
  permissions; ordinary users cannot modify them.

### 5.2 Role-based access control for the knowledge graph

| Operation | VIEWER | ANALYST | OPERATOR | ADMIN |
|---|---|---|---|---|
| `GET /knowledge-graph/nodes` | ✓ (own org + global) | ✓ (own org + global) | ✓ (own org + global) | ✓ (own org + global) |
| `POST /knowledge-graph/nodes` | ✗ | ✓ | ✓ | ✓ |
| `GET /knowledge-graph/relationships` | ✓ (own org) | ✓ (own org) | ✓ (own org) | ✓ (own org) |
| `POST /knowledge-graph/relationships` | ✗ | ✓ | ✓ | ✓ |
| `POST /knowledge-graph/relationships/{id}/verify` | ✗ | ✓ | ✗ | ✓ |
| `POST /knowledge-graph/relationships/{id}/reject` | ✗ | ✓ | ✗ | ✓ |
| `POST /knowledge-graph/facilities` | ✗ | ✓ | ✓ | ✓ |
| `POST /knowledge-graph/processes` | ✗ | ✓ | ✓ | ✓ |
| `POST /knowledge-graph/resource-flows` | ✗ | ✓ | ✓ | ✓ |
| `POST /knowledge-graph/pathways` | ✗ | ✓ | ✓ | ✓ |
| `POST /knowledge-graph/pathways/{id}/review` | ✗ | ✓ | ✗ | ✓ |

### 5.3 Relationship governance

- Only `ADMIN`/`ANALYST` may verify or reject relationships.
- Evidence-required relationship types (`GENERATES_BYPRODUCT`, `GENERATES_WASTE`,
  `POTENTIALLY_USED_IN`, `MEETS_CHECKED_REQUIREMENTS_FOR`, `ACTUAL_RESOURCE_TRANSFER`,
  `VERIFIED_BY`) require explicit supporting evidence or an approved human-review provenance.
- Relationship verification/rejection appends an append-only `GraphReviewEvent`.

### 5.4 Traversal security

- Bounded traversal (default depth 2, hard ceiling 10) with cycle prevention.
- Every traversal hop is organisation-checked; cyclic traversal cannot bypass access controls.
- Cross-tenant traversal is rejected (`404`).
- No raw SQL or unrestricted traversal is exposed to clients.

### 5.5 Audit

- Node creation/update/retirement, relationship creation/update/verify/reject/retire, evidence
  linking, resource-flow creation, and pathway creation/review are recorded as append-only
  `GraphReviewEvent` rows with `organisation_id`, `actor_user_id`, `action`, `entity_type`,
  `entity_id` and structured metadata.
- Historical relationships and process versions are preserved; nothing is silently overwritten.

## 6. Phase 4: Explainable matching security

### 6.1 Organisation isolation

- Match runs, results and decisions are row-level-scoped to the caller's organisation via
  `circuit.tenant_org_id`; cross-organisation reads return `404`.
- A buyer may only run matches on its own demand listings; a seller only on its own supply
  listings. Cross-organisation candidate discovery is limited to published listings of the same
  material concept and never reveals restricted buyer fields to sellers.

### 6.2 Visibility policy

- Seller responses expose only public supply/demand fields: no buyer organisation identity,
  `intended_application_id`, buyer permits or specifications, exact delivery coordinates, buyer
  distance estimates (reported as `RESTRICTED`), or buyer evidence. The suitability summary is
  redacted (application fields null, buyer property requirements empty).
- Buyer responses expose public supply fields plus evidence-inspector entries backed by documents
  owned by the buyer or actively granted through a non-revoked, non-expired
  `EvidenceAccessGrant`.
- Role matrix for matching operations:

| Operation | VIEWER | ANALYST | OPERATOR | ADMIN |
|---|---|---|---|---|
| `GET /matches/*` (read runs, results, history, profiles) | ✓ (own org) | ✓ (own org) | ✓ (own org) | ✓ (own org) |
| `POST /matches/run` | ✗ | ✓ | ✓ | ✓ |
| `POST /matches/runs/{id}/invalidate`, `POST /matches/re-evaluate` | ✗ | ✓ | ✓ | ✓ |
| `POST /matches/results/{id}/decisions` | ✗ | ✓ | ✓ | ✓ |
| `POST /matches/delivery-locations`, `POST /matches/cost-assumption-profiles` | ✗ | ✓ | ✓ | ✓ |
| `POST /matches/scoring-configs` | ✗ | ✗ | ✗ | ✓ |

### 6.3 Audit

- Run creation, invalidation, re-evaluation, decisions (save/dismiss/quote), delivery-location
  and cost-profile creation, and scoring-config creation are recorded as append-only audit events
  with `organisation_id`, `actor_user_id`, `action`, `entity_type`, `entity_id` and structured
  metadata (including fingerprints and configuration versions).
- Runs and results are append-only: invalidation marks rows without overwriting, re-evaluation
  creates new runs linked by `supersedes_run_id`, and historical suitability assessments are never
  mutated by match runs.

### 6.4 Geospatial safety

- Distances are PostGIS straight-line great-circle distances only, explicitly labelled as not
  freight-route distances; road distance and travel time remain null unless real data exists.
- No buyer coordinates are included in seller responses.

## 7. Final engineering report section placeholder


[Material intelligence security findings will be documented in the final report]

## Outstanding production-hardening requirements

Do not expose this build to untrusted networks until the following are addressed:

1. **TLS and secure cookies:** deploy behind HTTPS, set `APP_ENV=production`,
   `REFRESH_COOKIE_SECURE=true`, `DEBUG=false`, HSTS, and consider a `__Host-` cookie name/prefix.
2. **Secret management:** move `JWT_SECRET_KEY` and DB credentials out of `.env` into a managed
   secret store; support key rotation and a `kid` header for JWT rollover.
3. **Rate limiting and abuse controls:** limit login/register/refresh per IP and account, add
   lockout/backoff and monitoring/alerting. Consider breached-password screening.
4. **CSRF hardening:** add an anti-CSRF token (double-submit or synchronised) or enforce strict
   `Origin`/`Referer` checks on cookie-authenticated endpoints; review `SameSite` and cookie prefix.
5. **Content Security Policy:** serve the SPA with a restrictive CSP (`default-src 'self'`,
   `frame-ancestors 'none'`, `object-src 'none'`, etc.) and self-host or allowlist Swagger UI assets.
   Add `X-Permitted-Cross-Domain-Policies` and review caching headers (`Cache-Control: no-store` on
   authenticated/API responses).
6. **Account lifecycle:** email verification, password reset, admin user invitations, role
   management UI with audit, MFA/SSO for administrators, and session/device management.
7. **Database least privilege:** separate migration owner from runtime role; revoke DDL and trigger
   modification from runtime; add Row-Level Security as defence in depth; encrypt backups; restrict
   network access.
8. **Dependency and pipeline security:** CI with tests, lint, typecheck, build, `pip-audit`/`npm audit`,
   secret scanning, SAST/DAST, signed artifacts and branch protection.
9. **Operational monitoring:** centralised log aggregation with tamper resistance, metrics,
   alerting on auth failures/reuse detection, retention policy for refresh tokens and audit data.
10. **Backup and recovery:** documented, tested PostgreSQL backups including PostGIS extension
    restoration; incident response and key/secret rotation runbooks.
11. **Access-token revocation:** if immediate logout everywhere is required, add a `token_version` or
    denylist/Redis mechanism and short-lived access tokens; otherwise accept the ≤15-minute window
    (mitigated for deactivated principals by per-request DB checks).
12. **API hardening:** request size limits, per-endpoint timeouts, OpenAPI/docs exposure policy
    (often disabled or protected in production), host header validation (`TrustedHostMiddleware`),
    and security review of every new domain module.
13. **Frontend hardening:** remove source maps from production artifacts if sensitive, verify
    dependency tree, test CSP compatibility, and add `Cache-Control` policy for static assets.
14. **Sensitive-data governance:** classify industrial and personal data, add retention/deletion
    policies, privacy notices and audit access reviews before onboarding real organisations.

## 4. Handling secrets and reporting

- Never paste real secrets into issues, chat, commits or screenshots. Rotate any credential that
  may have been exposed.
- If a local `.env` is accidentally committed, rotate the DB password and JWT secret, invalidate all
  refresh tokens by rotating the JWT secret (which invalidates access tokens) and revoking rows in
  `refresh_tokens`, and remove the file from Git history.
- No security contact or vulnerability disclosure process exists yet; establish one before public
  release.

## 5. Security verification currently in place

- Backend tests assert: password is Argon2id and not plaintext; raw refresh tokens are never stored;
  wrong credentials are rejected without cookies; missing/malformed/tampered/expired/wrong-type tokens
  are rejected; rotation revokes the old token; reuse revokes the family; logout revokes and cannot
  be refreshed; non-admin mutations are forbidden; cross-tenant access returns 404 and does not leak
  data or audit events; validation errors do not echo passwords; audit rows cannot be updated or
  deleted.
- Live curl smoke testing on the running development server confirmed status codes, cookie flags,
  CORS allowlisting and token revocation after logout.
- These checks improve confidence in the foundation but are not a substitute for an independent
  penetration test, threat model review and production security programme.

## 6. Phase 8 — Policy Intelligence security notes

Policy Intelligence (Milestone 8A delivered) introduces regulatory source
documents, clause extractions and reviewer decisions. The following security
properties are enforced and tested:

- **Tenant isolation:** `organisation_id` always derived from
  `current_user.organisation_id` (never client input). Cross-tenant policy
  lookups return `404` without disclosing existence; tested in
  `test_cross_tenant_document_isolation`.
- **Authorisation:** source/document creation and amendment linking gated to
  `ADMIN`/`ANALYST`/`OPERATOR`; extraction review (approve/reject) and
  amendment linking gated to `ADMIN`/`ANALYST`. Tested:
  `test_review_extraction_rejects_viewer`, `test_link_amendment_rejects_viewer`,
  `test_create_authority_rejects_viewer`.
- **No unverified source as authoritative:** `verification_status` and
  `review_status` tracked; unverified extraction (`pending`) never becomes an
  active obligation.
- **Reviewed decisions audited:** every review decision and promotion to clause
  writes an audit event in the same transaction as the change.
- **No secret/document content in logs:** JSON logs exclude request bodies,
  headers and credentials (existing middleware).
- **Historical records immutable:** extractions and clause versions are
  versioned, never overwritten; new versions create new rows.
- **No unrestricted ingestion:** existing file validation (size, MIME,
  signature), upload role gating, duplicate-by-sha256 detection.

Authentication, MFA, CSRF, rate limiting, session management and JWT
architecture are preserved unchanged from the Batch 01 foundation.

