# CIRCUIT — REPOSITORY AUDIT (Phase 0)

**Date:** 2026-12-27  
**Auditor:** Principal Software Architect, Senior Full-Stack Engineer, Database Architect, Application Security Engineer  
**Repository:** `/Users/shantanu/Circuit`  
**Scope:** Complete technical audit of backend, frontend, database, migrations, security, and test baseline.

---

## 1. Executive Summary

CIRCUIT is a modular monolith with a cleanly layered architecture (React feature → Axios service → FastAPI endpoint → service → repository → SQLAlchemy → PostgreSQL/PostGIS). The codebase is well-organised, consistently uses Pydantic v2 schemas, SQLAlchemy 2.0 ORM, Alembic migrations, and enforce organisation-scoped tenancy at every layer.

**Overall condition:** Strong foundation with fully implemented authentication, organisation management, audit events, document ingestion/extraction, material intelligence, application suitability, standards intelligence, reports, and the industrial knowledge graph. The backend test suite (394 passed) and frontend test suite (31 passed) are comprehensive.

**Critical issues requiring attention before Phase 1:**
1. `alembic check` FAILS — drift between model metadata and migration state (exit 255).
2. Backend `ruff check` FAILS — 59 lint errors across 40+ files.
3. Backend `ruff format --check` FAILS — 39 files unformatted.
4. README-reported test counts and quality-gate results are outdated.
5. No application-level rate limiting (defence-in-depth gap).
6. No PostgreSQL Row Level Security (RLS) — tenant isolation is application-layer only.

No existing migrations were modified. No working modules were rewritten. No destructive database changes were made.

---

## 2. Backend Directory Inventory

### 2.1 Core Layer

| File | Module | Status | Notes |
|---|---|---|---|
| `backend/app/main.py` | App factory | COMPLETE | FastAPI app, CORS, middleware, exception handlers, router wiring, lifespan with job recovery |
| `backend/app/core/config.py` | Configuration | COMPLETE | Pydantic Settings, env file loading, validation (JWT secret ≥32 chars, DB URL scheme, production requirements) |
| `backend/app/core/security.py` | Security | COMPLETE | Argon2id hashing, PyJWT access tokens, SHA-256 hashed refresh tokens, token family rotation, slugify |
| `backend/app/core/exceptions.py` | Exception handling | COMPLETE | AppError hierarchy, consistent JSON error envelope, validation error sanitisation (no password reflection) |
| `backend/app/core/middleware.py` | Middleware | COMPLETE | Request ID correlation, structured access logging, security headers (X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy, HSTS in production) |
| `backend/app/core/logging.py` | Logging | COMPLETE | JSON structured logging, request ID context var, Uvicorn integration |
| `backend/app/db/base.py` | ORM base | COMPLETE | Declarative base, naming convention, UUIDPrimaryKeyMixin, TimestampMixin, utc_now() |
| `backend/app/db/session.py` | Database session | COMPLETE | Engine with pool settings, SessionLocal, get_db dependency with rollback on exception |

### 2.2 API Layer

