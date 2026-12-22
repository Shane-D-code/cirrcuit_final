# CIRCUIT API Contracts

**Base URL (local default):** `http://localhost:8000/api/v1`
**API version:** `v1` (Batch 01 foundation, application version `0.1.0`)
**Content type:** `application/json` for requests and responses (except `204 No Content`)
**Interactive documentation:** `/docs` (Swagger UI), `/redoc` (ReDoc), `/api/v1/openapi.json` (OpenAPI 3.1)

All endpoint paths below are relative to the base URL and have **no trailing slash**.

## 1. Conventions

### 1.1 Authentication

- Protected endpoints require `Authorization: Bearer <access_token>`.
- Access tokens are obtained from `POST /auth/login` or `POST /auth/refresh`.
- A missing or invalid token returns `401` with `WWW-Authenticate: Bearer`.
- The refresh token is never sent in JSON. It is an HttpOnly cookie named `circuit_refresh_token`
  scoped to `Path=/api/v1/auth`; browser clients must send credentials (`withCredentials: true`),
  and the backend CORS allowlist permits credentials for configured origins only.

### 1.2 Error envelope

All application errors use one envelope:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed.",
    "details": [
      {
        "loc": ["body", "email"],
        "message": "value is not a valid email address: An email address must have an @-sign.",
        "type": "value_error"
      }
    ],
    "request_id": "c3cde64c1f9544408dbbb889fb05b6ea"
  }
}
```

- `details` is `null` when no extra context exists, or an array of validation items.
- Pydantic error `input` values are deliberately removed so passwords and secrets are never reflected.
- `request_id` matches the `X-Request-ID` response header and structured server logs.
- Unexpected errors return `500 internal_error` with a generic message; stack traces stay server-side.
- Unknown routes and method errors also use the envelope (`not_found`, `method_not_allowed`).
- Readiness failure (`503`) uses the health-specific body documented below, not the error envelope.

### 1.3 Response headers

| Header | Value |
|---|---|
| `X-Request-ID` | Correlation ID; a safe client-supplied `X-Request-ID` (`[A-Za-z0-9._-]{1,64}`) is echoed, otherwise generated |
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `DENY` |
| `Referrer-Policy` | `no-referrer` |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` |
| `Strict-Transport-Security` | Added only when `APP_ENV=production` |

### 1.4 CORS

`CORS_ORIGINS` is a comma-separated allowlist (default `http://localhost:5173`). Responses include
`Access-Control-Allow-Origin` for allowed origins and
`Access-Control-Allow-Credentials: true`. Allowed methods: `GET, POST, PATCH, PUT, DELETE, OPTIONS`.
Allowed request headers: `Authorization, Content-Type, X-Request-ID`.

### 1.5 Error codes

| HTTP | `error.code` | Meaning |
|---|---|---|
| 401 | `authentication_required` | No Bearer token supplied |
| 401 | `token_expired` | JWT `exp` is in the past |
| 401 | `invalid_token` | Malformed/tampered/wrong-type token, or user/organisation inactive or token org mismatch |
| 401 | `invalid_credentials` | Login email/password combination rejected (generic, prevents user enumeration) |
| 403 | `insufficient_permissions` | Authenticated role is not allowed to perform the action |
| 403 | `organisation_inactive` | Login attempted for an inactive organisation |
| 401 | `invalid_refresh_token` | Refresh cookie missing, unknown or malformed |
| 401 | `refresh_token_reused` | A revoked refresh token was presented; the whole family is revoked |
| 401 | `refresh_token_expired` | Refresh token reached `expires_at`; family revoked |
| 401 | `session_invalid` | User or organisation became inactive; family revoked |
| 404 | `organisation_not_found` | Organisation missing **or outside the caller's tenant boundary** |
| 409 | `email_already_registered` | Registration email already exists |
| 409 | `registration_conflict` | Race/integrity conflict while creating the account |
| 409 | `organisation_slug_taken` | Admin organisation creation used an existing slug |
| 422 | `validation_error` | Pydantic/schema validation failure |
| 404 | `not_found` | Unknown route |
| 405 | `method_not_allowed` | Wrong HTTP method |
| 500 | `internal_error` | Unexpected server error (details only in logs) |

