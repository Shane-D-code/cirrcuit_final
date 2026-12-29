# CIRCUIT — Migration Acceptance Report

**Audit date:** 2026-12-28/29
**Verdict: FAIL** — upgrade/downgrade mechanics pass, but `alembic check` detects significant ORM/schema metadata drift.

## Environment

- Disposable database `circuit_migration_verify`, local PostgreSQL 18.7, PostGIS 3.7.1.
- Alembic 1.20.1; 41 migration files; head `0040_malware_scanning` from baseline `0001`.
- Evidence: `/private/var/folders/d9/2l__tx31251fjff54rhrt1bc0000gn/T/opencode/migration-evidence.json`.

## Commands and timings

| Command | Result | Time |
|---|---|---|
| `alembic upgrade head` (from empty base) | PASS | 2.100s |
| `alembic downgrade base` | PASS | 0.510s |
| `alembic upgrade head` (second time) | PASS | 2.083s |
| `alembic current` | `0040_malware_scanning (head)` | — |
| `alembic check` | **FAIL** — `New upgrade operations detected: ...` | — |

## Post-migration structure

- Tables: 136; indexes: 733; FKs: 380; unique constraints: 41; check constraints: 229.
- RLS-enabled: 62; FORCE RLS: 0; policies: 144.
- Seed `match_scoring_configs`: 1 row preserved.
- PostGIS extension version: 3.7.1.

## Drift details (`alembic check`)

`alembic check` reported a large diff including:
- `modify_default` for UUID `id` columns across many tables (server default comparison drift).
- Removed/renamed/added indexes (e.g., compliance/dataset/model/listings/policy unique indexes vs constraints, `ix_*` differences).
- Constraint differences (`remove_constraint` / `add_constraint` for unique constraints and indexes).
- Column differences: `policy_embeddings.updated_at` detected as add_column; removed columns from models such as `demand_listings`/`match_results`/`orders`/`quote_requests`/`shipments` `regulatory_*` fields, `material_aliases` extra columns, `policy_ingestion_history.created_at`, `vehicles`/`transporters` index/unique differences.
- Type changes: `assessment_snapshots.snapshot_data` JSON vs JSONB, `vehicles.capacity_*` NUMERIC vs Double.
- Comment differences on many columns/tables (`modify_comment`), e.g. buyer receipts, demands, orders, organisations, policy, shipments, transporters/vehicles.

The full list is preserved in `migration-evidence.json` (`alembic_check.output`). This means the ORM metadata does not exactly match the migrated schema; future autogenerate or runtime assumptions may be unsafe.

## Conclusion

- **Upgrade/downgrade acceptance: PASS.**
- **Schema consistency acceptance: FAIL.**
- **Production migration gate: FAIL.**

## Next action

Reconcile all model definitions with migrations (or add a metadata-alignment migration), review each drift item to decide model fix vs migration fix, then re-run: fresh `upgrade head` → `downgrade base` → `upgrade head` → `alembic check` expecting "No new upgrade operations detected." Verify on staging PostgreSQL version matching production.
