# CIRCUIT — Production Database Audit

**Audit date:** 2026-12-28/29
**Status:** FAIL (database-level RLS gate fails; migration metadata drift exists). Schema upgrade/downgrade, structural counts, and restore roundtrip pass.

## Disposable migration database (`circuit_migration_verify`)

Created fresh from `.env` connection with database name swapped; migrated with Alembic to head.

| Metric | Value |
|---|---|
| Revision | `0040_malware_scanning` |
| PostgreSQL | 18.7 (local Homebrew) |
| PostGIS | 3.7.1 |
| Tables | 136 |
| Indexes | 733 |
| Foreign keys | 380 |
| Unique constraints | 41 |
| Check constraints | 229 |
| RLS-enabled tables | 62 |
| FORCE RLS tables | 0 |
| Policies | 144 |
| `match_scoring_configs` seed rows | 1 |
| Migration files | 41 |

## Dev database `circuit` actual row counts (read-only check)

| Entity | Count |
|---|---|
| organisations | 23 |
| users | 22 |
| material_concepts | 13 |
| material_profiles | 10 |
| observations | 37 |
| supply/demand listings | 0 / 0 |
| orders | 0 |
| match_runs | 0 |
| forecast_records | 0 |
| model_registry | 0 |
| dataset_versions | 1 |
| evaluation_results | 0 |

This confirms operational ML/pilot datasets are effectively absent.

## RLS runtime verification (`circuit_rls_verify`)

- 135 public tables measured; 62 RLS enabled, 0 FORCE RLS, 144 policies.
- 73 tables lack RLS, including tenant-bearing `material_profiles`, `graph_nodes`, `graph_relationships`, `graph_relationship_evidence`, `graph_review_events`, `loads`, `shipments`, `outbox_events`, `queued_jobs`, `standards`, `transporters`, `vehicles`.
- Non-owner role `circuit_app_verify` under org A context (`11111111-1111-1111-1111-111111111111`) saw **2** `material_profiles` rows belonging to two distinct organisations (cross-tenant leak). `users` returned 0 under the same context (expected restrictive behavior).
- Runtime role `circuit_user` is a PostgreSQL superuser and bypasses RLS.
- Full details/evidence: `docs/RLS_RUNTIME_VERIFICATION.md`, `rls-runtime-evidence.json`.

## Migration acceptance

- `alembic upgrade head` from base: 2.10s PASS.
- `alembic downgrade base`: 0.51s PASS.
- `alembic upgrade head`: 2.083s PASS.
- `alembic check`: **FAIL** — "New upgrade operations detected" with extensive metadata drift (columns, indexes, constraints, comments, defaults, types). Evidence: `migration-evidence.json`.
- See `docs/MIGRATION_ACCEPTANCE_REPORT.md`.

## Backup/restore

Full local dump (plain SQL, `--no-owner --no-privileges`, gzip), restore into throwaway DB with smoke tests, and independent compare restore: all 136 table counts matched (8,503 rows each including 8,500 `spatial_ref_sys` rows), probe row preserved, revision/PostGIS/RLS counts identical. Encrypted/offsite paths blocked (`age` missing, no object-store credentials). See `docs/PRODUCTION_BACKUP_RESTORE_REPORT.md`.

## Findings

1. **CRITICAL**: Missing RLS on many tenant tables and cross-tenant read demonstrated; not safe for multi-tenant production.
2. **CRITICAL**: Application runtime uses superuser DB role.
3. **HIGH**: ORM/migration metadata drift causes `alembic check` failure; future autogenerate/migrations are unreliable until reconciled.
4. **HIGH**: No staging DB; all checks on local disposable DBs.
5. **MEDIUM**: 0 FORCE RLS means table owners bypass policies even on the 62 protected tables.
6. **MEDIUM**: The test cleanup fixture observed that DELETE on `audit_events` is blocked by an append-only trigger and used TRUNCATE for cleanup; append-only enforcement under the least-privilege production role has not been verified because no such role exists yet.

## Required remediation

Add RLS policies (USING + WITH CHECK) and FORCE RLS to all tenant-scoped tables, switch runtime to a non-owner non-superuser role, add RLS regression tests using a real non-owner login, reconcile Alembic metadata, then re-run `alembic check` and RLS verification on staging.