## 2. Health

### `GET /health`

Public liveness probe. Does not touch the database. **200** always when the process is serving.

```json
{
  "status": "ok",
  "service": "CIRCUIT",
  "version": "0.1.0",
  "environment": "development",
  "timestamp": "2026-12-21T17:43:52.242434Z"
}
```

### `GET /health/ready`

Public readiness probe. Executes `SELECT 1` and checks the PostGIS extension.

**200**

```json
{
  "status": "ok",
  "service": "CIRCUIT",
  "version": "0.1.0",
  "checks": {
    "database": "ok",
    "postgis": "enabled",
    "postgis_version": "3.7.0"
  },
  "timestamp": "2026-12-21T17:43:52.337187Z"
}
```

**503** when PostgreSQL is unreachable or PostGIS is missing:

```json
{
  "status": "not_ready",
  "service": "CIRCUIT",
  "version": "0.1.0",
  "checks": {
    "database": "ok",
    "postgis": "missing",
    "postgis_version": null
  },
  "timestamp": "2026-12-21T17:43:52.337187Z"
}
```

If the connection fails, `database` is `"unavailable"` and `postgis` is `"unknown"`.

## 3. Authentication

### `POST /auth/register`

Public. Creates a new organisation and its first `ADMIN` user atomically. Does **not** start a
session; the client is redirected to login after success.

**Request**

```json
{
  "email": "ada@company.com",
  "password": "CircuitTest!2026",
  "full_name": "Ada Lovelace",
  "organisation_name": "Northwind Circular"
}
```

Validation:

- `email`: valid email address, normalised to lower-case. Special-use domains such as `.local` are
  rejected by the email validator.
- `password`: 12–128 characters, at least one lowercase, one uppercase and one digit.
- `full_name`: 2–120 characters after trimming.
- `organisation_name`: 2–160 characters after trimming.
- Unknown fields (for example `role`, `organisation_id`) are rejected with `422`.

**201 Created** — `UserRead`

```json
{
  "id": "11111111-1111-4111-8111-111111111111",
  "organisation_id": "22222222-2222-4222-8222-222222222222",
  "email": "ada@company.com",
  "full_name": "Ada Lovelace",
  "role": "ADMIN",
  "is_active": true,
  "is_verified": false,
  "created_at": "2026-12-21T17:00:00Z",
  "updated_at": "2026-12-21T17:00:00Z",
  "last_login_at": null
}
```

Other outcomes: `409 email_already_registered`, `409 registration_conflict`, `422 validation_error`.
A unique slug is generated from `organisation_name`; a collision receives a short random suffix.
Writes `auth.registered` audit event in the same transaction.

### `POST /auth/login`

Public. Verifies credentials against the Argon2id hash, updates `last_login_at`, creates a refresh
token family and writes `auth.login`.

**Request**

```json
{
  "email": "ada@company.com",
  "password": "CircuitTest!2026"
}
```

**200 OK** — `TokenResponse`, with header:

```http
Set-Cookie: circuit_refresh_token=<opaque>; HttpOnly; Max-Age=604800; Path=/api/v1/auth; SameSite=lax
```

(`Secure` is added when `REFRESH_COOKIE_SECURE=true`; required in production.)

```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "expires_in": 900,
  "user": {
    "id": "11111111-1111-4111-8111-111111111111",
    "organisation_id": "22222222-2222-4222-8222-222222222222",
    "email": "ada@company.com",
    "full_name": "Ada Lovelace",
    "role": "ADMIN",
    "is_active": true,
    "is_verified": false,
    "created_at": "2026-12-21T17:00:00Z",
    "updated_at": "2026-12-21T17:00:00Z",
    "last_login_at": "2026-12-21T17:05:00Z"
  }
}
```

