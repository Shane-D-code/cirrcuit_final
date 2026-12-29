# CIRCUIT Database Schema

**Database:** PostgreSQL 18 with PostGIS 3.7
**Migration head:** `0025_policy_clauses_review`
(`backend/alembic/versions/0025_policy_clauses_review.py`)
**Driver:** Psycopg 3 via SQLAlchemy 2 (`postgresql+psycopg://`)

Batch 01 creates identity, tenancy, refresh-token and audit tables only. Batch 02 added ingestion
infrastructure. Batch 03 extends the schema with scientific material profiles, property observations,
measurement conditions, versioned observation trails and material–application compatibility. Batch 04
adds the industrial knowledge graph: node registry, typed relationships with provenance, facilities,
industrial processes with versioning, resource flows, symbiosis pathways and graph review events.

PostGIS geometry columns are not used in Batch 04 (PostGIS is unavailable in the build environment);
facility coordinates are stored as numeric latitude/longitude and can be promoted to PostGIS later.

## 2. Entity-relationship model

```mermaid
erDiagram
    ORGANISATIONS ||--o{ USERS : "employs (RESTRICT)"
    ORGANISATIONS ||--o{ AUDIT_EVENTS : "owns audit trail (RESTRICT)"
    USERS ||--o{ REFRESH_TOKENS : "has sessions (CASCADE)"
    USERS |o--o{ AUDIT_EVENTS : "acts in (SET NULL)"
    MATERIAL_CONCEPTS ||--o{ MATERIAL_PROFILES : "linked to (RESTRICT)"
    MATERIAL_CONCEPTS ||--o{ MATERIAL_PROPERTY_OBSERVATIONS : "linked to (RESTRICT)"
    MATERIAL_PROFILES ||--o{ MATERIAL_PROPERTY_OBSERVATIONS : "has observations (CASCADE)"
    MATERIAL_PROPERTY_DEFINITIONS ||--o{ MATERIAL_PROPERTY_OBSERVATIONS : "defines (RESTRICT)"
    ORGANISATIONS ||--o{ MATERIAL_PROPERTY_OBSERVATIONS : "provides (RESTRICT)"
    MATERIAL_PROFILES ||--o{ MEASUREMENT_CONDITIONS : "linked via observation (SET NULL)"
    MEASUREMENT_CONDITIONS ||--o{ MATERIAL_PROPERTY_OBSERVATIONS : "describes (CASCADE)"
    EVIDENCE_RECORDS ||--o{ MATERIAL_PROPERTY_OBSERVATIONS : "evidence for (SET NULL)"
    EXTRACTION_VERSIONS ||--o{ MATERIAL_PROPERTY_OBSERVATIONS : "extracted from (SET NULL)"
    OBSERVATION_VERSIONS ||--o{ MATERIAL_PROPERTY_OBSERVATIONS : "audit trail for (CASCADE)"
    OBSERVATION_VERSIONS ||--o{ EXTRACTION_VERSIONS : "versions of (CASCADE)"
```

## 3. New tables added in Batch 03 Prompt 02

### `material_profiles`

Links profiles to canonical material concepts. Supports profile types:
- `GLOBAL_REFERENCE` (organisation_id NULL)
- `ORGANISATION` (organisation_id set)
- `FACILITY` (facility_reference set)
- `BATCH` (batch identity retained)
- `HISTORICAL` (preserved immutably)

Columns: id, material_concept_id, organisation_id, profile_type, profile_name,
description, geographic_scope, industrial_sector, facility_reference,
source_classification, profile_status, created_at, updated_at

### `material_property_observations`

First-class scientific observations. Key fields:
- raw_value (preserved exactly, never overwritten)
- numeric_value / text_value / boolean_value (where applicable)
- raw_unit / canonical_unit / normalised_value
- measurement_basis, measurement_method, test_standard
- sample_identifier, sample_date, measurement_date, observed_at
- source_type, evidence_record_id, extraction_version_id
- organisation_id, facility_reference, observation_status, confidence_score
- is_superseded, superseded_by_version_id
- measurement_condition_id (link to MeasurementCondition)

### `measurement_conditions`

Captures environmental and experimental conditions:
- temperature_celsius, pressure_pa, moisture_basis, dry_wet_basis
- sample_preparation, particle_size_fraction, test_method, testing_standard
- instrument_or_laboratory, measurement_duration_minutes, environmental_conditions

### `observation_versions`

Audit trail for observation corrections. When a measurement is corrected,
a new version record is created rather than overwriting. Each version
captures the full state of the observation at that point.

### `material_property_definitions`

Property registry with:
- property_code, preferred_name, description
- property_category, data_type, measurement_dimension
- canonical_unit, is_quantitative, is_condition_dependent
- applicable_material_types, valid_measurement_units
- min_value, max_value, ontology_version

## 4. Existing tables (Batch 01 and Batch 02)

[Existing table list unchanged - see previous schema version]

## 5. New tables added in Batch 04 (knowledge graph)

### `graph_nodes`

Lightweight registry entry pointing at a domain entity. Never duplicates domain attributes.

Columns: id, entity_type, entity_id, organisation_id (NULL = global reference),
display_name, canonical_identifier, node_status (ACTIVE/INACTIVE/PROPOSED/UNDER_REVIEW/RETIRED),
source_type, description, created_at, updated_at.
Unique constraint on (entity_type, entity_id). Indexes on (entity_type, entity_id),
(organisation_id, node_status), (entity_type, node_status).

### `graph_relationships`

