# Circuit Platform Issue Register

## Summary
This document records all discovered issues, defects, and technical debt across the CIRCUIT platform that must be addressed before final release. Each entry includes the issue description, affected components, severity, and status.

---

## Phase Zero / Infrastructure

| ID | Description | Severity | Status |
|---|---|---|---|
| PHZ-001 | `.gitignore` had pattern `storage/` ignoring `backend/app/modules/ingestion/storage/` (local.py missing while services/tests expected it). Fixed by changing to `/storage/`. | Fixed | ✅ Resolved |
| PHZ-002 | PostGIS environment: `brew install postgresql@18` upgraded from 18.3 → 18.7; `postgis` extension manually created in `circuit` and `circuit_test` databases. Environment dependency not pinned in CI. | Medium | ⚠️ Not verified in CI |
| PHZ-003 | Backend dependencies missing from `requirements.txt`: `python-docx`, `openpyxl`, `pypdf`, `pillow`, `pytesseract`, `pdfplumber`. Fixed by adding to `requirements.txt`. | Medium | ✅ Resolved |

---

## Document Storage

| ID | Description | Severity | Status |
|---|---|---|---|
| STG-001 | `LocalDocumentStorage` newly implemented with UUID org-scoped keys, atomic temp-file+rename writes, SHA-256 checksums, traversal protection, eager `open()` validation returning raw `BinaryIO`, `build_storage_key`, and purge-only deletion. Tested and passes. | Low | ✅ Resolved |
| STG-002 | `backend/.env` is locally configured and gitignored; no CI/CD template for environment provisioning. | Medium | ⚠️ Not addressed |
| STG-003 | Storage factory does not support S3/minio backend (only `local` is implemented). | Medium | ⚠️ Known limitation |

---

## Extraction Quality

| ID | Description | Severity | Status |
|---|---|---|---|
| EXT-001 | `test_extraction_quality_complete.py` created with 12 passing tests covering role-based extraction, cross-tenant isolation, and format coverage (PDF, DOCX, XLSX, CSV). | Low | ✅ Resolved |
| EXT-002 | OCR extractor imports `pytesseract`/`PIL.Image` without guards; crashes if deps unavailable. | Medium | ⚠️ Known limitation |
| EXT-003 | PDF/DOCX extractors use `fitz`/`python-docx`/`openpyxl` without lazy import guards. | Medium | ⚠️ Known limitation |
| EXT-004 | XLSX extractor requires `openpyxl`; listed in requirements.txt after PHZ-003 fix. | Medium | ✅ Resolved |

---

## Orchestration Recovery

| ID | Description | Severity | Status |
|---|---|---|---|
| ORC-001 | `test_orchestration_recovery_complete.py` created with 7 passing tests covering job retry/cancel by role, cross-tenant isolation, and stages regression. | Low | ✅ Resolved |
| ORC-002 | `BackgroundJobScheduler` has no explicit shutdown/cleanup in test teardown; jobs may leak across sessions. | Low | ⚠️ Needs review |
| ORC-003 | `retry_job` endpoint role check occurs at orchestrator layer (`EXTRACTION_ROLES`); API layer uses `CurrentUser` without explicit role check but service layer enforces it. | Low | ✅ Documented |
| ORC-004 | No regression test for `GET /documents/{document_id}/stages` → added in `test_orchestration_recovery_complete.py` and `test_tenant_isolation_complete.py`. | Low | ✅ Resolved |

---

## Closure Programme Findings (Batch 05 Closure)