| File | Module | Routes | Status |
|---|---|---|---|
| `backend/app/api/v1/router.py` | Router | Mounts all v1 routers under `/api/v1` | COMPLETE |
| `backend/app/api/dependencies.py` | Dependencies | `get_current_user`, `require_roles`, `CurrentUser`, `AdminUser`, service deps | COMPLETE |
| `backend/app/api/v1/endpoints/auth.py` | Auth | POST /register, /login, /refresh, /logout; GET /me | COMPLETE |
| `backend/app/api/v1/endpoints/users.py` | Users | GET /me, PATCH /me | COMPLETE |
| `backend/app/api/v1/endpoints/organisations.py` | Organisations | POST; GET /me, PATCH /me, GET /{id} | COMPLETE (org isolation via 404 for cross-org) |
| `backend/app/api/v1/endpoints/audit_events.py` | Audit | GET /audit-events (org-scoped, paginated) | COMPLETE |
| `backend/app/api/v1/endpoints/health.py` | Health | GET /health, /health/ready | COMPLETE (PostGIS check included) |
| `backend/app/api/v1/endpoints/ingestion.py` | Ingestion | 24 endpoints: upload, list, get, download, archive, delete, update metadata, jobs, events, extract, materials, properties, evidence, stages, retry, cancel, reprocess, compare, quality findings | COMPLETE |
| `backend/app/api/v1/endpoints/application_suitability.py` | Application suitability | Applications CRUD, requirements CRUD, suitability evaluate/list/get/update-status/requirements | COMPLETE |
| `backend/app/api/v1/endpoints/knowledge_graph.py` | Knowledge graph | Nodes, relationships, facilities, processes, resource flows, traversal, pathways, reference metadata | COMPLETE |
| `backend/app/api/v1/endpoints/material_intelligence.py` | Material intelligence | Concepts, property definitions, profiles CRUD, observations CRUD/compare/validate/review/supersede/versions/conditions/statistics/completeness, aliases CRUD, pending review count | COMPLETE |
| `backend/app/api/v1/endpoints/material_aliases.py` | Material aliases | Alias CRUD, aliases for concept | COMPLETE |
| `backend/app/api/v1/endpoints/requirement_versions.py` | Requirement versions | Version list, version create | COMPLETE |
| `backend/app/api/v1/endpoints/reports.py` | Reports | Generate, list, get, update, download, snapshots (create/list/get) | COMPLETE |
| `backend/app/api/v1/endpoints/standards.py` | Standards | Standards CRUD/review, editions CRUD/review, clauses CRUD, reference metadata | COMPLETE |

### 2.3 Model Layer (`backend/app/models/`)

| File | Model(s) | Table | Status |
|---|---|---|---|
| `organisation.py` | `Organisation` | `organisations` | COMPLETE |
| `user.py` | `User`, `UserRole` | `users` | COMPLETE (enum: ADMIN, ANALYST, OPERATOR, VIEWER) |
| `audit_event.py` | `AuditEvent` | `audit_events` | COMPLETE (append-only DB trigger) |
| `refresh_token.py` | `RefreshToken` | `refresh_tokens` | COMPLETE (hashed, rotating, family revocation) |
| `material_concept.py` | `MaterialConcept` | `material_concepts` | COMPLETE |
| `material_alias.py` | `MaterialAlias` | `material_aliases` | COMPLETE (organisation-scoped, verification) |
| `application_requirement_version.py` | `ApplicationRequirementVersion` | `application_requirement_versions` | COMPLETE (immutable snapshots) |
| `material_profile.py` | `MaterialProfile` | `material_profiles` | COMPLETE (5 profile types) |
| `material_property_observation.py` | `MaterialPropertyObservation` | `material_property_observations` | COMPLETE (supersession, soft-delete) |
| `measurement_condition.py` | `MeasurementCondition` | `measurement_conditions` | COMPLETE |
| `observation_version.py` | `ObservationVersion` | `observation_versions` | COMPLETE |
| `property_definition.py` | `PropertyDefinition` | `material_property_definitions` | COMPLETE |
| `industrial_application.py` | `IndustrialApplication`, `ApplicationRequirement`, `MaterialApplicationSuitability`, `ApplicationRequirementAssessment` | 4 tables | COMPLETE |
| `standard.py` | `Standard`, `StandardEdition`, `StandardClause` | 3 tables | COMPLETE |
| `report.py` | `AssessmentReport` | `assessment_reports` | COMPLETE |

### 2.4 Module Layer (`backend/app/modules/`)

| Module | Subdirectories | Status |
|---|---|---|
| `ingestion/` | models, repositories, schemas, services, storage, validators, extractors, processors, workers, extraction | COMPLETE (full ingestion/extraction pipeline) |
| `knowledge_graph/` | models, repositories, schemas, services | COMPLETE (graph nodes, relationships, facilities, processes, resource flows, pathways, traversal) |
| `material_intelligence/` | repositories, services | COMPLETE (profiles, observations, comparability, validation, suitability, aliases, requirement versions) |
| `reporting/` | repositories, services | COMPLETE (PDF report generation via reportlab) |
| `standards/` | repositories, services | COMPLETE (standards, editions, clauses, governance) |