Typed, directed relationship between two graph nodes.

Columns: id, source_node_id, target_node_id, relationship_type,
relationship_description, relationship_status (PROPOSED/UNDER_REVIEW/VERIFIED/REJECTED/EXPIRED/RETIRED),
organisation_id, source_reference, evidence_reference, verification_status,
confidence_metadata (JSONB), valid_from, valid_until, created_at, updated_at.
Foreign keys to graph_nodes (source/target, CASCADE) and organisations.

### `graph_relationship_evidence`

Provenance record linking a relationship to an evidence record.

Columns: id, graph_relationship_id, evidence_record_id, organisation_id, contributed_by_user_id,
provenance_type, source_document, source_observation, source_facility_record, source_process_record,
extracted_text, page_or_table_location, verification_state, created_at, updated_at.

### `facilities`

Industrial site operated by an organisation, with explicit data quality.

Columns: id, organisation_id, name, facility_type, industrial_sector, address, country, state, city,
latitude, longitude, status, description, verification_status (UNVERIFIED/PENDING/VERIFIED/REJECTED),
data_source (USER_ENTERED/DOCUMENT_EXTRACTED/INDEPENDENTLY_VERIFIED/INFERRED), created_at, updated_at.

### `industrial_processes` and `industrial_process_versions`

Manufacturing / treatment / recovery process operated at a facility, with version history.

Processes: id, process_code, process_name, process_category, description, industrial_sector,
facility_id, organisation_id, status, process_version, evidence_reference, created_at, updated_at.

Versions: id, industrial_process_id, version_number, frozen copy of process fields, superseded_at,
superseded_by_user_id, created_at, updated_at.

### `resource_flows`

Material flow between source and destination entities.

Columns: id, source/destination facility/process/application ids, source_material_id,
material_profile_id, batch_reference, flow_type (MATERIAL_INPUT/PRODUCT_OUTPUT/WASTE_OUTPUT/
BYPRODUCT_OUTPUT/RECOVERED_RESOURCE/POTENTIAL_RESOURCE_FLOW/ACTUAL_RESOURCE_TRANSFER),
quantity, quantity_unit, reporting_period, flow_status, evidence_reference, verification_status,
organisation_id, created_at, updated_at.
Potential vs actual flows strictly distinguished; quantity+unit required together.

### `industrial_symbiosis_pathways` and `pathway_stages`

Ordered sequence of industrial relationships from generation to a potential receiving application.

Pathways: id, pathway_name, description, starting_node_id, ending_node_id,
pathway_status (PROPOSED/UNDER_REVIEW/PARTIALLY_VERIFIED/VERIFIED/REJECTED/RETIRED),
pathway_version, organisation_id, evidence_references, reviewed_by_user_id, reviewed_at,
review_notes, created_at, updated_at.

Stages: id, pathway_id, stage_order, stage_type, node_id, relationship_id, description,
evidence_reference, status, created_at, updated_at.

### `graph_review_events`

Append-only audit of relationship and pathway review actions.

Columns: id, organisation_id, actor_user_id, action (CREATED/UPDATED/VERIFIED/REJECTED/RETIRED),
entity_type, entity_id, metadata (JSONB), created_at.


| Item | Value |
|---|---|
| Application role | `circuit_user` (LOGIN, owns both local databases) |
| Development database | `circuit` |
| Isolated test database | `circuit_test` |
| Extension | `postgis` enabled in both databases |

`scripts/setup_macos.sh` creates the role with a generated password, creates both databases, assigns
ownership to `circuit_user` and enables PostGIS in each. The test database name must end in `_test`;
`pytest` refuses any other target.

No application table is created at startup. All schema changes go through Alembic.

## 2. Entity-relationship model

```mermaid
erDiagram
    ORGANISATIONS ||--o{ USERS : "employs (RESTRICT)"
    ORGANISATIONS ||--o{ AUDIT_EVENTS : "owns audit trail (RESTRICT)"
    USERS ||--o{ REFRESH_TOKENS : "has sessions (CASCADE)"
    USERS |o--o{ AUDIT_EVENTS : "acts in (SET NULL)"
    REFRESH_TOKENS |o--o| REFRESH_TOKENS : "replaced_by (SET NULL)"

    ORGANISATIONS {
        uuid id PK
        varchar name
        varchar slug UK
        text description
        varchar industry_type
        varchar country
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }
    USERS {
        uuid id PK
        uuid organisation_id FK
        varchar email UK
        varchar full_name
        varchar password_hash
        user_role role
        boolean is_active
        boolean is_verified
        timestamptz last_login_at
        timestamptz created_at
        timestamptz updated_at
    }
    REFRESH_TOKENS {
        uuid id PK
        uuid user_id FK
        uuid family_id
        varchar token_hash UK
        timestamptz expires_at
        timestamptz revoked_at
        uuid replaced_by_id FK
        timestamptz created_at
    }
    AUDIT_EVENTS {
        uuid id PK
        uuid organisation_id FK
        uuid actor_user_id FK
        varchar action
        varchar entity_type
        uuid entity_id
        jsonb metadata
        timestamptz created_at
    }
```

## 3. Conventions

- **Primary keys:** PostgreSQL `UUID`, generated by Python `uuid.uuid4()` with server fallback
  `gen_random_uuid()` (built into PostgreSQL 18; no `pgcrypto` dependency).
- **Timestamps:** `TIMESTAMPTZ` (`DateTime(timezone=True)`), server default `now()`, application
  defaults/updates in UTC (`datetime.now(UTC)`).
