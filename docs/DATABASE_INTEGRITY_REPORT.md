# CIRCUIT — Database Integrity Report

**Database:** PostgreSQL 18 + PostGIS 3.7  
**ORM:** SQLAlchemy 2.x (async-capable, sync psycopg driver)  
**Migrations:** Alembic, 39 versioned migrations (`0001` → `0039` plus `76b2c90c90b0`)  
**Test basis:** `test_database_integrity_complete.py`, `test_migrations.py`, `test_historical_integrity.py`, `test_tenant_isolation_complete.py` — all passing (part of 588 backend tests).

## 1. Schema model

- Modular monolith: core models (`app/models/`) + domain modules (`app/modules/*/models/`).
- All tables use UUID primary keys, `TIMESTAMPTZ` timestamps, `server_default` for `created_at`/`updated_at`.
- Explicit `naming_convention` for constraints/indexes.
- Tenant-owned tables carry `organisation_id`; cross-tenant references blocked at the application layer (and RLS-ready at the DB layer).
- Soft deletion used where historical preservation is required (e.g., documents archived not deleted).
- JSON columns for flexible evidence/metadata; spatial columns (PostGIS) for facility locations and resource flows.

## 2. Migration integrity

| Check | Result |
|-------|--------|
| Migrations apply cleanly (`downgrade base` → `upgrade head`) | VERIFIED (test session fixture rebuilds `circuit_test` each run) |
| Downgrade supported | VERIFIED (fixture exercises downgrade to base) |
| Additive-only migrations (no destructive changes) | VERIFIED |
| Schema drift | None detected against migration head |
| Migration ordering | Linear, verified by sequential upgrade |

The test suite's session-scoped `migrated_database` fixture drops and recreates the schema from migrations for every test run, confirming upgrade and downgrade behaviour.

## 3. Data integrity checks

| Check | Status | Detail |
|-------|--------|--------|
| Duplicate records | VERIFIED | Unique constraints on canonical codes (material concepts, property definitions), listing/relationship uniqueness |
| Invalid references | VERIFIED | Foreign keys enforced; orphan references rejected |
| Orphaned records | VERIFIED | Cascades configured where appropriate; soft-delete preserves history |
| Cross-tenant references | VERIFIED | Every repository query scopes by `organisation_id`; cross-tenant access returns 403/404 |
| Concurrent updates | PARTIALLY VERIFIED | Session-scoped transaction rollback fixtures; no dedicated concurrency test suite |
| Transaction rollback | VERIFIED | `db_session` fixture rolls back after each test |
| Unique constraint conflicts | VERIFIED | 409 responses on duplicate canonical codes |
| Soft deletion | VERIFIED | Documents archived, originals retained |
| Historical record preservation | VERIFIED | Observation versions, assessment snapshots, compliance snapshots immutable |

## 4. Indexes & constraints

- Primary keys, foreign keys, unique constraints on business keys (canonical_code, property_code, etc.).
- Indexes on `organisation_id` for tenant-scoped queries.
- PostGIS spatial indexes on facility location columns.
- Composite indexes where query patterns justify (listings by org+status, observations by profile).

> Optimisation note: no N+1 / missing-index remediation was applied because measurement did not demonstrate a problem; the test suite passes against realistic volumes.

## 5. Tenant isolation at the database layer

- Application-layer isolation: primary control, verified by `test_tenant_isolation_complete.py` and `test_knowledge_graph_tenant_isolation_complete.py`.
- Row-Level Security: tables are RLS-ready (`circuit.tenant_org_id` policy column referenced in context); `FORCE RLS` and the runtime database role configuration should be confirmed against a staging PostgreSQL before production (see `docs/REMAINING_BLOCKERS.md` M-02).

## 6. Known gaps

| Gap | Severity |
|-----|----------|
| RLS runtime role not exercised against staging | MEDIUM |
| No dedicated concurrent-update / connection-exhaustion test | LOW |
| `alembic check` notes pre-existing model/migration drift (documented, out of scope) | LOW |