### 2.5 Repository Layer (`backend/app/repositories/`)

| File | Status |
|---|---|
| `organisation_repository.py` | COMPLETE (get_by_id, get_by_slug, slug_exists, generate_unique_slug, add) |
| `user_repository.py` | COMPLETE (get_by_id, get_by_email, email_exists, add) |
| `refresh_token_repository.py` | COMPLETE (add, get_by_hash_for_update with SELECT FOR UPDATE, revoke_family) |
| `audit_event_repository.py` | COMPLETE (add only — no update/delete, append-only by design) |

### 2.6 Service Layer (`backend/app/services/`)

| File | Status |
|---|---|
| `auth_service.py` | COMPLETE (register, login, refresh with rotation, logout with family revocation) |
| `organisation_service.py` | COMPLETE (create, get_me, get_by_id with cross-org 404, update_me) |
| `user_service.py` | COMPLETE (update_me profile) |
| `audit_service.py` | COMPLETE (record_audit_event helper, AuditService.list_recent) |

### 2.7 Tests (`backend/app/tests/`)

44 test files, 397 tests (394 passed, 3 skipped). Comprehensive coverage of auth, users, organisations, ingestion, extraction, material intelligence, application suitability, standards, reports, knowledge graph, RBAC, tenant isolation, migrations, database integrity, historical integrity, orchestration recovery.

---

## 3. Frontend Directory Inventory

### 3.1 App Shell

| File | Status |
|---|---|
| `src/app/App.tsx` | COMPLETE — Providers, AuthBootstrap, AppRouter |
| `src/app/providers.tsx` | COMPLETE — TanStack Query client provider |
| `src/app/router.tsx` | COMPLETE — All routes with lazy loading, ProtectedRoute wrapper, legacy redirects |
| `src/app/NotFoundPage.tsx` | COMPLETE |
| `src/app/navigation.ts` | COMPLETE — Nav section definitions with role gating |

### 3.2 Components

| Directory | Files | Status |
|---|---|---|
| `src/components/layout/` | AppShell, Sidebar, Header, AuthLayout, PageContainer, PageHeader, Breadcrumbs, MobileNavigation | COMPLETE |
| `src/components/common/` | LoadingState, ErrorState, EmptyState, ModulePlaceholder, PermissionDeniedState, StatusBadge | COMPLETE |
| `src/components/ui/` | Button, Card, Badge, Input, Textarea, Alert | COMPLETE |
| `src/components/workflow/` | Stepper, WorkflowStepper | COMPLETE |
| `src/components/workspace/` | 16 components (DataTable, MetricCard, FilterBar, EvidenceCard, UploadZone, etc.) | COMPLETE |

### 3.3 Features (17 directories)