Other outcomes: `401 invalid_credentials` for unknown email, wrong password or inactive user (same
generic message, no cookie); `403 organisation_inactive`; `422 validation_error`.

Access-token JWT claims: `sub` (user UUID), `org` (organisation UUID), `role`, `type="access"`,
`jti`, `iat`, `exp`, `iss="circuit"`, `aud="circuit-api"`, signed HS256 with `JWT_SECRET_KEY`.

### `POST /auth/refresh`

Uses the refresh cookie; request body is empty. Atomically rotates the refresh token: the old row is
marked revoked with `replaced_by_id`, a new row is inserted in the same family, and a new cookie is
set. No access-token authorization is required.

**200 OK** — same `TokenResponse` shape as login, with a new access token, new refresh cookie and
current user. Does not write an audit event for routine rotation.

Other outcomes:

- `401 invalid_refresh_token` — no cookie or hash not found.
- `401 refresh_token_reused` — cookie row is already revoked; **all active tokens in that family are
  revoked**, `auth.refresh_token_reuse_detected` is recorded, and the client must sign in again.
- `401 refresh_token_expired` — row past `expires_at`; family revoked.
- `401 session_invalid` — user/organisation missing or inactive; family revoked.

### `POST /auth/logout`

Uses the refresh cookie; no body and no access token required. Revokes the token's entire family,
records `auth.logout` if the token was active, and clears the cookie.

**204 No Content** — empty body; `Set-Cookie` expires `circuit_refresh_token`. Idempotent for
missing, unknown or already-revoked cookies.

### `GET /auth/me`

Requires Bearer access token. Returns `200` `UserRead` for the authenticated user. This is how the
frontend confirms identity after token restoration.

## 4. Users

### `GET /users/me`

Requires Bearer token. Returns `200` `UserRead`. Equivalent to `/auth/me` for profile display.

### `PATCH /users/me`

Requires Bearer token. Updates only `full_name` for the caller. Unknown/privileged fields (`role`,
`organisation_id`, `email`, `is_active`, `is_verified`, etc.) are rejected with `422`.

**Request**

```json
{
  "full_name": "Grace Hopper"
}
```

**200 OK** — updated `UserRead`. Empty payload or `null` leaves the profile unchanged without an
audit event. A real change writes `user.profile_updated` with `{"fields": ["full_name"]}`.
Other outcomes: `401 authentication_required`/`invalid_token`, `422 validation_error`.

## 5. Organisations

All organisation reads/writes are scoped to the caller's organisation. Role requirements are
enforced both by the `require_roles(UserRole.ADMIN)` dependency and inside
`OrganisationService` as defence in depth.

### `POST /organisations`

Requires `ADMIN`. Creates an additional organisation record. It does **not** reassign the caller or
change the caller's tenant context; it is an administrative primitive for future multi-organisation
onboarding. The audit event (`organisation.created`) is stored under the actor's organisation with
`entity_id` set to the new organisation and `metadata.slug`.

**Request**

```json
{
  "name": "Secondary Industries",
  "slug": "secondary-industries",
  "description": "A separately registered organisation.",
  "industry_type": "Energy",
  "country": "DE"
}
```

Only `name` (2–160 chars) is required. If `slug` is omitted it is generated uniquely from `name`
(collision suffix if needed); if provided it must match `^[a-z0-9]+(-[a-z0-9]+)*$` (2–80 chars).
Optional strings are trimmed; empty optional values become `null`.

**201 Created** — `OrganisationRead`

```json
{
  "id": "33333333-3333-4333-8333-333333333333",
  "name": "Secondary Industries",
  "slug": "secondary-industries",
  "description": "A separately registered organisation.",
  "industry_type": "Energy",
  "country": "DE",
  "is_active": true,
  "created_at": "2026-12-21T17:10:00Z",
  "updated_at": "2026-12-21T17:10:00Z"
}
```