- **Naming convention:** SQLAlchemy metadata naming convention produces deterministic constraint
  names (`pk_`, `uq_`, `fk_`, `ck_`, `ix_`); Alembic migration spells names explicitly to match.
- **JSON:** PostgreSQL `JSONB` for extensible audit metadata.
- **No raw secrets:** only Argon2id password hashes and SHA-256 refresh-token digests are stored.

## 4. Tables

### 4.1 `public.user_role` (enum)

Values: `ADMIN`, `ANALYST`, `OPERATOR`, `VIEWER`.

The role column is a native PostgreSQL enum, not a free string. Role changes are not exposed through
any public write endpoint in Batch 01.

### 4.2 `organisations`

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK `pk_organisations` |
| `name` | VARCHAR(160) | no | — | `ck_organisations_name_not_blank`: `length(trim(name)) > 0` |
| `slug` | VARCHAR(80) | no | — | `uq_organisations_slug`; `ck_organisations_slug_format`: `^[a-z0-9]+(-[a-z0-9]+)*$` |
| `description` | TEXT | yes | NULL | Free text, API max 1000 chars |
| `industry_type` | VARCHAR(100) | yes | NULL | Free text |
| `country` | VARCHAR(100) | yes | NULL | Free text (ISO code recommended, not enforced yet) |
| `is_active` | BOOLEAN | no | `true` | Inactive organisations cannot authenticate or refresh |
| `created_at` | TIMESTAMPTZ | no | `now()` | UTC |
| `updated_at` | TIMESTAMPTZ | no | `now()` | Updated by the ORM on service writes |

Slugs are generated from organisation names with `slugify()`; collisions receive a random 6-hex
suffix (e.g. `shared-name-a1b2c3`). Explicit slugs can be supplied through the admin-only create
endpoint and are validated against the same pattern.

### 4.3 `users`

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK `pk_users` |
| `organisation_id` | UUID | no | — | FK → `organisations.id`, `ON DELETE RESTRICT`, indexed |
| `email` | VARCHAR(320) | no | — | `uq_users_email`; normalised to lower-case before storage |
| `full_name` | VARCHAR(120) | no | — | `ck_users_full_name_not_blank` |
| `password_hash` | VARCHAR(255) | no | — | Argon2id encoded hash (`$argon2id$...`) |
| `role` | `user_role` | no | `'VIEWER'::user_role` | Self-registration sets `ADMIN` explicitly |
| `is_active` | BOOLEAN | no | `true` | Inactive users cannot log in or use access tokens |
| `is_verified` | BOOLEAN | no | `false` | Email verification is future work |
| `last_login_at` | TIMESTAMPTZ | yes | NULL | Updated on successful login |
| `created_at` | TIMESTAMPTZ | no | `now()` | UTC |
| `updated_at` | TIMESTAMPTZ | no | `now()` | Updated by the ORM |

Constraints and indexes:

- PK `pk_users`
- Unique `uq_users_email`
- FK `fk_users_organisation_id_organisations` (`ON DELETE RESTRICT`)
- Check `ck_users_full_name_not_blank`
- Index `ix_users_organisation_id` for tenant-scoped queries

Deleting an organisation with users is blocked by the FK. No delete endpoints exist in Batch 01.

### 4.4 `refresh_tokens`

One row per issued refresh token. This table is deliberately separate from the initial three-table
sketch because server-side rotation and revocation require persistent state.

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK `pk_refresh_tokens` |
| `user_id` | UUID | no | — | FK → `users.id`, `ON DELETE CASCADE` |
| `family_id` | UUID | no | — | Groups all rotations descended from one login; indexed |
| `token_hash` | VARCHAR(64) | no | — | SHA-256 hex digest of the raw token; `uq_refresh_tokens_token_hash`; `ck_refresh_tokens_token_hash_length` (`length = 64`) |
| `expires_at` | TIMESTAMPTZ | no | — | `now + REFRESH_TOKEN_EXPIRE_DAYS` at issue time |
| `revoked_at` | TIMESTAMPTZ | yes | NULL | Set on rotation, logout, expiry detection, reuse response or session invalidation |
| `replaced_by_id` | UUID | yes | NULL | Self-FK → `refresh_tokens.id`, `ON DELETE SET NULL`; audit link to the rotated successor |
| `created_at` | TIMESTAMPTZ | no | `now()` | UTC |

Constraints and indexes:

- PK `pk_refresh_tokens`
- Unique `uq_refresh_tokens_token_hash`
- FK `fk_refresh_tokens_user_id_users` (`ON DELETE CASCADE`)
- FK `fk_refresh_tokens_replaced_by_id_refresh_tokens` (`ON DELETE SET NULL`)
- Check `ck_refresh_tokens_token_hash_length`
- Index `ix_refresh_tokens_family_id`
- Composite index `ix_refresh_tokens_user_family (user_id, family_id)`

**Raw refresh tokens are never stored.** The raw 48-byte URL-safe value exists only in the response
cookie and in memory during the request. Refresh lookup uses `SELECT … FOR UPDATE` on `token_hash`
to serialise rotation and reuse handling.

Revocation lifecycle:

1. Login → new `family_id`, new row, cookie set.
2. Refresh → old row gets `revoked_at` and `replaced_by_id = new.id`; new row in same family.
3. Reuse of any revoked row → all rows in that family get `revoked_at`; `401 refresh_token_reused`.
4. Logout → all active rows in the family get `revoked_at`; cookie cleared.
5. Expired token presented → family revoked; `401 refresh_token_expired`.
6. Inactive user/organisation → family revoked; `401 session_invalid`.