| Feature | Files | Status | Notes |
|---|---|---|---|
| `auth/` | LoginPage, RegisterPage, AuthBootstrap, ProtectedRoute + tests | COMPLETE | Login, register, session restore |
| `overview/` | OverviewPage, useOverviewMetrics | COMPLETE | Empty state metrics (no fabricated data) |
| `resources/` | DocumentLibrary, DocumentUploadZone, MaterialLibrary, PropertyLibrary, EvidenceLibrary, JobStatusBadge, ProcessingEventTimeline, DocumentDetailsPanel + tests | COMPLETE | Full ingestion frontend |
| `assessments/` | NewAssessmentPage, AssessmentHistoryPage, AssessmentReportsPage, ApplicationsPage, AssessmentsWorkspace | COMPLETE | Suitability workflow |
| `standards/` | StandardsLibraryPage, StandardsReviewQueuePage, StandardDetailPage, StandardsCreatePage, StandardsEditionsPage, StandardsWorkspace | COMPLETE | Standards CRUD frontend |
| `reports/` | ReportsPage | COMPLETE | Report generation and download |
| `application-suitability/` | ApplicationSuitabilityPage | COMPLETE | Suitability assessment UI |
| `material-intelligence/` | MaterialIntelligencePage + tests | COMPLETE | Profiles, observations, comparability |
| `knowledge-graph/` | KnowledgeGraphPage + tests | COMPLETE | Graph explorer placeholder page |
| `network/` | NetworkWorkspace, NetworkOverviewPage, FacilitiesPage, FacilityDetailPage, ProcessesPage, ProcessDetailPage, ResourceFlowsPage, GraphExplorerPage | COMPLETE | Knowledge graph UI (facilities, processes, flows, graph) |
| `administration/` | AdministrationWorkspace, OrganisationSettingsPage, UsersRolesPage, AuditTrailPage, SystemHealthPage | COMPLETE | Admin UI |
| `settings/` | SettingsPage | COMPLETE | User settings |
| `compatibility/` | CompatibilityPage | PLACEHOLDER | Labelled placeholder |
| `digital-twin/` | DigitalTwinPage | PLACEHOLDER | Labelled placeholder |
| `optimisation/` | OptimisationPage | PLACEHOLDER | Labelled placeholder |
| `passports/` | PassportsPage | PLACEHOLDER | Labelled placeholder |
| `transformation/` | TransformationPage | PLACEHOLDER | Labelled placeholder |

### 3.4 Services, Hooks, Stores, Types

| File | Status |
|---|---|
| `src/services/api.ts` | COMPLETE — Axios client, auth interceptor, single-flight refresh on 401, withCredentials |
| `src/services/auth.service.ts` | COMPLETE |
| `src/services/ingestion.service.ts` | COMPLETE |
| `src/services/health.service.ts` | COMPLETE |
| `src/services/audit.service.ts` | COMPLETE |
| `src/services/organisation.service.ts` | COMPLETE |
| `src/services/user.service.ts` | COMPLETE |
| `src/hooks/useAuth.ts` | COMPLETE |
| `src/hooks/useOrganisation.ts` | COMPLETE (React Query) |
| `src/hooks/use-api.ts` | COMPLETE (generic fetch hook) |
| `src/hooks/useLogout.ts` | COMPLETE |
| `src/hooks/useUpdateProfile.ts` | COMPLETE |
| `src/hooks/useAuditEvents.ts` | COMPLETE |
| `src/hooks/usePlatformHealth.ts` | COMPLETE |
| `src/stores/authStore.ts` | COMPLETE — In-memory session (no localStorage) |
| `src/stores/uiStore.ts` | COMPLETE — UI state |
| `src/types/*.ts` | COMPLETE — Full TypeScript contracts for all API domains |

---

## 4. Fully Implemented Functionality

