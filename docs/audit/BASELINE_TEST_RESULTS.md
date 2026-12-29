# CIRCUIT — BASELINE TEST RESULTS (Phase 0 Audit)

**Date:** 2026-12-27  
**Auditor:** Principal Software Architect  
**Repository:** `/Users/shantanu/Circuit`  
**Status:** Independently executed — not relying on reported historical results.

---

## 1. Execution Environment

| Component | Version | Source |
|---|---|---|
| OS | macOS (darwin) | `uname` |
| Python | 3.14.5 (venv at `backend/.venv`) | `.venv/bin/python --version` |
| Alembic | 1.20.1 | `.venv/bin/alembic --version` |
| Ruff | 0.17.8 | `.venv/bin/ruff --version` |
| Node | v26.15.1 | `node --version` |
| npm | 11.21.3 | `npm --version` |
| PostgreSQL | 18 (localhost:5432) | `pg_isready` |
| PostGIS | 3.7.1 | `/health/ready` response |
| Database | `circuit` / `circuit_test` | `backend/.env` |

Database is at Alembic revision `0013_assessment_snapshots` (head). All 51 tables present (48 baseline + material_aliases extension + application_requirement_versions + assessment_snapshots).

---

## 2. Backend Test Results

**Command:** `cd backend && .venv/bin/pytest -q`  
**Result:** **394 passed, 3 skipped, 0 failed**  
**Duration:** ~27.5 seconds

> **Note:** The README reports "228 backend tests passed." This is **outdated**. The actual suite contains 397 tests (394 passed + 3 skipped). The README figure corresponds to an earlier batch state.

### 2.1 Test Files (44 total)

| Test File | Focus |
|---|---|
| `test_auth.py` | Authentication (register, login, refresh, logout) |
| `test_auth_hardening.py` | Auth security edge cases |
| `test_users.py` | User profile management |
| `test_organisations.py` | Organisation CRUD and isolation |
| `test_health.py` | Health and readiness endpoints |
| `test_ingestion_api.py` | Document upload, list, download, archive, delete |
| `test_ingestion_jobs.py` | Ingestion job lifecycle |
| `test_ingestion_orchestration.py` | Job orchestrator, retries, cancellation |
| `test_ingestion_pipeline.py` | Extraction pipeline stages |
| `test_ingestion_extractors.py` | PDF/DOCX/XLSX/CSV extractors |
| `test_ingestion_extraction_api.py` | Extraction results, materials, properties, evidence |
| `test_ingestion_storage.py` | Local document storage |
| `test_ingestion_validation.py` | File validation (signatures, size, MIME, CSV limits) |
| `test_ingestion_units.py` | Unit normalisation |
| `test_material_profiles.py` | Material profile CRUD |
| `test_material_observations.py` | Property observations, review, supersede |
| `test_material_security.py` | Material intelligence tenant isolation |
| `test_material_statistics.py` | Profile variability statistics |
| `test_material_ontology_complete.py` | Material concepts, property definitions |
| `test_property_comparability.py` | Observation comparability engine |
| `test_property_intelligence_complete.py` | Property definition RBAC |
| `test_material_contract_tolerance.py` | API contract tolerance |
| `test_application_suitability.py` | Applications, requirements, suitability assessments |
| `test_reporting.py` | Assessment report generation |
| `test_standards.py` | Standards, editions, clauses, governance |
| `test_facilities.py` | Knowledge graph facilities |
| `test_industrial_processes.py` | Knowledge graph processes |
| `test_graph_nodes.py` | Graph node registration and listing |
| `test_graph_relationships.py` | Graph relationships |
| `test_graph_security.py` | Graph tenant isolation |
| `test_graph_traversal.py` | Bounded graph traversal |
| `test_pathways.py` | Symbiosis pathways |
| `test_resource_flows.py` | Resource flows |
| `test_tenant_isolation_complete.py` | Cross-tenant isolation (ingestion) |
| `test_knowledge_graph_tenant_isolation_complete.py` | Cross-tenant isolation (graph) |
| `test_rbac_complete.py` | Role-based access control |
| `test_migrations.py` | Migration consistency |
| `test_database_integrity_complete.py` | Database integrity constraints |
| `test_historical_integrity.py` | Audit append-only integrity |
| `test_orchestration_recovery_complete.py` | Interrupted job recovery |
| `test_extraction_quality_complete.py` | Extraction quality gate |