No cleanup job exists yet for long-expired rows; this is a future maintenance task.

### 4.5 `audit_events`

Append-only organisation audit log.

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK `pk_audit_events` |
| `organisation_id` | UUID | no | — | FK → `organisations.id`, `ON DELETE RESTRICT` |
| `actor_user_id` | UUID | yes | NULL | FK → `users.id`, `ON DELETE SET NULL`; null for future system actors |
| `action` | VARCHAR(100) | no | — | Dot-namespaced action, e.g. `auth.login`, `organisation.updated` |
| `entity_type` | VARCHAR(80) | no | — | e.g. `user`, `organisation`, `refresh_token_family` |
| `entity_id` | UUID | yes | NULL | Affected entity identifier |
| `metadata` | JSONB | no | `'{}'::jsonb` | Structured context (changed fields, slug, model/algorithm versions later) |
| `created_at` | TIMESTAMPTZ | no | `now()` | UTC |

Constraints and indexes:

- PK `pk_audit_events`
- FK `fk_audit_events_organisation_id_organisations` (`ON DELETE RESTRICT`)
- FK `fk_audit_events_actor_user_id_users` (`ON DELETE SET NULL`)
- Index `ix_audit_events_actor_user_id`
- Composite index `ix_audit_events_entity (entity_type, entity_id)`
- Composite index `ix_audit_events_org_created_at (organisation_id, created_at)`

ORM note: SQLAlchemy's declarative `Base.metadata` attribute is reserved, so the mapped attribute is
`AuditEvent.event_metadata`, mapped to the physical column name `metadata`. The API exposes it as
`metadata`.

**Actions currently written:**

| Action | When | Entity type | Metadata |
|---|---|---|---|
| `auth.registered` | New organisation + admin created | `user` | `{"organisation_slug": "..."}` |
| `auth.login` | Successful login | `user` | `{}` |
| `auth.logout` | Active session logged out | `user` | `{}` |
| `auth.refresh_token_reuse_detected` | Revoked refresh token replayed | `refresh_token_family` | `{}` |
| `user.profile_updated` | Profile PATCH changed a field | `user` | `{"fields": ["full_name"]}` |
| `organisation.created` | Admin created another organisation record | `organisation` | `{"slug": "..."}` |
| `organisation.updated` | Organisation PATCH changed fields | `organisation` | `{"fields": [...]}` |

**Append-only enforcement:** migration `0001_initial` creates:

```sql
CREATE FUNCTION prevent_audit_event_mutation() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'audit_events is append-only';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER audit_events_append_only
BEFORE UPDATE OR DELETE ON audit_events
FOR EACH ROW EXECUTE FUNCTION prevent_audit_event_mutation();
```

`AuditEventRepository` exposes only `add()` and organisation-scoped `list_for_organisation()`. Tests
verify that both `UPDATE` and `DELETE` raise the trigger error and that the row count is unchanged.
The trigger is defence in depth; production should also separate migration/owner privileges from the
runtime role so the runtime role cannot drop the trigger.


### 4.6 `industrial_documents` (Batch 02 Prompt 01)

The document registry for industrial ingestion. One row per accepted upload; originals are stored
outside the frontend tree and addressed by UUID key.

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK `pk_industrial_documents` |
| `organisation_id` | UUID | no | — | FK → `organisations.id`, `ON DELETE RESTRICT`, indexed |
| `uploaded_by` | UUID | no | — | FK → `users.id`, `ON DELETE RESTRICT` |
| `original_filename` | VARCHAR(255) | no | — | User-provided name; never used on disk |
| `storage_key` | VARCHAR(512) | no | — | `uq_industrial_documents_storage_key`; `<org>/<doc>/original` |
| `mime_type` | VARCHAR(128) | no | — | Verified MIME type, not the browser-supplied value |
| `detected_format` | `document_format` | no | — | Native enum: PDF, DOCX, XLSX, CSV |
| `file_extension` | VARCHAR(16) | no | — | Lower-cased extension from the sanitised filename |
| `file_size_bytes` | BIGINT | no | — | `ck_industrial_documents_file_size_non_negative` |
| `sha256_checksum` | VARCHAR(64) | no | — | `ck_industrial_documents_sha256_checksum_length` (`length = 64`) |
| `status` | `document_status` | no | `'ACTIVE'` | ACTIVE / ARCHIVED / DELETED (soft-delete) |
| `processing_status` | `document_processing_status` | no | `'UPLOADED'` | UPLOADED / QUEUED / PROCESSING / COMPLETED / PARTIAL / FAILED |
| `upload_source` | VARCHAR(50) | no | `'web_upload'` | Source of the upload |
| `document_category` | VARCHAR(100) | yes | NULL | Optional caller-supplied category |
| `description` | TEXT | yes | NULL | Optional caller-supplied description |
| `source_reference` | VARCHAR(255) | yes | NULL | Optional caller-supplied reference |
| `created_at` | TIMESTAMPTZ | no | `now()` | UTC |
| `updated_at` | TIMESTAMPTZ | no | `now()` | UTC |
| `deleted_at` | TIMESTAMPTZ | yes | NULL | Soft-delete timestamp |