1. **Authentication & Session:** Argon2id password hashing, short-lived JWT (15 min), rotating hashed refresh tokens (7-day expiry), token family rotation, reuse detection (family revocation), logout revocation, HttpOnly secure cookie, Bearer access token in memory, single-flight refresh on 401.
2. **User Management:** Profile read/update, role-based access (ADMIN, ANALYST, OPERATOR, VIEWER), email uniqueness, password rehash on upgrade.
3. **Organisation Management:** Create (ADMIN only), read own org, update own org (ADMIN), read org by ID (cross-org returns 404), slug generation with uniqueness, atomic registration (org + first ADMIN user).
4. **Audit Events:** Append-only table with DB trigger rejecting UPDATE/DELETE, organisation-scoped, JSONB metadata, actor tracking.
5. **Document Ingestion:** PDF/DOCX/XLSX/CSV upload, MIME + signature validation, SHA-256 checksums, atomic storage outside frontend tree, size limits per format, duplicate detection per organisation, encrypted not required (at rest on local fs).
6. **Document Extraction:** Multi-format extractors, pipeline stages (validation, extraction, table reconstruction, OCR fallback, semantic extraction, unit normalisation, evidence validation, quality gate), versioned extraction results, materials, properties, evidence records.
7. **Ingestion Job Engine:** Queued/running/completed/failed/partial/cancelled states, bounded retries with exponential backoff, cancellation, stage-level tracking, interrupted job recovery at startup, background scheduler.
8. **Material Intelligence:** Material concepts, property definitions, profiles (5 types), property observations (quantitative + qualitative), measurement conditions, observation versions (audit trail), review workflow, supersede with audit, comparability engine, validation, source reliability, statistics, completeness.
9. **Application Suitability:** Industrial applications (GLOBAL/ORGANISATION scope), requirements, suitability assessments with per-requirement outcomes, comparability grades, standard clause traceability.
10. **Standards Intelligence:** Standards, editions, clauses, governance lifecycle (DRAFT→UNDER_REVIEW→VERIFIED→PUBLISHED→SUPERSEDED/WITHDRAWN), verification status, review actions.
11. **Reports:** PDF generation from real suitability data, input snapshot for reproducibility, download, list, update title, assessment snapshots for point-in-time reproducibility.
12. **Industrial Knowledge Graph:** Graph nodes (23 entity types), typed relationships, facilities, industrial processes (versioned), resource flows (potential vs actual), symbiosis pathways with stages, bounded graph traversal, relationship verification/reject, graph review events. Cytoscape.js frontend graph visualisation with zoom, pan, node selection, filtering.
13. **Frontend:** React 19, TypeScript strict, Vite, Tailwind, React Router, TanStack Query, Zustand, Axios, React Hook Form, Zod. All lint, typecheck, and build pass.
14. **Material Aliases:** Alternative names for material concepts with organisation scoping, duplicate prevention, verification workflow.
15. **Requirement Versions:** Immutable snapshots of requirement state for reproducible assessments.
16. **Pending Review Count:** Dashboard metric counting UNVERIFIED/PENDING_REVIEW observations per organisation.

---

## 5. Partially Implemented Functionality

| Area | Current State | Gap |
|---|---|---|
| `alembic check` zero-drift | Migration state at `0010_reporting`; model metadata has index/constraint drift | Migration 76b2c90c90b0 renamed indexes and changed constraints; `alembic check` detects drift |
| Backend lint/format | Ruff check: 59 errors; Format: 39 files unformatted | Import sorting, unused imports, quoted annotations, datetime.UTC alias, `__all__` sorting |
| Graph Explorer frontend | `CytoscapeGraphExplorer` at `/network/graph` with Cytoscape.js, zoom, pan, node selection, filtering | Fully connected to traversal API |
| Overview metrics | Real metrics from organisation-scoped endpoints | Documents, facilities, profiles, assessments, standards, reports, pending reviews |
| Placeholder modules | compatibility, digital-twin, optimisation, passports, transformation | Labelled placeholders, no API backend, no UI beyond page shell |

---

## 6. Backend-Only Functionality (No Frontend Pages)