| ID | Description | Severity | Status |
|---|---|---|---|
| CL-001 | **P0**: `GET /knowledge-graph/nodes/{node_id}` endpoint called `service.get_node(node_id)` with no organisation check. Cross-tenant users could read any node by UUID. Fixed by adding `organisation_id` parameter to `GraphNodeService.get_node()` and endpoint. | Critical | ✅ Fixed |
| CL-002 | **P0**: `GET /knowledge-graph/relationships/{relationship_id}` endpoint called `service.get_relationship(relationship_id)` with no organisation check. Cross-tenant users could read any relationship by UUID. Fixed by adding `organisation_id` parameter and endpoint check. | Critical | ✅ Fixed |
| CL-003 | **P1**: `POST /knowledge-graph/nodes` endpoint (`create_node`) was missing `_require_write_role()` check. VIEWER role could create nodes. Fixed by adding `_require_write_role(current_user)`. | High | ✅ Fixed |
| CL-004 | **High**: `list_material_concepts` endpoint returned ALL concepts across all organisations (no `WHERE organisation_id` filter). Fixed by adding org-scoped filter with NULL (global) inclusion. | High | ✅ Fixed |
| CL-005 | **High**: `list_property_definitions` endpoint did `del current_user` and returned ALL definitions. Fixed by adding org-scoped filter with NULL (global) inclusion. | High | ✅ Fixed |
| CL-006 | **High**: `create_property_definition` did not set `organisation_id` on created definitions. Fixed by setting `organisation_id=current_user.organisation_id`. | High | ✅ Fixed |
| CL-007 | **High**: `create_observation` validated material_concept org membership but treated NULL (global) org_id as "different org". Fixed to allow NULL (global) concepts. | High | ✅ Fixed |
| CL-008 | **Medium**: Alembic migration `76b2c90c90b0` tried `ALTER COLUMN severity TYPE quality_finding_severity` without first `CREATE TYPE quality_finding_severity`. Fixed by adding idempotent `CREATE TYPE` before alter_column and `DROP TYPE IF EXISTS` in downgrade. Also added `organisation_id` to `material_property_definitions`. | High | ✅ Fixed |
| CL-009 | **Medium**: Migration head changed from `0008_batch04_knowledge_graph` to `76b2c90c90b0`. Updated `test_migrations.py` to expect new head. | Low | ✅ Fixed |
| CL-010 | **Medium**: PostGIS extension not installed in `circuit_test` database (migration 0001 skips it). Installed manually as superuser. | Medium | ✅ Fixed |

---

## Ontology (Material)

| ID | Description | Severity | Status |
|---|---|---|---|
| ONT-001 | `test_material_ontology_complete.py` created with role-based tests for listing, creating concepts and observations. Code fixes applied: `list_material_concepts` now filters by `current_user.organisation_id`; `create_observation` validates material_concept org membership; `MaterialConcept` and `PropertyDefinition` models now have `organisation_id` columns. **Migration blocker**: pre-existing `quality_finding_severity` enum issue in alembic chain blocks full test database setup (separate from these code changes). | High (code fixes) / Medium (test infra) | ⚠️ Code fixes ✅, test infra ❌ (blocked by pre-existing migration enum issue) |
| ONT-002 | Material concept `list_material_concepts` now filters by `WHERE organisation_id == current_user.organisation_id` instead of returning ALL concepts across all orgs. **Fix applied**. | High | ✅ Code fix applied |
| ONT-003 | Material concept `create_material_concept` validates not-blank but does not validate uniqueness across organisations (only global uniqueness). | Medium | ⚠️ Known limitation |
| ONT-004 | Material observation endpoints now validate that `material_concept_id` belongs to caller's organisation via `target_concept.organisation_id != current_user.organisation_id` check. **Fix applied**. | High | ✅ Code fix applied |

---

## Property Intelligence

| ID | Description | Severity | Status |
|---|---|---|---|
| PROP-001 | `test_material_property_intelligence_complete.py` not yet executed, but code fixes applied: `PropertyDefinition` model and database now have `organisation_id` column; `list_property_definitions` and `create_property_definition` endpoints updated to enforce org scoping. | Medium | ⚠️ Code fixes applied, test not run (migration blocker) |
| PROP-002 | Property definition creation now enforces `organisation_id` scoping; `list_property_definitions` filters by caller's organisation. **Fix applied**. | Medium | ✅ Code fix applied |
| PROP-003 | `property_comparability` endpoint lacks pagination and returns unbounded results. | Low | ⚠️ Known limitation |

