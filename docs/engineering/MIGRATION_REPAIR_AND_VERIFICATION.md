# Migration Repair and Verification

## 1. Root Cause

Migration `0004_orchestration.py` created the `quality_findings.severity` column as `sa.String(length=32)` (VARCHAR). The SQLAlchemy model `QualityFinding.severity` in `app/modules/ingestion/models/extraction.py` declares it as a native PostgreSQL enum:

```python
Enum(QualityFindingSeverity, name="quality_finding_severity", native_enum=True, ...)
```

This is a pre-existing model/migration drift: the model expects a PostgreSQL enum type named `quality_finding_severity`, but migration `0004` created the column as plain `VARCHAR(32)`.

The auto-generated corrective migration `76b2c90c90b0_add_organisation_id_to_material_concepts.py` detected this drift and generated:

```python
op.alter_column('quality_findings', 'severity',
    existing_type=sa.VARCHAR(length=32),
    type_=sa.Enum('INFO', 'WARNING', 'ERROR', name='quality_finding_severity'),
    existing_nullable=False)
```

PostgreSQL requires the enum type to exist via `CREATE TYPE quality_finding_severity AS ENUM (...)` BEFORE it can be referenced in `ALTER COLUMN ... TYPE quality_finding_severity`. Alembic's autogenerate did not emit the `CREATE TYPE`, so the migration failed with:

```
sqlalchemy.exc.ProgrammingError: (psycopg.errors.UndefinedObject)
type "quality_finding_severity" does not exist
```

This caused the `migrated_database` test fixture to fail, blocking ALL 349 backend tests.

## 2. Affected Migration

- `backend/alembic/versions/76b2c90c90b0_add_organisation_id_to_material_concepts.py` (HEAD)

## 3. Files Modified

| File | Change |
|------|--------|
| `backend/alembic/versions/76b2c90c90b0_add_organisation_id_to_material_concepts.py` | Added idempotent `CREATE TYPE quality_finding_severity AS ENUM (...)` before the `alter_column` in `upgrade()`; added `DROP TYPE IF EXISTS quality_finding_severity` after reverting the column in `downgrade()`; added `postgresql_using="severity::quality_finding_severity"` to the `alter_column` for the VARCHAR→Enum cast; added `add_column('material_property_definitions', organisation_id)` and matching `drop_column` in downgrade; added index on `material_property_definitions.organisation_id`. |
| `backend/app/models/material_concept.py` | Added `organisation_id` column; added `TYPE_CHECKING` imports for `MaterialProfile` and `MaterialPropertyObservation`; removed unused `ForeignKey` import. |
| `backend/app/models/property_definition.py` | Added `organisation_id` column; added `TYPE_CHECKING` import for `MaterialPropertyObservation`; fixed import sorting. |
| `backend/app/tests/test_migrations.py` | Updated expected migration head from `0008_batch04_knowledge_graph` to `76b2c90c90b0`. |

## 4. Corrective Migration

No new migration was created. The existing corrective migration `76b2c90c90b0` was fixed in place (it was uncommitted, not yet applied to the main `circuit` database).

## 5. Migration Test Matrix

All tests run against actual PostgreSQL 18.7 with PostGIS 3.7.1:

| Test | Description | Result |
|------|-------------|--------|
| 1 | Empty database → latest migration (`upgrade head`) | ✅ Pass |
| 2 | Downgrade one revision (to `0008_batch04_knowledge_graph`) | ✅ Pass - enum type dropped |
| 3 | Re-upgrade to head | ✅ Pass - enum type recreated |
| 4 | Downgrade to base, then upgrade to head (fixture simulation) | ✅ Pass |
| 5 | Repeated test database creation (idempotent `CREATE TYPE`) | ✅ Pass |
| 6 | PostgreSQL enum existence verified | ✅ `quality_finding_severity` exists |
| 7 | `organisation_id` columns on `material_concepts` and `material_property_definitions` | ✅ Both present |
| 8 | ORM model/schema consistency | ✅ All 377 backend tests pass |

## 6. PostgreSQL / PostGIS Versions

- PostgreSQL: 18.7
- PostGIS: 3.7.1 (installed in `circuit_test`; migration 0001 skips it, installed separately)

## 7. Remaining Limitations

- The main `circuit` database is still at `0008_batch04_knowledge_graph`; migration `76b2c90c90b0` has not been applied to the main database (only to `circuit_test`). This is intentional — the migration is uncommitted and should be reviewed before applying to production.
- No `CREATE TYPE IF NOT EXISTS` support in PostgreSQL; idempotency is handled via a `DO $$ ... IF NOT EXISTS ... END $$` block.