Other outcomes: `401`, `403 insufficient_permissions`, `409 organisation_slug_taken`,
`422 validation_error`.

### `GET /organisations/me`

Any authenticated role. Returns `200` `OrganisationRead` for the caller's organisation.

### `PATCH /organisations/me`

Requires `ADMIN`. Partial update of the caller's organisation. Allowed fields: `name`, `description`,
`industry_type`, `country`. `name` cannot be `null` (`422`); omitted fields are unchanged; optional
fields can be cleared with `null`. `slug` is not editable through this endpoint (`422` extra field).
Writes `organisation.updated` with the changed field names when at least one field is supplied.

**Request**

```json
{
  "description": "Industrial by-product exchange in the Humber cluster.",
  "industry_type": "Manufacturing",
  "country": "GB"
}
```

**200 OK** — updated `OrganisationRead` (same schema as above). Other outcomes: `401`,
`403 insufficient_permissions`, `422 validation_error`.

### `GET /organisations/{organisation_id}`

Requires `ADMIN`. The path UUID must equal the caller's `organisation_id`. A match returns `200`
`OrganisationRead`; any other UUID — even a real organisation — returns the same
`404 organisation_not_found` without disclosing whether it exists. Invalid UUID syntax returns
`422 validation_error`.

## 6. Audit events

### `GET /audit-events?limit=20`

Any authenticated role. Returns real, append-only audit records for the caller's organisation only,
newest first (`created_at DESC, id DESC`). `limit` is an integer `1–100` (default 20).

**200 OK**

```json
[
  {
    "id": "44444444-4444-4444-8444-444444444444",
    "organisation_id": "22222222-2222-4222-8222-222222222222",
    "actor_user_id": "11111111-1111-4111-8111-111111111111",
    "action": "auth.login",
    "entity_type": "user",
    "entity_id": "11111111-1111-4111-8111-111111111111",
    "metadata": {},
    "created_at": "2026-12-21T17:05:00Z"
  }
]
```

Other outcomes: `401`, `422 validation_error` when `limit` is outside `1–100` or not numeric.
No update, delete or create endpoint for audit events exists.

## 7. Document ingestion

Batch 02 Prompt 01 adds the `/api/v1/ingestion/*` contract. All endpoints require authentication;
reads are scoped to the caller's organisation; write endpoints require `ADMIN`, `ANALYST` or
`OPERATOR`. Storage keys and filesystem paths are never returned to clients.

### `POST /ingestion/documents`

Uploads a single industrial document as `multipart/form-data`. Form fields: `file` (required),
optional `document_category`, `description`, `source_reference`.

**201 Created** for a new document:

```json
{
  "document_id": "33333333-3333-4333-8333-333333333333",
  "filename": "steel-assay.pdf",
  "detected_format": "PDF",
  "size": 2621440,
  "checksum": "a475ec8b...d3e4bf3e",
  "upload_status": "QUEUED",
  "processing_job_id": "44444444-4444-4444-8444-444444444444",
  "processing_status": "QUEUED"
}
```

**409 Conflict** when the SHA-256 checksum already exists in the caller's organisation:

```json
{
  "error": {
    "code": "duplicate_document",
    "message": "This document already exists in your organisation.",
    "details": {
      "document_id": "33333333-3333-4333-8333-333333333333",
      "filename": "steel-assay.pdf",
      "processing_status": "COMPLETED"
    }
  }
}
```

Other outcomes: `401`, `403` (insufficient role), `413` (oversized), `415` (unsupported format, MIME
or signature mismatch), `422` (empty or invalid file).

### `GET /ingestion/documents`