| Endpoint | Frontend Connection |
|---|---|
| `GET /api/v1/audit-events` | Connected via `useAuditEvents` hook and `AuditTrailPage` |
| `GET /api/v1/health`, `/health/ready` | Connected via `usePlatformHealth` hook and `SystemHealthPage` |
| `POST /api/v1/material-intelligence/observations/compare` | Connected via `materialIntelligenceService.compareObservations` |
| `POST /api/v1/material-intelligence/observations/{id}/validate` | Connected via `materialIntelligenceService` (not exposed as separate method) |
| `POST /api/v1/material-intelligence/observations/{id}/supersede` | Connected via `materialIntelligenceService.supersedeObservation` |
| `GET /api/v1/material-intelligence/observations/{id}/versions` | Connected via `materialIntelligenceService.getObservationVersions` |
| `POST /api/v1/material-intelligence/observations/{id}/conditions` | NOT in frontend service — missing frontend method |
| `GET /api/v1/material-intelligence/observations/{id}/conditions` | NOT in frontend service — missing frontend method |
| `GET /api/v1/material-intelligence/material-concepts` | Connected via `listMaterialConcepts`/`createMaterialConcept` |
| `GET /api/v1/material-intelligence/property-definitions` | Connected via `listPropertyDefinitions`/`createPropertyDefinition` |
| `POST /api/v1/ingestion/documents/{id}/reprocess` | Connected via `ingestionService.reprocessDocument` |
| `GET /api/v1/ingestion/documents/{id}/quality-findings` | Connected via `ingestionService.getQualityFindings` |
| `GET /api/v1/knowledge-graph/facilities/{id}/graph` | Connected via `knowledgeGraphService.getFacilityGraph` |
| `GET /api/v1/knowledge-graph/processes/{id}/inputs-outputs` | Connected via `knowledgeGraphService.getProcessInputsOutputs` |
| `POST /api/v1/knowledge-graph/traverse` | Connected via `knowledgeGraphService.traverse` |
| `GET /api/v1/knowledge-graph/nodes/{id}/connections` | Connected via `knowledgeGraphService.getNodeConnections` |
| `GET /api/v1/knowledge-graph/nodes/{id}/evidence` | Connected via `knowledgeGraphService.getNodeEvidence` |
| `POST /api/v1/knowledge-graph/pathways/{id}/review` | Connected via `knowledgeGraphService.reviewPathway` |

---

## 7. Missing Functionality

| Area | Gap | Severity |
|---|---|---|
| Rate limiting | No API rate limiting anywhere | HIGH |
| PostgreSQL RLS | Tenant isolation is application-layer only; no DB-level defence-in-depth | HIGH |
| Password reset | No forgot-password / reset flow | MEDIUM |
| Email verification | Users created with `is_verified=false` but no verification flow | MEDIUM |
| MFA/SSO | No multi-factor auth or single sign-on | MEDIUM |
| User invitations | No invite flow; users can only self-register | MEDIUM |
| Frontend type-safety on error responses | `use-api.ts` reads `errData.detail` but backend returns `{error: {code, message}}` | LOW |
| `use-api.ts` refetch | `refetch` is an empty async function (no-op) | LOW |

---

## 8. Duplicated Logic

| Duplication | Location | Recommendation |
|---|---|---|
| Suitability standard detail resolution | `endpoints/application_suitability.py` lines 402-428 and 554-575 (identical block) | Extract to a shared helper function |
| `_iso` datetime helper | `endpoints/application_suitability.py` line 69 and `endpoints/material_intelligence.py` line 136 | Move to shared utils module |
| `_require_write_role` | Defined in `application_suitability.py`, `material_intelligence.py`, `knowledge_graph.py`, `standards.py`, `material_aliases.py` | Could be a shared dependency, but current per-endpoint duplication is acceptable for clarity |
| ForbiddenError import pattern | `_require_write` in `standards.py` imports `ForbiddenError` inside function | Move to top-level import |

---

## 9. Architectural Inconsistencies

| Issue | Location | Details |
|---|---|---|
| `alembic check` drift | Migration 76b2c90c90b0 vs model metadata | Index renames, constraint recreation, type changes, removed FK/column |
| `material_property_observations.extraction_status` column | Dropped by migration 76b2c90c90b0 but model may reference it | Column removed from DB; need to verify model consistency |
| `material_concepts.family_id` FK | Dropped by migration 76b2c90c90b0; `material_families` table still exists | Orphaned table; FK removed but table remains |
| Index naming inconsistency | Migration 76b2c90c90b0 renamed indexes from `ix_*` short names to `op.f()` full names | `alembic check` detects drift; consider aligning model Index names with migration names |
| `use-api.ts` error parsing | Reads `errData.detail` but backend envelope is `{error: {code, message}}` | Would show "undefined" to users on error |
| `use-api.ts` refetch no-op | `refetch: async () => {}` | Non-functional refetch |

---

## 10. Security Findings (Summary — full detail in SECURITY_AUDIT.md)