Indexes: `ix_industrial_documents_organisation_id`, `ix_industrial_documents_created_at`,
`ix_industrial_documents_sha256_checksum`, `ix_industrial_documents_processing_status`,
`ix_industrial_documents_status`, composite `ix_industrial_documents_org_checksum` and
`ix_industrial_documents_org_created_at`, plus the partial unique index
`uq_industrial_documents_org_sha_active` on `(organisation_id, sha256_checksum) WHERE status <> 'DELETED'`,
which enforces per-organisation duplicate detection while allowing re-upload after soft-delete.

### 4.7 `ingestion_jobs` (Batch 02 Prompt 01)

Persisted ingestion processing jobs with bounded retries.

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK `pk_ingestion_jobs` |
| `organisation_id` | UUID | no | — | FK → `organisations.id`, `ON DELETE RESTRICT`, indexed |
| `document_id` | UUID | no | — | FK → `industrial_documents.id`, `ON DELETE CASCADE`, indexed |
| `job_type` | `ingestion_job_type` | no | `'INGESTION'` | Native enum: INGESTION |
| `status` | `ingestion_job_status` | no | `'QUEUED'` | QUEUED / RUNNING / COMPLETED / PARTIAL / FAILED / CANCELLED |
| `progress_percentage` | INTEGER | no | `0` | `ck_ingestion_jobs_progress_range` (0–100) |
| `current_stage` | VARCHAR(64) | yes | NULL | Pipeline stage (VERIFY_STORAGE, VERIFY_METADATA, ...) |
| `attempt_count` | INTEGER | no | `0` | `ck_ingestion_jobs_attempt_count_non_negative` |
| `max_attempts` | INTEGER | no | `3` | `ck_ingestion_jobs_max_attempts_positive` |
| `error_code` | VARCHAR(80) | yes | NULL | Safe client-visible code |
| `error_message` | TEXT | yes | NULL | No stack traces or storage paths |
| `duration_ms` | INTEGER | yes | NULL | Wall-clock processing duration |
| `started_at` | TIMESTAMPTZ | yes | NULL | First RUNNING transition |
| `completed_at` | TIMESTAMPTZ | yes | NULL | Terminal transition |
| `created_at` | TIMESTAMPTZ | no | `now()` | UTC |
| `updated_at` | TIMESTAMPTZ | no | `now()` | UTC |

Indexes: `ix_ingestion_jobs_organisation_id`, `ix_ingestion_jobs_document_id`,
`ix_ingestion_jobs_status`, `ix_ingestion_jobs_org_status`, `ix_ingestion_jobs_created_at`.

### 4.8 `document_processing_events` (Batch 02 Prompt 01)

Append-only ingestion lifecycle events; extraction in Prompt 02 attaches its events here for a
unified provenance timeline.

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK `pk_document_processing_events` |
| `organisation_id` | UUID | no | — | FK → `organisations.id`, `ON DELETE RESTRICT`, indexed |
| `document_id` | UUID | no | — | FK → `industrial_documents.id`, `ON DELETE CASCADE`, indexed |
| `job_id` | UUID | yes | NULL | FK → `ingestion_jobs.id`, `ON DELETE SET NULL`, indexed |
| `event_type` | VARCHAR(64) | no | — | DOCUMENT_UPLOADED, DOCUMENT_VALIDATED, DOCUMENT_QUEUED, DOCUMENT_PROCESSING_STARTED, DOCUMENT_PROCESSING_COMPLETED, DOCUMENT_PROCESSING_FAILED |
| `stage` | VARCHAR(64) | yes | NULL | Pipeline stage |
| `message` | TEXT | yes | NULL | Human-readable event message |
| `metadata` | JSONB | no | `'{}'::jsonb` | Structured event payload (exposed as `metadata` in the API) |
| `created_at` | TIMESTAMPTZ | no | `now()` | UTC |

Indexes: `ix_document_processing_events_organisation_id`,
`ix_document_processing_events_document_id`, `ix_document_processing_events_job_id`,
`ix_document_processing_events_doc_created_at` (`(document_id, created_at)` for chronological
timeline queries).


## 5. Tenant-isolation rules
- Every tenant-owned table must include `organisation_id NOT NULL` with a FK to `organisations.id`.
- Every service call receives the authenticated `User`; organisation context comes from
  `current_user.organisation_id`.
- Every repository read/write on tenant data takes `organisation_id` and includes it in the WHERE
  clause. `AuditEventRepository.list_for_organisation` and `OrganisationRepository.get_by_id` follow
  this pattern; future resource/facility repositories must do the same.
- Path parameters containing another organisation's UUID produce `404 organisation_not_found`, not
  `403`, to avoid disclosing existence.
- PostgreSQL Row-Level Security (RLS) is **not** enabled in Batch 01. Application-level enforcement
  is tested. RLS can be added as defence in depth once a separate non-owner runtime role exists.

## 6. Geospatial foundation

Migration `0001_initial` runs `CREATE EXTENSION IF NOT EXISTS postgis` before creating tables. The
extension is verified in two places:

- readiness endpoint (`GET /api/v1/health/ready`) reports `postgis: enabled` and `postgis_version`;
- migration tests query `pg_extension`/`pg_tables` and assert PostGIS 3.x plus all four tables.

No geometry/geography columns exist yet. Future facility and logistics tables should use PostGIS
types (for example `geometry(Point, 4326)` with GiST indexes) and add migrations rather than
modifying `0001_initial`. Downgrading `0001_initial` intentionally leaves PostGIS installed because
the extension is shared infrastructure and may pre-date CIRCUIT's tables.

## 7. Migrations

```bash
cd backend
alembic upgrade head        # apply to DATABASE_URL (development)
alembic downgrade base      # drop CIRCUIT tables (leaves PostGIS)
alembic current             # show current revision
alembic check               # compare metadata against live schema
```