Lists the caller's organisation's documents. Query parameters: `page`, `page_size` (max 100),
`search` (filename substring), `format` (PDF/DOCX/XLSX/CSV), `status` (ACTIVE/ARCHIVED/DELETED),
`processing_status`, `date_from`, `date_to`, `sort_by`, `sort_order`. Soft-deleted documents are
excluded unless `status=DELETED` is requested explicitly.

**200 OK** body: `{ items, total, page, page_size, total_pages }`. Items never include storage keys
or filesystem paths.

### `GET /ingestion/documents/{document_id}`

Returns document metadata, detected format, size, SHA-256 checksum, registry and processing status,
plus the latest job. `404` when the document does not exist in the caller's organisation (no
existence leakage across organisations).

### `GET /ingestion/documents/{document_id}/download`

Streams the original stored bytes. Verifies authentication, organisation ownership and document
status before streaming. Sets `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`
and `Cache-Control: private, no-store`. `404` for unknown or foreign documents.

### `POST /ingestion/documents/{document_id}/archive`

Archives the document without deleting the stored original. Requires `ADMIN`/`ANALYST`/`OPERATOR`.
Idempotent: archiving an already-archived document is a no-op returning `200`.

### `DELETE /ingestion/documents/{document_id}`

Soft-deletes (`status = DELETED`, `deleted_at` set) and retains the stored original for retention.
Requires `ADMIN`/`ANALYST`/`OPERATOR`. Physical deletion happens only through the explicit
retention purge operation (not exposed over HTTP).

### `GET /ingestion/jobs`

Lists the caller's organisation's ingestion jobs. Parameters: `page`, `page_size` (max 100),
`document_id`, `status`, `job_type`.

### `GET /ingestion/jobs/{job_id}`

Returns a single job: status, progress percentage, current stage, attempt count, error code/message,
duration and timestamps.

### `GET /ingestion/documents/{document_id}/jobs`

Lists jobs for a document within the caller's organisation.

### `GET /ingestion/documents/{document_id}/events`

Returns chronological processing events (uploaded, validated, queued, processing started/completed,
failed) with stage, message and JSON metadata.

### `POST /ingestion/documents/{document_id}/extract`

Starts scientific extraction for an ingested document. Requires `ADMIN`/`ANALYST`/`OPERATOR`.
Idempotent: returns the existing active job if one exists for this document.

**200 OK** body:

```json
{
  "extraction_result_id": "33333333-3333-4333-8333-333333333333",
  "job_id": "44444444-4444-4444-8444-444444444444",
  "status": "EXTRACTED",
  "message": "Extraction completed."
}
```

### `POST /ingestion/documents/{document_id}/reprocess`

Requests reprocessing of a document, creating a new extraction version. Requires
`ADMIN`/`ANALYST`/`OPERATOR`.

### `GET /ingestion/documents/{document_id}/extraction`

Returns the latest extraction result for a document, including materials, properties,
processing stages, and quality findings. `404` when no extraction exists.

### `GET /ingestion/documents/{document_id}/extraction/history`

Returns versioned extraction history for a document. Parameters: `page`, `page_size` (max 100).

### `GET /ingestion/documents/{document_id}/extraction/compare?from={id}&to={id}`

Compares two extraction versions, returning added/removed materials and properties.

### `GET /ingestion/documents/{document_id}/materials`

Returns extracted material candidates for a document's latest extraction.

### `GET /ingestion/documents/{document_id}/properties`

Returns extracted properties for a document's latest extraction, including raw values,
units, normalised values, and evidence references.

### `GET /ingestion/documents/{document_id}/quality-findings`

Returns quality gate findings for a document's latest extraction.

### `GET /ingestion/documents/{document_id}/evidence/{evidence_id}`

Returns a specific evidence record with provenance details.

### `GET /ingestion/documents/{document_id}/stages`

Returns processing stages for a document's latest ingestion job.

### `GET /ingestion/jobs/{job_id}/stages`

Returns processing stages for a specific ingestion job.

### `POST /ingestion/jobs/{job_id}/retry`