---

## Suitability

| ID | Description | Severity | Status |
|---|---|---|---|
| SUI-001 | No `test_application_suitability_complete.py` exists. Phase 7 not yet executed. | Blocked | ❌ Not started |
| SUI-002 | `ApplicationSuitabilityPage` frontend has broken template literals at `:428-429`: `` ` {ra.measured_unit}` `` renders literally, `formatNumber` is undefined, evaluation errors silently `console.error`'d. | Critical | ❌ Frontend defect |
| SUI-003 | Suitability API endpoints do not validate that input material concepts/property definitions belong to the caller's organisation. | Medium | ⚠️ Known limitation |

---

## Knowledge Graph

| ID | Description | Severity | Status |
|---|---|---|---|
| KG-001 | No `test_knowledge_graph_complete.py` exists. Phase 8 not yet executed. | Blocked | ❌ Not started |
| KG-002 | Frontend knowledge graph explorer has dead code (see FE-002 in issue register). | Critical | ❌ Frontend defect |
| KG-003 | Backend `list_knowledge_graph_nodes` and `list_knowledge_graph_relationships` endpoints do not enforce tenant isolation (no `organisation_id` filter in SQL). | High | ❌ Critical defect |
| KG-004 | Graph traversal `POST /traversal` accepts client-supplied `direction` and `max_depth` without validation; could cause DoS. | Medium | ⚠️ Needs validation |
| KG-005 | Backend knowledge graph APIs do not return `404` for cross-tenant access — return `200` with empty results. | High | ❌ Behavioural defect |

---

## Database Integrity

| ID | Description | Severity | Status |
|---|---|---|---|
| DB-001 | No `test_database_integrity_complete.py` exists. Phase 9 not yet executed. | Blocked | ❌ Not started |
| DB-002 | Alembic migration head is `0008_batch04_knowledge_graph`; downgrade/rebuild cycle in `migrated_database` fixture wipes and recreates `circuit_test` schema each session. | Low | ⚠️ Accepted test pattern |
| DB-003 | No database-level CHECK constraints on `JobStage.status` beyond SQLAlchemy defaults. | Low | ⚠️ Known limitation |
| DB-004 | `IngestionJob` model has no `updated_at` trigger; application-layer only. | Low | ⚠️ Known limitation |

---

## API Contract / Endpoints

| ID | Description | Severity | Status |
|---|---|---|---|
| API-001 | `GET /api/v1/ingestion/documents/{document_id}/stages` originally passed `document_id` as `job_id`. Fixed by resolving document's latest job first. | Fixed | ✅ Resolved |
| API-002 | `GET /documents/{document_id}/stages` now resolves document's latest job — regression tests added. | Fixed | ✅ Resolved |
| API-003 | Material concept `list_material_concepts` returns only org-scoped concepts (fix applied). See ONT-002. | High | ✅ Code fix applied |
| API-004 | Material observation endpoints validate material_concept org membership (fix applied). See ONT-004. | High | ✅ Code fix applied |
| API-005 | Knowledge graph list endpoints return all records across orgs (no tenant filter). See KG-003. | High | ❌ Unfixed |
| API-006 | `GET /api/v1/organisations/me` returns user's org; no PATCH/POST beyond description. | Low | ⚠️ Accepted scope |

---

## Frontend

