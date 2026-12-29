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

## 7. Material Intelligence Endpoints

### Conventions

- All material intelligence endpoints are under `/api/v1/material-intelligence`.
- Protected endpoints require `Authorization: Bearer <access_token>`.
- Reads are scoped to the caller's organisation; write endpoints require `ADMIN`, `ANALYST` or `OPERATOR`.
- Global reference profiles are read-only for ordinary tenant users.
- Organisation isolation is enforced on all queries.

### `POST /material-intelligence/profiles`

Creates a new material profile.

**201 Created** body:

```json
{
  "id": "33333333-3333-4333-8333-333333333333",
  "material_concept_id": "22222222-2222-4222-8222-222222222222",
  "organisation_id": "11111111-1111-1111-8111-111111111111",
  "profile_type": "ORGANISATION",
  "profile_name": "Fly Ash - Portland Cement",
  "description": "Fly ash profiled for pozzolanic application",
  "geographic_scope": "North America",
  "industrial_sector": "Construction",
  "facility_reference": "Portland Plant #3",
  "source_classification": "PRIMARY_LAB_REPORT",
  "profile_status": "ACTIVE",
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

**400** when `profile_name` is blank or `profile_type` is invalid.

**401** when not authenticated.

**403** when the user lacks role to create profiles.

**404** when `material_concept_id` does not exist.

### `GET /material-intelligence/profiles`

Lists material profiles with optional filtering.

Query parameters:
- `profile_type`: Filter by profile type (`GLOBAL_REFERENCE`, `ORGANISATION`, `FACILITY`, `BATCH`, `HISTORICAL`).
- `organisation_id`: Filter by organisation ID.
- `material_concept_id`: Filter by material concept ID.

**200 OK** body:

```json
{
  "items": [
    {
      "id": "33333333-3333-4333-8333-333333333333",
      "material_concept_id": "22222222-2222-4222-8222-222222222222",
      "profile_type": "ORGANISATION",
      "profile_name": "Fly Ash - Portland Cement",
      "profile_status": "ACTIVE",
      "organisation_id": "11111111-1111-1111-8111-111111111111",
      "observation_count": 12
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 50,
  "total_pages": 1
}
```

**401** when not authenticated.

**403** when the user lacks view permission.

### `GET /material-intelligence/profiles/{profile_id}`

Retrieves a specific material profile.

**200 OK** body: Full profile details including observations count, profile type, scope, and metadata.

**404** when the profile does not exist in the caller's organisation.

**403** when the user lacks view permission for the profile's organisation.

### `PATCH /material-intelligence/profiles/{profile_id}`

Updates a material profile's metadata.

**200 OK** body: Updated profile.

**400** when invalid fields are provided (e.g., blank profile_name).

**404** when the profile does not exist.

**403** when the user lacks edit permission.

### `POST /material-intelligence/profiles/{profile_id}/observations`

Creates a new property observation for a profile.

**201 Created** body: The created observation with ID and metadata.

**400** when required fields are missing or invalid.

**404** when the profile does not exist.

**403** when the user lacks write permission for the profile's organisation.

### `GET /material-intelligence/profiles/{profile_id}/observations`

Lists observations for a profile, optionally filtered by status.

Query parameters:
- `status`: Filter by observation status (`VERIFIED`, `UNVERIFIED`, `PENDING_REVIEW`, `REJECTED`, `SUPERSEDED`).

**200 OK** body: Paginated list of observation summaries.

**404** when the profile does not exist.

**403** when the user lacks view permission.

### `GET /material-intelligence/observations/{observation_id}`

Retrieves a specific property observation with full details.

**200 OK** body: Full observation including raw value, normalised value, units, measurement conditions, provenance, and status.

**404** when the observation does not exist.

**403** when the user lacks view permission.

### `PATCH /material-intelligence/observations/{observation_id}/review`

Reviews and confirms or rejects an observation.

**200 OK** body: Updated observation with changed status.

- `confirmed=true`: status changes to `VERIFIED`.
- `confirmed=false`: status changes to `REJECTED`.

**404** when the observation does not exist.

**403** when the user lacks review permission.

### `POST /material-intelligence/observations/{observation_id}/validate`

Validates an observation against its registered property definition and returns
the validation outcome (`VALID`, `VALID_WITH_WARNINGS`, `INCOMPLETE`, `INVALID`,
`REQUIRES_REVIEW`), messages, dimension compatibility, and the separate source
reliability classification. Validation flags anomalies; it does not invent
universal scientific thresholds.

**200 OK** body: `observation_id`, `validation_outcome`,
`validation_messages`, `validation_warnings`, `data_type`,
`dimension_compatibility`, and `source_reliability_classification`.

### `POST /material-intelligence/observations/{observation_id}/supersede`

Supersedes an observation with a new version.

**200 OK** body: The new replacement observation.

**400** when invalid data provided.

**404** when the observation does not exist.

**403** when the user lacks supersede permission.

### `POST /material-intelligence/observations/compare`

Compares two property observations for comparability.

**Request body:**

```json
{
  "obs_a_id": "uuid-of-observation-a",
  "obs_b_id": "uuid-of-observation-b",
  "allow_unit_conversion": true,
  "require_same_basis": true
}
```

**200 OK** body:

```json
{
  "result": "DIRECTLY_COMPARABLE|COMPARABLE_AFTER_CONVERSION|CONDITIONALLY_COMPARABLE|NOT_COMPARABLE|INSUFFICIENT_INFORMATION",
  "reason": "Property 'SiO2' with units '%' vs 'g/100g' are comparable after conversion with factor 10.0.",
  "property_a": "SiO2",
  "property_b": "SiO2",
  "unit_a": "%",
  "unit_b": "g/100g",
  "dimension_compat": "CONVERTIBLE",
  "conversion_factor": 10.0,
  "conditions_match": true,
  "notes": ["Properties are the same.", "Units are convertible: % to g/100g factor is 10.0.", "Measurement bases match."]
}
```

**400** when one or both observation IDs are invalid.

**404** when one or both observations are not found.

**403** when the user lacks view permission for the observations' organisations.

### `GET /material-intelligence/profiles/{profile_id}/statistics`

Gets variability statistics for a profile's numeric property observations.

Query parameters:
- `status`: Filter by observation status (e.g., `VERIFIED`).
- `start_date`: Start of time window (ISO 8601).
- `end_date`: End of time window (ISO 8601).
- `organisation_id`: Filter by organisation.
- `facility_reference`: Filter by facility.
- `property_definition_id`: Filter by a specific property definition.

**200 OK** body:

```json
{
  "property": "SiO2",
  "unit": "%",
  "measurement_basis": "dry",
  "observation_count": 24,
  "excluded_count": 3,
  "exclusion_reasons": [
    "2 observations excluded: unverified status",
    "1 observation excluded: incompatible measurement basis"
  ],
  "min": 18.2,
  "max": 24.5,
  "mean": 21.3,
  "median": 21.0,
  "std_dev": 1.8,
  "iqr": 2.1,
  "percentiles": {
    "10": 19.5,
    "25": 20.1,
    "50": 21.0,
    "75": 22.4,
    "90": 23.8
  },
  "applicable_filters": {
    "organisation": "ACME Power Ltd.",
    "measurement_basis": "dry"
  },
  "time_window": "2018-01-01 to 2024-12-31",
  "statistical_method": "sample mean, median, std dev, IQR, and percentiles calculated from VERIFIED observations with dry basis"
}
```

**404** when the profile does not exist.

**403** when the user lacks view permission.

### `GET /material-intelligence/profiles/{profile_id}/completeness`

Gets profile completeness assessment.

**200 OK** body:

```json
{
  "completeness_score": 78.5,
  "max_score": 100.0,
  "profile_type": "ORGANISATION",
  "total_observations": 24,
  "verified_observations": 18,
  "verification_rate": 75.0,
  "observations_with_measurement_conditions": 15,
  "observations_with_evidence_linkage": 20,
  "observations_with_extraction_version": 19,
  "completeness_factors": {
    "profile_type": "ORGANISATION",
    "total_observations": 24,
    "verified_observations": 18,
    "observations_with_measurement_conditions": 15,
    "observations_with_evidence_linkage": 20,
    "observations_with_extraction_version": 19
  },
  "dimensions": {
    "chemical_composition": true,
    "physical_properties": false,
    "functional_properties": true,
    "operational_characteristics": false,
    "measurement_methods": true,
    "provenance": true,
    "measurement_conditions": false
  }
}
```

**404** when the profile does not exist.

**403** when the user lacks view permission.

### `POST /ingestion/jobs/{job_id}/retry`

Retries a failed or partial ingestion job. Requires `ADMIN`/`ANALYST`/`OPERATOR`.

### `POST /ingestion/jobs/{job_id}/cancel`

Cancels a running or queued ingestion job. Requires `ADMIN`/`ANALYST`/`OPERATOR`.

## 8. Industrial Knowledge Graph Endpoints

All knowledge-graph endpoints are under `/api/v1/knowledge-graph`. Every endpoint requires
authentication; organisation scope is derived from the authenticated user's `organisation_id` and is
never accepted from client input. Write operations require `ADMIN`/`ANALYST`/`OPERATOR`; relationship
verification/rejection and pathway review require `ADMIN`/`ANALYST`.

### `POST /knowledge-graph/nodes`
Register a graph node for a domain entity. Idempotent by `(entity_type, entity_id)`.
Body: `{ entity_type, entity_id, display_name, canonical_identifier?, node_status?, source_type?,
description?, organisation_id? }` (organisation_id omitted for global references).
**201** `{ node, created }`. **409** if a node already exists for the entity.

### `GET /knowledge-graph/nodes`
List organisation-scoped (plus global reference) nodes.
Query: `entity_type`, `node_status`, `source_type`, `search`, `page`, `page_size`.
**200** list of node items.

### `GET /knowledge-graph/nodes/{node_id}`
Get a node by id. **200** node. **404** if not found or not visible to the caller's organisation.

### `PATCH /knowledge-graph/nodes/{node_id}`
Update a node. Body: any subset of writable node fields. **200** updated node. **403** for
non-write roles; **404** for cross-organisation or global-reference nodes.

### `POST /knowledge-graph/relationships`
Create a validated typed relationship. Validated against the compatibility registry, organisation
boundary, duplicate constraints and provenance rules before persistence.
Body: `{ source_node_id, target_node_id, relationship_type, relationship_description?,
evidence_record_id?, verification_status?, confidence_metadata?, valid_from?, valid_until? }`.
**201** relationship. **409** duplicate. **422** invalid combination or missing evidence for
evidence-required types.

### `GET /knowledge-graph/relationships`
List organisation-scoped relationships.
Query: `source_node_id`, `target_node_id`, `relationship_type`, `relationship_status`,
`verification_status`, `page`, `page_size`.

### `GET /knowledge-graph/relationships/{relationship_id}`
Get a relationship by id. **200** relationship. **404** if not found or not visible to the caller's
organisation.

### `PATCH /knowledge-graph/relationships/{relationship_id}`
Update a relationship. Body: any subset of writable fields. **200** updated relationship.
**403** for non-write roles; **404** for cross-organisation relationships.

### `POST /knowledge-graph/relationships/{relationship_id}/verify`
Verify a relationship (ADMIN/ANALYST). Optional body `{ evidence_record_id? }`. **200** verified
relationship. **409** if already verified.

### `POST /knowledge-graph/relationships/{relationship_id}/reject`
Reject a relationship (ADMIN/ANALYST). **200** rejected relationship.

### `POST /knowledge-graph/facilities`
Create an industrial facility (write roles). Body: facility create fields.
**201** facility. Registers a matching graph node.

### `GET /knowledge-graph/facilities`
List organisation-scoped facilities.
Query: `facility_type`, `industrial_sector`, `status`, `verification_status`, `search`, `page`,
`page_size`.

### `GET /knowledge-graph/facilities/{facility_id}`
Get a facility by id. **200** facility. **404** cross-organisation.

### `GET /knowledge-graph/facilities/{facility_id}/graph`
Bounded graph neighbourhood around a facility. Query: `max_depth` (1–10, default 2).
**200** traversal result.

### `POST /knowledge-graph/processes`
Create an industrial process at a facility (write roles). Body: process create fields.
**201** process. Registers a matching graph node and version 1.

### `GET /knowledge-graph/processes`
List organisation-scoped processes.
Query: `facility_id`, `process_category`, `industrial_sector`, `status`, `page`, `page_size`.

### `GET /knowledge-graph/processes/{process_id}`
Get a process by id. **200** process. **404** cross-organisation.

### `PATCH /knowledge-graph/processes/{process_id}`
Update a process (write roles). **200** updated process.

### `GET /knowledge-graph/processes/{process_id}/inputs-outputs`
Get process input/output relationships. **200** `{ process_id, inputs[], outputs[] }`.

### `POST /knowledge-graph/resource-flows`
Create an industrial resource flow (write roles). `POTENTIAL_RESOURCE_FLOW` and
`ACTUAL_RESOURCE_TRANSFER` strictly distinguished; quantity+unit required together.
**201** flow. **422** invalid quantity/unit pairing.

### `GET /knowledge-graph/resource-flows`
List organisation-scoped resource flows.
Query: `source_facility_id`, `source_process_id`, `destination_facility_id`,
`destination_process_id`, `destination_application_id`, `material_profile_id`, `flow_type`,
`flow_status`, `is_potential`, `page`, `page_size`.

### `GET /knowledge-graph/resource-flows/{flow_id}`
Get a resource flow by id. **200** flow. **404** cross-organisation.

### `PATCH /knowledge-graph/resource-flows/{flow_id}`
Update a resource flow (write roles). **200** updated flow.

### `POST /knowledge-graph/traverse`
Bounded organisation-scoped traversal from a node.
Body: `{ start_node_id, direction?, max_depth?, node_types?, relationship_types?,
relationship_statuses?, verification_statuses? }`. Default depth 2, hard ceiling 10.
**200** `{ starting_node, nodes, relationships, max_depth, node_count, relationship_count }`.

### `GET /knowledge-graph/nodes/{node_id}/connections`
One-hop connections from a node (bounded, organisation-scoped).
Query: `direction`, `relationship_type`, `relationship_status`, `limit`, `offset`.

### `GET /knowledge-graph/nodes/{node_id}/evidence`
Evidence relationships supporting a node (`SUPPORTED_BY` edges targeting it).

### `POST /knowledge-graph/pathways`
Create an industrial symbiosis pathway with ordered stages (write roles).
**201** pathway. **404** if starting/ending node not found or not visible.

### `GET /knowledge-graph/pathways`
List organisation-scoped pathways.
Query: `pathway_status`, `search`, `page`, `page_size`.

### `GET /knowledge-graph/pathways/{pathway_id}`
Get a pathway with its stages. **200** pathway + stages. **404** cross-organisation.

### `PATCH /knowledge-graph/pathways/{pathway_id}`
Update a pathway (write roles). **200** updated pathway.

### `POST /knowledge-graph/pathways/{pathway_id}/review`
Review a pathway (ADMIN/ANALYST). Body: `{ pathway_status, review_notes? }`. **200** reviewed
pathway.

### `GET /knowledge-graph/reference/node-types`
**200** list of supported graph node types.

### `GET /knowledge-graph/reference/relationship-types`
**200** list of supported relationship types.

### `GET /knowledge-graph/reference/flow-types`
**200** list of supported resource flow types (flagged potential vs actual).

### `GET /knowledge-graph/reference/pathway-statuses`
**200** list of supported pathway statuses.

### `GET /knowledge-graph/reference/relationship-statuses`
**200** list of supported relationship statuses.

## 9. Root utility endpoint


`GET /` (outside `/api/v1`, not in OpenAPI schema) returns service metadata:

```json
{
  "service": "CIRCUIT",
  "version": "0.1.0",
  "docs": "/docs",
  "openapi": "/api/v1/openapi.json"
}
```

## 10. Phase 2: Organisation Governance Endpoints

All endpoints below require authentication unless noted. Organisation scope is always derived from
the authenticated user's membership; client-supplied `organisation_id` values are validated against
the caller's memberships and never trusted blindly.

### `GET /memberships`

List memberships for the caller's organisation (or all memberships if `organisation_id` omitted and
caller is ADMIN).

**Query:** `organisation_id` (optional UUID)

**200 OK** — array of `MembershipRead`

### `GET /memberships/me`

List the caller's active memberships across all organisations.

**200 OK** — array of `MembershipRead`

### `POST /memberships`

Create a membership. Requires ADMIN.

**Request:** `MembershipCreate` (`user_id`, `organisation_id`, `role?`, `status?`, `expires_at?`)

**201 Created** — `MembershipRead`

### `PATCH /memberships/{membership_id}`

Update a membership status or role. Requires ADMIN of the membership's organisation.

**Request:** `MembershipUpdate` (`status?`, `role?`, `expires_at?`)

**200 OK** — `MembershipRead`

### `POST /memberships/{membership_id}/revoke`

Revoke a membership (status → REVOKED). Requires ADMIN. Cannot revoke own membership.

**200 OK** — `MembershipRead`

### `POST /memberships/switch`

Switch the caller's active tenant context to an organisation where they hold an ACTIVE membership.

**Request:** `MembershipSwitch` (`organisation_id`)

**200 OK** — `{ organisation_id, membership_id, role, message }`

### `GET /invitations`

List invitations for an organisation. Requires membership in that organisation.

**Query:** `organisation_id` (UUID)

**200 OK** — array of `InvitationRead`

### `GET /invitations/pending`

List pending (unexpired, unaccepted) invitations for an organisation.

**Query:** `organisation_id` (UUID)

**200 OK** — array of `InvitationRead`

### `POST /invitations`

Create an invitation. Requires ADMIN. Returns the raw token once (out-of-band delivery).

**Request:** `InvitationCreate` (`email`, `role?`, `expires_in_days?`)

**201 Created** — `{ invitation: InvitationRead, token, message }`

### `POST /invitations/accept`

Accept an invitation. Creates an ACTIVE membership for the accepting user.

**Request:** `InvitationAccept` (`token`)

**200 OK** — `{ membership_id, organisation_id, role, message }`

### `POST /invitations/{invitation_id}/revoke`

Revoke (delete) an invitation. Requires ADMIN.

**204 No Content**

### `GET /verification/me`

Get the caller's organisation verification status.

**200 OK** — `OrganisationVerificationRead`

### `GET /verification/{organisation_id}`

Get an organisation's verification status. Requires ADMIN or membership.

**200 OK** — `OrganisationVerificationRead`

### `POST /verification/submit`

Submit the caller's organisation for verification (DRAFT → SUBMITTED).

**Request:** `OrganisationVerificationSubmit` (legal_name, registration_number, organisation_type,
registered_address, contact_email, contact_phone, verification_documents?)

**200 OK** — `OrganisationVerificationRead`

### `POST /verification/{organisation_id}/start-review`

Start reviewing a submitted organisation (SUBMITTED → UNDER_REVIEW). Platform operators only.

**200 OK** — `OrganisationVerificationRead`

### `POST /verification/{organisation_id}/review`

Review (approve/reject) an organisation (UNDER_REVIEW → VERIFIED / REJECTED / SUSPENDED).
Platform operators only.

**Request:** `OrganisationVerificationReview` (verification_status, rejection_reason?, reviewer_notes?)

**200 OK** — `OrganisationVerificationRead`

### `GET /verification/queue`

List organisations awaiting verification review (SUBMITTED by default). Platform operators only.

**Query:** `status` (optional)

**200 OK** — array of `OrganisationVerificationRead`

### `GET /permits`

List permits for an organisation.

**Query:** `organisation_id` (optional UUID)

**200 OK** — array of `PermitRead`

### `GET /permits/{permit_id}`

Get a permit by ID. Requires membership in the permit's organisation.

**200 OK** — `PermitRead`

### `POST /permits`

Create a permit for a facility. Requires membership in the facility's organisation.

**Request:** `PermitCreate` (facility_id, permit_type, permit_reference, issuing_authority,
issue_date, expiry_date, supporting_document_id?, review_status?, requirement_metadata?)

**201 Created** — `PermitRead`

### `PATCH /permits/{permit_id}`

Update a permit. Requires membership in the permit's organisation.

**Request:** `PermitUpdate`

**200 OK** — `PermitRead`

### `POST /permits/{permit_id}/review`

Review a permit (APPROVED / REJECTED). Platform operators only.

**Request:** `PermitReview` (review_status, rejection_reason?)

**200 OK** — `PermitRead`

### `GET /permits/expiring`

List permits expiring within N days. Platform operators only.

**Query:** `days` (1–365, default 30)

**200 OK** — array of `PermitRead`

### `GET /permits/expired`

List expired permits. Platform operators only.

**200 OK** — array of `PermitRead`

### `GET /evidence-access-grants`

List access grants for a document. Requires document ownership.

**Query:** `document_id` (UUID)

**200 OK** — array of `EvidenceAccessGrantRead`

### `GET /evidence-access-grants/active`

List active (non-revoked, non-expired) access grants for a document. Requires document ownership.

**Query:** `document_id` (UUID)

**200 OK** — array of `EvidenceAccessGrantRead`

### `POST /evidence-access-grants`

Grant access to a document for a party. Requires document ownership.

**Request:** `EvidenceAccessGrantCreate` (document_id, grantee_organisation_id,
grantee_user_id?, transaction_id?, expires_in_days?)

**201 Created** — `EvidenceAccessGrantRead`

### `POST /evidence-access-grants/{grant_id}/revoke`

Revoke an evidence access grant. Requires the granting organisation.

**204 No Content**

## 11. Token lifecycle summary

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

## 12. Frontend contract mapping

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

## 12. Phase 4: Explainable matching endpoints

All endpoints live under `/api/v1/matches` and require authentication. Organisation scope is
derived from the authenticated user; a caller can only create runs on its own listings and can only
read runs/results/decisions belonging to its organisation.

### `POST /matches/run`

Execute a deterministic explainable matching run. Roles: ADMIN, ANALYST, OPERATOR. Audited.

Request:
- `perspective` ("BUYER"|"SELLER", required)
- `demand_listing_id` (UUID, required for BUYER) — must be owned by the caller's organisation
- `supply_listing_id` (UUID, required for SELLER) — must be owned by the caller's organisation
- `cost_assumption_profile_id` (UUID) or inline `cost_assumptions` (currency,
  freight_rate_per_tonne_km, handling_cost_per_tonne, tax_rate_percent,
  supplier_contribution_per_tonne, supplier_contribution_confirmed); mutually exclusive
- `max_distance_km` (number > 0, optional; buyer perspective; PostGIS straight-line, labelled)
- `config_version` (string, optional; defaults to the active scoring configuration)
- `trigger` ("MANUAL"|"REEVALUATION", default MANUAL), `supersedes_run_id` (UUID, optional)

Response: `MatchRun` with `results` — each result carries `eligibility_status`, `rank`,
`ranking_score`, `ranking_components` (null when not eligible), `positive_reasons`,
`negative_reasons`, `missing_information`, `eligibility_checks`, `suitability_summary`,
`delivered_cost`, `distance_estimate`, `evidence_inspector`, listing/material snapshots and
`source_fingerprint`.

### `GET /matches/runs`

List the organisation's runs (query: `status`, `perspective`, `limit`).

### `GET /matches/runs/{run_id}`

Get a run with its results.

### `POST /matches/runs/{run_id}/invalidate`

Invalidate a run with reason (audited). Body: `{ "reason": string }`. Results are marked but
never overwritten.

### `GET /matches/re-evaluation-check`

List runs whose stored input fingerprint differs from the current fingerprint of their candidates
(evidence, listings, requirements, permits, cost assumptions) — i.e. stale runs requiring
re-evaluation.

### `POST /matches/re-evaluate`

Invalidate stale runs and create fresh linked runs (`trigger = REEVALUATION`,
`supersedes_run_id`). Audited. Never overwrites.

### `GET /matches/recommended`

Eligible, ranked matches from a given `run_id` or the latest completed run. Optional `min_score`
(0–100) and `limit`.

### `GET /matches/results/{result_id}`

Full explainable match result including suitability summary, delivered cost, distance estimate,
evidence inspector and decision history. Seller perspective redacts buyer-restricted fields.

### `GET /matches/compare?result_ids=...`

Side-by-side comparison of 2–4 results. Rejects any technically ineligible result (400/422).

### `POST /matches/results/{result_id}/decisions`

Record SAVED / DISMISSED / QUOTE_REQUESTED (audited). QUOTE_REQUESTED generates a quote reference
server-side when none is supplied.

### `GET /matches/results/{result_id}/decisions`

Decision history for a result.

### `GET /matches/delivery-locations`, `POST`, `PATCH /{id}`

Organisation-scoped delivery locations (name, address, coordinates). Coordinates are required for
distance queries.

### `GET /matches/nearby-supply`

Published supply listings within `radius_km` of a delivery location (PostGIS `ST_DWithin`);
distances are straight-line and labelled as such.

### `GET /matches/cost-assumption-profiles`, `POST`

Organisation-scoped delivered-cost assumptions (currency, freight rate per tonne-km, handling per
tonne, tax rate %, supplier contribution per tonne). No rates are hardcoded by the engine.

### `GET /matches/scoring-configs`, `POST`

Immutable, versioned scoring configurations. POST (ADMIN only) creates and activates a new version;
weights must be exactly the documented component keys, non-negative and sum to 1.0. Assumptions
(documented, e.g. `timing_ideal_lead_days`, `run_ttl_hours`) are stored with each version.

### `GET /matches/scoring-configs` — baseline seeded configuration

`phase4.default.v1`: evidence 0.20, quality 0.20, cost 0.20, distance 0.15, quantity 0.10,
timing 0.10, delivery_constraints 0.05; assumptions `timing_ideal_lead_days: 30`,
`run_ttl_hours: 24`.

### Visibility policy

- Seller view: public supply/demand fields only; no buyer organisation identity,
  `intended_application_id`, buyer permits/specifications, exact delivery coordinates or buyer
  distance. Suitability summary is redacted (application fields null, buyer property requirements
  empty).
- Buyer view: own demand listing restricted fields plus public supply fields; evidence inspector
  entries only for evidence owned by the buyer or actively granted via `EvidenceAccessGrant`.

## 13. Contract evolution rules

- Additive fields may be introduced within `/api/v1`; clients must ignore unknown response fields
  (TypeScript types describe the fields they consume).
- Breaking request/response changes require a new API version prefix (`/api/v2`).
- New write schemas must continue to use `extra="forbid"` and explicit response models.
- New errors must use `AppError` subclasses so the envelope, request ID and logging stay consistent.
- New protected endpoints must depend on `CurrentUser`/`AdminUser` or `require_roles(...)` and derive
  organisation scope from the authenticated user only.

## 14. Policy Intelligence — `/api/v1/policy/*` (Phase 8, Milestone 8A)

All endpoints are organisation-scoped: `organisation_id` is derived from the
authenticated user (`current_user.organisation_id`), never from client input.
Cross-tenant lookups return `404` without disclosing existence. Global
reference records (`organisation_id IS NULL`) are visible to every
organisation. Write roles: `ADMIN`, `ANALYST`, `OPERATOR`; review roles:
`ADMIN`, `ANALYST`.

### `POST /policy/authorities` — register a regulatory authority
Body: `{ name, jurisdiction?, authority_type?, source_tier?, verification_status?, contact_metadata?, organisation_id? }`.
Response: `RegulatoryAuthorityRead` (201). Role: write.

### `GET /policy/authorities` — list authorities
Query: `search`, `jurisdiction`, `verification_status`, `limit`, `offset`.
Response: `RegulatoryAuthorityRead[]`.

### `GET /policy/authorities/{id}` — get an authority
Response: `RegulatoryAuthorityRead` or `404`.

### `PATCH /policy/authorities/{id}` — update an authority
Body: `RegulatoryAuthorityUpdateInput` (`extra="forbid"`). Response: `RegulatoryAuthorityRead`. Role: write.

### `POST /policy/sources` — register a source repository
Body: `{ authority_id, name, url, access_terms?, rate_limit_guidance?, reliability_score? }`.
Response: `RegulatorySourceRead` (201). Role: write. The authority must be
visible to the caller's organisation.

### `GET /policy/sources` — list sources
Query: `authority_id`, `limit`, `offset`. Response: `RegulatorySourceRead[]`.

### `GET /policy/sources/{id}` — get a source
Response: `RegulatorySourceRead` or `404`.

### `PATCH /policy/sources/{id}` — update a source
Body: `RegulatorySourceUpdateInput`. Role: write.

### `POST /policy/documents` — register a policy document
Body: `{ document_id, title, issuing_authority_id?, document_type, jurisdiction?,
  publication_date?, effective_date?, source_url?, sha256_checksum?,
  storage_key?, verification_status?, review_status?, supersedes_document_id?,
  organisation_id? }`. `document_type` is one of ACT/RULE/GAZETTE_NOTIFICATION/
  AMENDMENT/GOVERNMENT_ORDER/DIRECTION/CIRCULAR/REGULATORY_GUIDELINE/
  TECHNICAL_STANDARD/DRAFT_NOTIFICATION/CONSENT_PERMIT_REQUIREMENT/
  OFFICIAL_ADMINISTRATIVE_PUBLICATION. Duplicate `document_id` per organisation
  → `409 duplicate_document`. Response: `PolicyDocumentRead` (201). Role: write.

### `GET /policy/documents` — list documents
Query: `search`, `document_type`, `jurisdiction`, `verification_status`,
`review_status`, `issuing_authority_id`, `effective_from`, `effective_to`,
`limit`, `offset`. Response: `PolicyDocumentRead[]`.

### `GET /policy/documents/{id}` — get a document
Response: `PolicyDocumentRead` or `404`.

### `PATCH /policy/documents/{id}` — update a document
Body: `PolicyDocumentUpdateInput`. Response: `PolicyDocumentRead`. Role: write.

### `POST /policy/documents/{id}/versions` — record a document version
Body: `{ snapshot_data?, version_number?, effective_period_start?,
  effective_period_end?, change_summary? }`. Response: `PolicyDocumentVersionRead`
(201). Role: write.

### `POST /policy/documents/{id}/amendments` — link an amendment
Body: `{ amended_document_id, amendment_type, changed_clauses_summary?,
  legal_significance? }`. Both documents must be visible to the caller's
  organisation. Response: `PolicyAmendmentRead` (201). Role: review
  (ADMIN/ANALYST).

### `POST /policy/clauses` — create a clause candidate
Body: `PolicyClauseCreateInput`. Response: `PolicyClauseRead` (201). Role: write.

### `GET /policy/clauses` — list clauses
Query: `document_id`, `clause_type`, `review_status`, `verification_status`,
`limit`, `offset`. Response: `PolicyClauseRead[]`.

### `POST /policy/extractions` — create a candidate extraction
Body: `PolicyExtractionCreateInput` (extractor_version, extraction_version,
candidate_data, confidence_score, provenance). Response: `PolicyExtractionRead`
(201). Role: write. Unverified extractions are candidates only.

### `GET /policy/extractions` — list extractions
Query: `document_id`, `review_status`, `limit`, `offset`.

### `GET /policy/extractions/pending-review` — review queue
Extractions with `review_status` in `pending`, `completed`, `review_required`.

### `GET /policy/extractions/{id}` — get an extraction
Response: `PolicyExtractionRead` or `404`.

### `PATCH /policy/extractions/{id}` — update an extraction
Body: `PolicyExtractionUpdateInput` (reviewer corrections). Role: review.

### `POST /policy/extractions/{id}/review` — review an extraction
Body: `{ decision: approved|rejected|review_required, decision_reason?,
  corrected_data? }`. One decision per extraction; original extraction output
  preserved; audited. Response: `PolicyExtractionRead`. Role: review
  (ADMIN/ANALYST).

### `GET /policy/extractions/{id}/reviews` — review history
Response: `ExtractionReviewRead[]`.

### `POST /policy/extractions/{id}/promote` — promote to verified clause
Body: `{ clause_reference, clause_type, clause_text, clause_title?,
  page_number?, section_heading? }`. Only an approved extraction may be
  promoted. Response: `{ clause: PolicyClauseRead }` (201). Role: review.