Retries a failed or partial ingestion job. Requires `ADMIN`/`ANALYST`/`OPERATOR`.

### `POST /ingestion/jobs/{job_id}/cancel`

Cancels a running or queued ingestion job. Requires `ADMIN`/`ANALYST`/`OPERATOR`.

## 8. Root utility endpoint

`GET /` (outside `/api/v1`, not in OpenAPI schema) returns service metadata:

```json
{
  "service": "CIRCUIT",
  "version": "0.1.0",
  "docs": "/docs",
  "openapi": "/api/v1/openapi.json"
}
```

## 9. Token lifecycle summary

```text
POST /auth/login
  -> access JWT in JSON (browser memory), refresh token in HttpOnly cookie
  -> audit: auth.login

API call with Bearer access token
  -> 401 token_expired -> frontend single-flight POST /auth/refresh
       -> old refresh row revoked, new row + cookie issued, new access JWT returned
       -> frontend retries original request once
  -> 401 refresh_token_reused -> family revoked; frontend clears auth and redirects to /login

POST /auth/logout
  -> family revoked in DB + cookie cleared; audit: auth.logout
  -> later use of old cookie -> 401 refresh_token_reused
```

Access tokens are stateless and expire after `ACCESS_TOKEN_EXPIRE_MINUTES` (default 15). User and
organisation active status are re-checked from the database on every authenticated request, so
deactivation takes effect immediately even if an access token has not yet expired.

## 10. Frontend contract mapping

| Frontend module | Endpoint(s) |
|---|---|
| `services/auth.service.ts` | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` |
| `services/user.service.ts` | `PATCH /users/me` |
| `services/organisation.service.ts` | `GET /organisations/me`, `PATCH /organisations/me` |
| `services/audit.service.ts` | `GET /audit-events?limit=N` |
| `services/health.service.ts` | `GET /health`, `GET /health/ready` (accepts `200` or `503` for structured rendering) |
| `services/ingestion.service.ts` | `POST /ingestion/documents`, `GET /ingestion/documents`, `GET /ingestion/documents/{id}`, `GET /ingestion/documents/{id}/download`, `POST /ingestion/documents/{id}/archive`, `DELETE /ingestion/documents/{id}`, `GET /ingestion/jobs`, `GET /ingestion/jobs/{id}`, `GET /ingestion/documents/{id}/jobs`, `GET /ingestion/documents/{id}/events`, `POST /ingestion/documents/{id}/extract`, `POST /ingestion/documents/{id}/reprocess`, `GET /ingestion/documents/{id}/extraction`, `GET /ingestion/documents/{id}/extraction/history`, `GET /ingestion/documents/{id}/extraction/compare`, `GET /ingestion/documents/{id}/materials`, `GET /ingestion/documents/{id}/properties`, `GET /ingestion/documents/{id}/evidence/{id}`, `GET /ingestion/documents/{id}/stages`, `GET /ingestion/jobs/{id}/stages`, `POST /ingestion/jobs/{id}/retry`, `POST /ingestion/jobs/{id}/cancel`, `GET /ingestion/documents/{id}/quality-findings` |

`VITE_API_BASE_URL` must point at the backend `/api/v1` root (default
`http://localhost:8000/api/v1`). If backend ports change, update `VITE_API_BASE_URL`,
`FRONTEND_URL` and `CORS_ORIGINS` together.

## 11. Contract evolution rules

- Additive fields may be introduced within `/api/v1`; clients must ignore unknown response fields
  (TypeScript types describe the fields they consume).
- Breaking request/response changes require a new API version prefix (`/api/v2`).
- New write schemas must continue to use `extra="forbid"` and explicit response models.
- New errors must use `AppError` subclasses so the envelope, request ID and logging stay consistent.
- New protected endpoints must depend on `CurrentUser`/`AdminUser` or `require_roles(...)` and derive
  organisation scope from the authenticated user only.