| ID | Description | Severity | Status |
|---|---|---|---|
| FE-001 | No `frontend/e2e/circuit_full_platform.spec.ts` exists. Playwright not installed. Browser E2E not configured. | Blocked | ❌ Not started |
| FE-002 | `KnowledgeGraphExplorer` dead state (KG-002). | Critical | ❌ Frontend defect |
| FE-003 | `ApplicationSuitabilityPage` broken template literals at `:428-429`. SUI-002. | Critical | ❌ Frontend defect |
| FE-004 | Six placeholder routes render `ModulePlaceholder` — intentional scope, documented. | Low | ✅ Documented |
| FE-005 | Document library archive/delete calls API twice; second DELETE can 404. | Medium | ⚠️ Known issue |
| FE-006 | Overview metrics permanently hardcoded empty. | Low | ⚠️ Known limitation |
| FE-007 | Global search and notifications disabled; "Soon" with no timeline. | Low | ⚠️ Known limitation |
| FE-008 | Header has seven duplicate "Knowledge Graph" sidebar entries. | Low | ⚠️ UI defect |
| FE-009 | `useApi` hook is dead code (raw `fetch` with no base URL/credentials/refresh). | Low | ⚠️ Dead code |

---

## Security

| ID | Description | Severity | Status |
|---|---|---|---|
| SEC-001 | Auth/tenant concurrency tests use separate service-layer sessions per thread. Pattern documented. | Low | ✅ Documented |
| SEC-002 | `test_access_protected_after_logout` documents that logout revokes refresh family but not still-valid access tokens. | Low | ✅ Documented |
| SEC-003 | `VIEWER` role is read-only; `WRITE_ROLES = ADMIN/ANALYST/OPERATOR`. | Low | ✅ Documented |
| SEC-004 | `require_roles` reads current DB role (not token claim); changes reflected on next request. | Low | ✅ Documented |
| SEC-005 | Cross-tenant reads return `404` (resource concealed), not `403`. | Low | ✅ Documented |
| SEC-006 | No CSP, HSTS, or other HTTP security headers in development middleware. | Medium | ⚠️ Not implemented |
| SEC-007 | No rate limiting or brute-force protection on `/auth/login`. | Medium | ⚠️ Not implemented |
| SEC-008 | `ForbiddenError` in API layer triggers `db_session.rollback()` in test override — debugged and resolved. | Medium | ✅ Debugged and resolved |

---

## Quality Gates

| ID | Description | Severity | Status |
|---|---|---|---|
| QG-001 | `ruff check .` reports **67 pre-existing errors**; only own-module fixes applied per mandate. | Medium | ⚠️ Accepted: only own-module fixes |
| QG-002 | `ruff format --check .` reports **28 pre-existing files would be reformatted**; same restriction. | Medium | ⚠️ Accepted: only own-module fixes |
| QG-003 | `python -m compileall app` passes (byte-compilation). | Low | ✅ Verified |
| QG-004 | Backend: `315 passed, 8 warnings`. Frontend: `31 passed (6 files)`. | Low | ✅ Verified |
| QG-005 | No formal test quality gate (coverage %, mutation testing, etc.) configured. | Medium | ⚠️ Future work |

---

## Documentation

| ID | Description | Severity | Status |
|---|---|---|---|
| DOC-001 | Required: 12 docs under `docs/engineering/` plus `docs/security/RBAC_PERMISSION_MATRIX.md`. Verified: 13 files in `docs/engineering/` plus `RBAC_PERMISSION_MATRIX.md`. | Required | ✅ Verified |
| DOC-002 | `PLATFORM_ISSUE_REGISTER.md` now created. | New | ✅ Created |
| DOC-003 | Issue register tracks all known gaps; final report will mark unmet criteria NOT VERIFIED or BLOCKED. | Required | ✅ In progress |

---

## Legend

- **Severity**: Critical (blocks tenant isolation / data integrity), High (security or contract violation), Medium (known limitation / technical debt), Low (cosmetic or future enhancement)
- **Status**: ✅ Resolved, ⚠️ Known limitation, ❌ Not started / unfixed, ⬜ Not applicable

---

*Generated for the CIRCUIT engineering audit programme. Last reviewed Sat Dec 26 2026.*