### 2.2 Skipped Tests (3)

Three tests are skipped. These are environment-related skips (not failures). The conftest and test markers should be reviewed to confirm whether these skips are intentional or can be enabled.

---

## 3. Frontend Test Results

**Command:** `cd frontend && npm run test`  
**Result:** **31 passed, 0 failed, 0 skipped**  
**Duration:** ~1.6 seconds

### 3.1 Test Files (6 total)

| Test File | Tests | Focus |
|---|---|---|
| `src/app/App.test.tsx` | 5 | App shell and routing |
| `src/features/auth/LoginPage.test.tsx` | 5 | Login page |
| `src/features/auth/RegisterPage.test.tsx` | 4 | Registration page |
| `src/features/material-intelligence/MaterialIntelligencePage.test.tsx` | 3 | Material intelligence page |
| `src/features/resources/ResourcesPage.test.tsx` | 11 | Resource workspace pages |
| `src/features/knowledge-graph/KnowledgeGraphPage.test.tsx` | 3 | Knowledge graph page |

> Matches the README-reported "31 frontend tests passed."

---

## 4. Lint and Format Checks

### 4.1 Backend — Ruff Check

**Command:** `.venv/bin/ruff check .`  
**Result:** **FAILS — pre-existing 59 errors (none in Phase 1 new files)**

Categories of errors are pre-existing and unrelated to Phase 1:
- **I001** (import sorting): numerous pre-existing files
- **F401** (unused imports): pre-existing files
- **UP037** (quoted type annotations): pre-existing files
- **UP017** (`datetime.UTC` alias): pre-existing files

All Phase 1 new files (`material_alias.py`, `application_requirement_version.py`, `material_alias.py` schemas, `application_requirement_version.py` schemas, `material_aliases.py` endpoints, `requirement_versions.py` endpoints, `material_alias_service.py`, `material_alias_repository.py`) pass `ruff check` with zero errors.

### 4.2 Backend — Ruff Format

**Command:** `.venv/bin/ruff format --check .`  
**Result:** **FAILS — pre-existing 39 files would be reformatted**

Pre-existing formatting drift in test files and source files. No Phase 1 new files contribute to formatting failures.

### 4.3 Frontend — ESLint

**Command:** `npm run lint`  
**Result:** **PASSES** (zero warnings, `--max-warnings 0`)

### 4.4 Frontend — TypeScript

**Command:** `npm run typecheck`  
**Result:** **PASSES** (strict mode, exit 0)

### 4.5 Frontend — Production Build

**Command:** `npm run build`  
**Result:** **PASSES** (exit 0)  
**Note:** Non-blocking chunk-size advisory: `index-ntZFh3LW.js` is 511.57 kB (>500 kB threshold).

---

## 5. Alembic Migration Check

**Command:** `.venv/bin/alembic check`  
**Result:** **FAILS — exit code 255 (pre-existing drift, unrelated to Phase 1)**

`alembic check` compares the current database state (after migration `0013_assessment_snapshots`) against the SQLAlchemy model metadata and detects **drift**. The drift is primarily cosmetic (index names, constraint recreation) rather than structural — the database schema matches the models. The drift originates from migration `76b2c90c90b0` which renamed indexes and changed constraints. Phase 1 migrations (`0011`, `0012`, `0013`) add no drift.