Implementation details:

- `alembic/env.py` adds `backend/` to `sys.path`, imports `app.models` so every model is registered
  on `Base.metadata`, reads `DATABASE_URL` from `Settings` (escaped for ConfigParser), and disables
  logging reconfiguration side effects.
- `include_object` ignores reflected tables that are not in `Base.metadata`. PostGIS creates
  `spatial_ref_sys` in `public`; without this filter `alembic check` would report a false "removed
  table" drift.
- `sqlalchemy.url` is not hardcoded in `alembic.ini`.
- Migration `0001_initial` creates the enum, tables, constraints, indexes and append-only trigger
explicitly. Migration `0002_ingestion` adds the native enums, `industrial_documents`,
`ingestion_jobs` and `document_processing_events` tables with their indexes (including the partial
unique checksum index). `alembic check` passes with "No new upgrade operations detected."
- Tests run `alembic downgrade base` then `alembic upgrade head` against `circuit_test` at session
  start, which exercises both directions of the migration.

## 8. Session management and pooling

`app/db/session.py`:

```python
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    pool_recycle=1800,
    pool_timeout=10,
)
SessionLocal = sessionmaker(bind=engine, class_=Session, autoflush=False, expire_on_commit=False)
```

- `get_db()` yields a request-scoped session, rolls back on exception and always closes.
- Tests override `get_db` with one savepoint-backed session per test; the outer transaction is
  rolled back after each test, so tests never leak rows or need destructive table truncation.
- Services call `commit()` for multi-step units (registration, login, token rotation, updates) so
  audits and state changes are atomic. `IntegrityError` paths roll back and raise typed conflicts.
- `GET /api/v1/health/ready` executes `SELECT 1` and checks `pg_extension` for PostGIS through the
  request session.

## 9. Future schema changes anticipated

These are not present yet and should be added by their respective batches:

- `industrial_resources` with material category, quantity, availability window, facility FK,
  provenance and status.
- `source_documents` / `evidence_references` with object-storage URIs, checksums, page/section
  anchors and extraction metadata.
- Material property observations with units, method, confidence score, model version and algorithm
  version.
- Compatibility assessments (ECHO-Match), treatment pathways (PATHFINDER), optimisation runs
  (SYNERGY-OPT), simulation scenarios and material passports.

All future tenant data must continue the UUID, UTC timestamp, `organisation_id`, FK, audit and
migration conventions above.

## 10. Phase 2: Organisation Governance Schema

Batch 04 introduced the following governance tables (migration `0014_phase2_governance`):

### `organisation_memberships`

Links a user to an organisation with a status and role. Supports multi-organisation access.

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK |
| `user_id` | UUID | no | — | FK → users.id (CASCADE) |
| `organisation_id` | UUID | no | — | FK → organisations.id (RESTRICT) |
| `status` | membership_status | no | 'PENDING' | PENDING / ACTIVE / SUSPENDED / REVOKED / EXPIRED |
| `role` | String(32) | no | 'VIEWER' | Membership role within the organisation |
| `invited_by_user_id` | UUID | yes | — | FK → users.id (SET NULL) |
| `invited_at` | TIMESTAMPTZ | yes | — | |
| `accepted_at` | TIMESTAMPTZ | yes | — | |
| `expires_at` | TIMESTAMPTZ | yes | — | Invitation/membership expiry |
| `created_at`, `updated_at` | TIMESTAMPTZ | no | `now()` | |

Unique constraint on (user_id, organisation_id). Indexes on user_id, (organisation_id, status),
(user_id, status).

### `organisation_invitations`

Time-bound invitations for users to join an organisation.

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK |
| `organisation_id` | UUID | no | — | FK → organisations.id (CASCADE) |
| `email` | String(320) | no | — | Invitee email |
| `role` | String(32) | no | 'VIEWER' | Proposed membership role |
| `invited_by_user_id` | UUID | no | — | FK → users.id (SET NULL) |
| `token` | String(255) | no | — | Unique unguessable token (hashed at rest) |
| `expires_at` | TIMESTAMPTZ | no | — | Invitation expiry |
| `accepted_at` | TIMESTAMPTZ | yes | — | |
| `accepted_by_user_id` | UUID | yes | — | FK → users.id (SET NULL) |
| `created_at`, `updated_at` | TIMESTAMPTZ | no | `now()` | |

Check constraint: `expires_at > created_at`.

### `evidence_access_grants`

Time-bound, revocable grants of access to specific documents for defined parties.

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK |
| `document_id` | UUID | no | — | FK → industrial_documents.id (CASCADE) |
| `grantee_organisation_id` | UUID | no | — | FK → organisations.id (CASCADE) |
| `grantee_user_id` | UUID | yes | — | FK → users.id (SET NULL) |
| `transaction_id` | UUID | yes | — | Optional transaction scope |
| `granted_by_user_id` | UUID | no | — | FK → users.id (SET NULL) |
| `expires_at` | TIMESTAMPTZ | no | — | Grant expiry |
| `revoked_at` | TIMESTAMPTZ | yes | — | Revocation timestamp |
| `created_at`, `updated_at` | TIMESTAMPTZ | no | `now()` | |

Check constraint: `expires_at > created_at`.

### `permits`