| Finding | Severity | Location |
|---|---|---|
| No application-level rate limiting | HIGH | All endpoints |
| No PostgreSQL RLS | HIGH | All tables (tenant isolation is app-layer only) |
| Access token in memory only (no persistent storage) | MEDIUM | `authStore.ts` — session lost on refresh; by design |
| Refresh token cookie path scoped to `/api/v1/auth` | MEDIUM | `auth.py` — cookie not available to other paths (by design) |
| CORS allowlist from env (not wildcard) | OK | `config.py` |
| Password values not reflected in validation errors | OK | `exceptions.py` |
| Audit events append-only via DB trigger | OK | `0001_initial_schema.py` |
| Refresh token reuse revokes whole family | OK | `auth_service.py` |
| File upload: path traversal protection in storage key | OK | `storage/local.py` |
| File upload: file signature validation | OK | `validators/file_validator.py` |

---

## 11. Migration Consistency

- Migrations applied through `0013_assessment_snapshots` (head).
- Migration `76b2c90c90b0` (between 0008 and 0009 in the chain) renames indexes, drops `material_concepts.family_id` FK, drops `material_property_observations.extraction_status` column, changes unique constraints.
- Migration `0011_material_aliases` extends existing `material_aliases` table with organisation scoping, verification columns, and updated constraints.
- Migration `0012_requirement_versions` creates `application_requirement_versions` table.
- Migration `0013_assessment_snapshots` creates `assessment_snapshots` table.
- `alembic check` FAILS due to pre-existing drift between migration state and model metadata (unrelated to Phase 1 changes).
- No existing migrations were modified during this audit. All new migrations are additive.

---

## 12. Database Design Strengths

- UUID primary keys throughout
- Organisation ID on nearly every table for tenant scoping
- Foreign keys with appropriate ON DELETE behavior (RESTRICT, CASCADE, SET NULL)
- Check constraints for data validity (non-blank names, slug format, status enums, progress ranges)
- Indexes on foreign keys and query-heavy columns
- JSONB for metadata fields
- Append-only audit table with DB-level trigger
- Refresh token family rotation with SELECT FOR UPDATE
- Unique constraint with partial index for duplicate document detection (`status <> 'DELETED'`)

---

## 13. Files Reusable as-is (No Modification Needed)

All backend core, service, repository, model, migration, and endpoint files are structurally sound and reusable:
- `backend/app/core/` (config, security, exceptions, middleware, logging)
- `backend/app/db/` (base, session)
- `backend/app/api/` (router, dependencies, all endpoints)
- `backend/app/repositories/` (all four repositories)
- `backend/app/services/` (all four services)
- `backend/app/models/` (all 17 model files)
- `backend/app/modules/` (all five modules)
- `backend/alembic/versions/` (all 11 migrations)
- Frontend: `src/services/api.ts`, `src/services/auth.service.ts`, `src/stores/authStore.ts`, `src/types/*`, `src/app/router.tsx`, `src/components/*`

## 14. Files Requiring Modification

- `backend/app/models/material_profile.py` — unused `TYPE_CHECKING` import, import sorting, quoted annotations (lint)
- `backend/app/models/measurement_condition.py` — unused imports, import sorting (lint)
- `backend/app/models/observation_version.py` — unused imports, import sorting, quoted annotations (lint)
- `backend/app/schemas/__init__.py` — import sorting, `__all__` sorting (lint)
- `backend/app/modules/material_intelligence/` — multiple lint issues (imports, unused imports, datetime.UTC, sorted→min, string concatenation)
- `backend/app/modules/knowledge_graph/models/*.py` — import sorting
- `backend/app/modules/material_intelligence/repositories/*.py` — import sorting, unused imports
- `backend/app/modules/material_intelligence/services/__init__.py` — import sorting
- `alembic/env.py` — unused noqa directive (RUF100)
- Backend test files — 39 files need formatting (ruff format)
- `frontend/src/hooks/use-api.ts` — error parsing, refetch no-op