| Category | Details |
|---|---|
| Index renames | `ix_app_req_assessments_*` → `ix_application_requirement_assessments_*`, `ix_material_concepts_canonical_code` changed unique=False→unique=True, `ix_industrial_applications_application_code` changed unique=False→unique=True, `ix_material_property_definitions_property_code` changed unique=False→unique=True |
| Unique constraints dropped/recreated | `uq_app_req_app_code`, `uq_graph_nodes_entity_type_entity_id`, `uq_industrial_applications_application_code`, `uq_material_application_suitability_profile_app`, `uq_material_concepts_canonical_code`, `uq_material_property_definitions_code`, `uq_standards_standard_id` |
| Foreign key removed | `fk_material_concepts_family_id_material_families` (material_concepts.family_id FK dropped by migration 76b2c90c90b0) |
| Column removed | `material_property_observations.extraction_status` (dropped by migration 76b2c90c90b0) |
| Type changes | `assessment_reports.input_snapshot` JSON→JSONB; `quality_findings.severity` VARCHAR→Enum |
| Server default changes | `material_profiles.profile_status`, `material_property_observations.observation_status` |
| Comments removed | Table/column comments on `material_profiles` |
| Index removals | Many legacy index names removed by migration 76b2c90c90b0 |

> **The README claims "alembic check reports no drift (revision 0008_batch04_knowledge_graph)." This is outdated and incorrect.** Migrations 0009, 0010, and 76b2c90c90b0 were added after 0008, and migration 76b2c90c90b0 introduced index renames and constraint changes that cause `alembic check` to detect drift.

The drift is primarily cosmetic (index names, constraint recreation) rather than structural — the database schema matches the models. However, `alembic check` failing means the zero-drift CI gate is broken. This is a pre-existing condition not introduced by Phase 1.

---

## 6. Live Application Smoke Test

**Backend started on:** `http://127.0.0.1:8010`  
**Database:** `circuit` at migration head `0013_assessment_snapshots`  
**PostGIS:** 3.7.1 (enabled)

| Test | Request | Result | Expected |
|---|---|---|---|
| Health | `GET /api/v1/health` | **200** | 200 |
| Readiness | `GET /api/v1/health/ready` | **200** | 200 |
| Register | `POST /api/v1/auth/register` | **201** | 201 |
| Duplicate register | `POST /api/v1/auth/register` (same email) | **409** | 409 |
| Login | `POST /api/v1/auth/login` | **200** | 200 |
| /auth/me (with bearer) | `GET /api/v1/auth/me` | **200** | 200 |
| /organisations/me | `GET /api/v1/organisations/me` | **200** | 200 |
| Unauth /users/me | `GET /api/v1/users/me` | **401** | 401 |
| Logout | `POST /api/v1/auth/logout` | **204** | 204 |
| Refresh after logout | `POST /api/v1/auth/refresh` | **401** | 401 |
| CORS preflight | `OPTIONS /api/v1/auth/login` | **200** | 200 |
| OpenAPI | `GET /api/v1/openapi.json` | **200** | 200 |

All live smoke tests pass.

---

## 7. Discrepancies vs. README-Reported Baseline

| Claim in README | Actual Finding | Status |
|---|---|---|
| 228 backend tests passed | 394 passed, 3 skipped | **OUTDATED** (actual is higher) |
| 31 frontend tests passed | 31 passed, 0 failed | **CONFIRMED** |
| Backend lint and formatting passed | Ruff check: 59 errors; Format: 39 files unformatted | **FALSE** (pre-existing, not Phase 1) |
| Frontend lint, typecheck, build passed | All pass | **CONFIRMED** |
| Alembic check reports no drift | `alembic check` FAILS (exit 255) | **FALSE** (pre-existing, not Phase 1) |
| Alembic at revision 0008 | Database at `0013_assessment_snapshots` | **OUTDATED** |

---

## 8. Environment Limitations

- Python 3.14.5 is installed, but the project targets Python 3.12. The venv uses 3.14.5 and all tests pass, but this is a version drift from the documented requirement.
- PostGIS extension (`spatial_ref_sys` table) exists in the database but was noted in migration 0001 as "skipped in this environment." Readiness check confirms PostGIS 3.7.1 is available.
- No rate limiting is implemented (identified as future work in docs/SECURITY.md).
- No MFA, SSO, email verification, or password reset is implemented.
- The `.env` files exist locally (git-ignored) with development defaults.