Regulatory permits held by an organisation for a facility.

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK |
| `facility_id` | UUID | no | — | FK → facilities.id (CASCADE) |
| `organisation_id` | UUID | no | — | FK → organisations.id (CASCADE) |
| `permit_type` | permit_type | no | — | Permit type enum |
| `permit_reference` | String(255) | no | — | Permit reference number |
| `issuing_authority` | String(255) | no | — | Issuing authority |
| `issue_date` | Date | no | — | Issue date |
| `expiry_date` | Date | no | — | Expiry date |
| `supporting_document_id` | UUID | yes | — | FK → industrial_documents.id (SET NULL) |
| `review_status` | permit_review_status | no | 'PENDING' | PENDING / UNDER_REVIEW / APPROVED / REJECTED / EXPIRED |
| `requirement_metadata` | JSONB | yes | — | Configurable requirements by material/activity/regulation |
| `created_at`, `updated_at` | TIMESTAMPTZ | no | `now()` | |

Check constraint: `expiry_date > issue_date`.

### Extended `organisations`

Added columns: `business_types` (text array), `legal_name`, `registration_number`,
`organisation_type`, `registered_address`, `contact_email`, `contact_phone`,
`verification_status` (DRAFT/SUBMITTED/UNDER_REVIEW/VERIFIED/REJECTED/SUSPENDED, default DRAFT),
`verification_documents` (JSONB), `submitted_by_user_id`, `reviewer_user_id`, `reviewed_at`,
`rejection_reason`, `verification_history` (JSONB).

### Native enums added

- `membership_status`: PENDING, ACTIVE, SUSPENDED, REVOKED, EXPIRED
- `permit_type`: WASTE_CARRIER, WASTE_BROKER, ENVIRONMENTAL_PERMIT, DISCHARGE_CONSENT,
  AIR_QUALITY_PERMIT, HAZARDOUS_MATERIALS, TRANSPORT_LICENCE, PLANNING_PERMISSION, OTHER
- `permit_review_status`: PENDING, UNDER_REVIEW, APPROVED, REJECTED, EXPIRED

### Row-Level Security (RLS)

RLS is enabled on all tenant-owned tables (organisations, users, organisation_memberships,
organisation_invitations, evidence_access_grants, permits, facilities, industrial_documents,
ingestion_jobs, document_processing_events, audit_events). Tenant context is derived from the
authenticated membership via the `circuit.tenant_org_id` setting, set transaction-scoped on each
authenticated request. FORCE RLS is intentionally not applied yet pending a separate non-owner
runtime role.

### Phase 4: Explainable matching schema (migration 0016_explainable_matching, additive)

New tables, all tenant-scoped by `organisation_id` with RLS policies and GiST indexes where
relevant:

#### `delivery_locations`

Buyer delivery locations used for distance queries and geographic filtering.

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK |
| `organisation_id` | UUID | no | — | FK → organisations.id (CASCADE); RLS |
| `name` | String(255) | no | — | |
| `address` | String(2000) | yes | — | |
| `city`, `state`, `country` | String(100) | yes | — | |
| `latitude`, `longitude` | Double precision | yes | — | Must be provided together |
| `location_geography` | geography(Point,4326) | yes | generated | Generated from lat/lon; GiST index |
| `is_active` | Boolean | no | true | |
| `created_at`, `updated_at` | TIMESTAMPTZ | no | `now()` | |

#### `match_scoring_configs`

Versioned, immutable commercial scoring configurations. New versions are inserted; the active
version is flipped by deactivating the previous one (historical runs keep their version reference).

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK |
| `config_version` | String(64) | no | unique | e.g. `phase4.default.v1` |
| `description` | Text | no | — | Documented weight assumptions |
| `weights` | JSONB | no | — | Exactly the 7 documented keys; non-negative, sum 1.0 |
| `assumptions` | JSONB | no | — | Documented, e.g. `timing_ideal_lead_days`, `run_ttl_hours` |
| `is_active` | Boolean | no | false | |
| `created_by_user_id` | UUID | yes | — | FK → users.id (SET NULL) |
| `created_at`, `updated_at` | TIMESTAMPTZ | no | `now()` | |

Seeded baseline `phase4.default.v1`: evidence 0.20, quality 0.20, cost 0.20, distance 0.15,
quantity 0.10, timing 0.10, delivery_constraints 0.05; assumptions `timing_ideal_lead_days: 30`,
`run_ttl_hours: 24`.

#### `match_cost_assumption_profile`

Organisation-owned delivered-cost assumptions (no rates invented by the engine).

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK |
| `organisation_id` | UUID | no | — | FK → organisations.id (CASCADE); RLS |
| `name` | String(255) | no | — | |
| `currency` | String(3) | no | — | ISO 4217 |
| `freight_rate_per_tonne_km` | Numeric(20,4) | no | — | |
| `handling_cost_per_tonne` | Numeric(20,2) | no | — | |
| `tax_rate_percent` | Numeric(6,2) | no | — | 0–100 |
| `supplier_contribution_per_tonne` | Numeric(20,2) | no | — | |
| `notes` | Text | yes | — | |
| `is_active` | Boolean | no | true | |
| `created_by_user_id` | UUID | yes | — | |
| `created_at`, `updated_at` | TIMESTAMPTZ | no | `now()` | |

#### `match_runs`

