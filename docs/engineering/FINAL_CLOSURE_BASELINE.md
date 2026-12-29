# CIRCUIT — Final Closure Baseline Report

## 1. Repository State

| Item | Value |
|------|-------|
| Branch | `main` |
| Commit | `687bd4b` (docs: finalise Batch 04 engineering report with git state) |
| Working tree | **DIRTY** — uncommitted modifications present |

## 2. Working-Tree Modifications

**Modified (tracked):**
- `.gitignore`
- `backend/app/api/v1/endpoints/ingestion.py` — stages endpoint fix
- `backend/app/api/v1/endpoints/material_intelligence.py` — ontology org filtering + severity check fix
- `backend/app/models/material_concept.py` — added `organisation_id` column, TYPE_CHECKING imports
- `backend/app/models/property_definition.py` — added `organisation_id` column, TYPE_CHECKING imports
- `backend/requirements.txt` — added python-docx, openpyxl, pymupdf, pillow, pytesseract
- `backend/app/tests/test_migrations.py` — updated expected migration head to `76b2c90c90b0`
- `backend/alembic/versions/76b2c90c90b0_add_organisation_id_to_material_concepts.py` — FIXED: added `CREATE TYPE quality_finding_severity` before alter_column + `DROP TYPE IF EXISTS` in downgrade; added `organisation_id` to `material_property_definitions`

**Untracked (new):**
- `backend/app/modules/ingestion/storage/` — LocalDocumentStorage implementation
- `backend/app/tests/test_auth_hardening.py` — 35 auth hardening tests
- `backend/app/tests/test_extraction_quality_complete.py` — 12 extraction quality tests
- `backend/app/tests/test_material_ontology_complete.py` — 12 ontology tests (role + cross-tenant)
- `backend/app/tests/test_orchestration_recovery_complete.py` — 7 orchestration recovery tests
- `backend/app/tests/test_rbac_complete.py` — RBAC tests
- `backend/app/tests/test_tenant_isolation_complete.py` — tenant isolation tests
- `docs/engineering/` (5 files)
- `docs/security/` (1 file)

## 3. Database State

| Database | Alembic version | Notes |
|----------|-----------------|-------|
| `circuit` (main) | `0008_batch04_knowledge_graph` | Migration `76b2c90c90b0` not yet applied to main |
| `circuit_test` (test) | `76b2c90c90b0` (head) | Cleanly migrated; PostGIS 3.7.1 installed |

## 4. Migration Repair — Root Cause & Fix

**Root cause:** Migration `0004_orchestration.py` created `quality_findings.severity` as `VARCHAR(32)`, but the SQLAlchemy model `QualityFinding.severity` declares it as a native PostgreSQL enum named `quality_finding_severity`. The auto-generated migration `76b2c90c90b0` tried `ALTER COLUMN severity TYPE quality_finding_severity` without first `CREATE TYPE`.

**Fix:** Added idempotent `CREATE TYPE quality_finding_severity AS ENUM (...)` before the alter_column in upgrade, and `DROP TYPE IF EXISTS quality_finding_severity` after reverting in downgrade. Also added `postgresql_using="severity::quality_finding_severity"` for the VARCHAR→Enum cast.

**Migration test matrix (all passed):**
1. Empty DB → latest migration ✅
2. Downgrade one revision → enum dropped ✅
3. Re-upgrade → enum recreated ✅
4. Downgrade to base → upgrade to head ✅
5. Repeated test DB creation (idempotent CREATE TYPE) ✅

## 5. Backend Test Collection & Execution

| Check | Result |
|-------|--------|
| `pytest --collect-only` | **348 tests collected** |
| `pytest -q` (full suite) | **346 passed, 2 skipped, 0 failed, 0 errors** |
| `compileall app` | Passes |
| `ruff check .` | **74 pre-existing errors** (own files: 0 errors) |
| `ruff format --check .` | **35 pre-existing files** would be reformatted |

## 6. Frontend Test State

| Check | Result |
|-------|--------|
| `npm run test -- --run` | **31 passed (6 files)** |
| `npm run typecheck` | Passes |
| `npm run lint` | Passes |
| `npm run build` | (not yet run) |
| Playwright | **NOT installed** |
| Browser E2E | **NOT configured** |
| Vitest environment | jsdom |

## 7. Issue Register Status

`docs/engineering/PLATFORM_ISSUE_REGISTER.md` exists with 150+ entries. Needs reconciliation against actual current state.

## 8. Blocker Classification

| Previously reported blocker | Status |
|----------------------------|--------|
| Migration enum `quality_finding_severity` missing | **FIXED** — corrective migration applied, all tests pass |
| Knowledge graph tenant isolation | NOT yet tested (Workstream B) |
| Playwright E2E | **STILL PRESENT** — not installed |
| Property intelligence tests | PARTIAL — test files exist, ontology tests pass |
| Knowledge graph tests | NOT yet created |
| Database integrity tests | NOT yet created |
| Performance benchmarking | NOT yet done |
| Observability setup | NOT yet done |
| Full acceptance scenario | NOT yet done |
| Final report reconciliation | NOT yet done |

---

*Baseline updated: Sat Dec 26 2026. Migration enum blocker FIXED. All 346 backend tests pass. Frontend unit tests pass (31/31).*