Append-only match run record.

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | `gen_random_uuid()` | PK |
| `organisation_id` | UUID | no | — | RLS |
| `requested_by_user_id` | UUID | yes | — | |
| `demand_listing_id` / `supply_listing_id` | UUID | yes | — | FK → listings; own-side required by perspective |
| `perspective` | String | no | — | BUYER / SELLER |
| `match_version` | String | no | — | `4.0.0` |
| `scoring_config_id` / `scoring_config_version` | — | no | — | Version used; never mutated after run |
| `status` | String | no | — | COMPLETED / EXPIRED / INVALIDATED |
| `trigger` | String | no | — | MANUAL / REEVALUATION |
| `supersedes_run_id` | UUID | yes | — | FK → match_runs.id (SET NULL) |
| `candidates_evaluated`, `eligible_count`, `ineligible_count`, `review_required_count` | Integer | no | 0 | |
| `input_fingerprint`, `assessment_fingerprint` | Text | — | — | Change-detection inputs |
| `cost_assumptions`, `filters` | JSONB | yes | — | Normalised assumptions / query filters |
| `expires_at` | TIMESTAMPTZ | yes | — | `now() + run_ttl_hours` |
| `invalidated_at`, `invalidated_reason` | TIMESTAMPTZ / Text | yes | — | Set on invalidation only |
| `created_at`, `updated_at` | TIMESTAMPTZ | no | `now()` | |

#### `match_results`

One immutable explainable result per (run, supply, demand) candidate.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `match_run_id` | UUID | no | FK → match_runs.id (RESTRICT) |
| `organisation_id` | UUID | no | RLS |
| `supply_listing_id`, `demand_listing_id` | UUID | no | FK → listings |
| `material_profile_id`, `material_concept_id` | UUID | no | Snapshots |
| `suitability_assessment_id` | UUID | yes | FK → material_application_suitability.id (SET NULL); never mutated |
| `assessment_version` | Text | no | Engine fingerprint of the assessment used |
| `assessed_at` | TIMESTAMPTZ | yes | |
| `eligibility_status` | String | no | ELIGIBLE / INELIGIBLE / REVIEW_REQUIRED |
| `rank` | Integer | yes | NULL unless eligible |
| `ranking_score` | Numeric | yes | 0–100, null unless eligible |
| `ranking_components` | JSONB | yes | Normalised components, weights, weights points |
| `positive_reasons`, `negative_reasons`, `missing_information` | JSONB | no | Tagged with visibility (BOTH / BUYER_ONLY) |
| `eligibility_checks` | JSONB | no | Module A checks with pass/fail/reason |
| `suitability_summary` | JSONB | no | Module B provenance snapshot |
| `delivered_cost` | JSONB | yes | Module D components, statuses, formula |
| `distance_estimate` | JSONB | yes | Module H straight-line estimate, labelled |
| `evidence_inspector` | JSONB | no | Per-entry access status |
| `material_profile_snapshot`, `supply_listing_snapshot`, `demand_listing_snapshot` | JSONB | no | Visibility-redacted listing snapshots |
| `source_fingerprint` | Text | no | Change-detection input |
| `created_at` | TIMESTAMPTZ | no | `generated_at` |
| `invalidated_at`, `invalidation_reason` | TIMESTAMPTZ / Text | yes | Set on invalidation only |

#### `match_decisions`

Append-only decisions on results (save / dismiss / request quote).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `organisation_id` | UUID | no | RLS |
| `match_result_id` | UUID | no | FK → match_results.id (RESTRICT) |
| `actor_user_id` | UUID | yes | — |
| `decision` | String | no | SAVED / DISMISSED / QUOTE_REQUESTED |
| `notes` | Text | yes | — |
| `quote_reference` | String(128) | yes | Server-generated `Q-…` when missing |
| `created_at` | TIMESTAMPTZ | no | `now()` |

#### Extended tables

- `supply_listings.price_basis` (String(16), default `PER_TONNE`, check `PER_TONNE`/`TOTAL`)
- `demand_listings.delivery_location_id` (UUID, FK → delivery_locations.id SET NULL)
- `facilities.location_geography` — generated `geography(Point,4326)` from lat/lon, GiST index;
  compared with `GEOGRAPHY_EXPRESSION` in `alembic/env.py` to avoid drift false positives.

No existing tables or columns were modified beyond these additive columns.

## 8. Phase 8 — Policy Intelligence (Milestone 8A)

New tables under `backend/app/modules/policy/models/`. All tenant-owned tables
carry `organisation_id`; global reference records (`organisation_id IS NULL`)
are visible to every organisation. Row-Level Security enabled as defence in
depth (`circuit.tenant_org_id`).

| Table | Purpose |
|---|---|
| `regulatory_authorities` | Issuing authorities (MoEFCC, CPCB, SPCB, e-Gazette, BIS, …). |
| `regulatory_sources` | Official source websites / repositories per authority. |
| `policy_documents` | Registered regulatory documents (Acts, Rules, Gazette notifications, …). Publication date and effective date tracked separately. |
| `policy_document_versions` | Immutable version snapshots per policy document. |
| `policy_amendments` | Explicit amendment / supersession relationships (never inferred from chronology). |
| `policy_ingestion_history` | Retrieval attempts, timestamps, hashes, outcomes. |
| `material_categories`, `industrial_activities`, `regulatory_entity_types`, `jurisdictions`, `required_evidence_types` | Reference tables (fly ash first; extensible). |
| `policy_clauses`, `policy_clause_versions` | Extracted clause candidates with page anchors, clause type, provenance. |
| `policy_extractions`, `extraction_reviews` | Candidate extractions with confidence/provenance; audited reviewer decisions (approve / reject / review_required). |

AI-extracted clauses are candidates only (`review_status = pending`); only an
approved extraction becomes a verified clause. Original extraction output and
reviewer corrections are both preserved. Historical records are never
overwritten — new versions create new rows.
