# CIRCUIT — Full-Stack Audit (`FRONTEND_AUDIT.md`)

**Audit Date:** 2026-12-27  
**Scope:** Full-stack read-only audit of `backend/` and `frontend/` (no code changes made).

---

## Executive Summary & Test Baseline

| Check | Command | Result | Notes |
|---|---|---|---|
| Backend tests | `make test-backend` (`pytest -q`) | **394 passed, 3 skipped** (26.79s) | Runs against isolated `circuit_test` PostgreSQL + PostGIS 3.7.1 DB. |
| Frontend tests | `make test-frontend` (`vitest run`) | **6 files, 31 passed** (1.60s) | `ResourcesPage.test.tsx` logs stderr `TypeError: ingestionService.getJobStages is not a function` & `getQualityFindings is not a function` due to incomplete test mock. |
| Backend lint | `ruff check .` | **Failed (59 errors)** | Unused imports, unsorted imports, `UP035`/`UP037`/`F821` in `backend/app/`. |
| Frontend lint | `npm run lint` (`eslint . --max-warnings 0`) | **Passed (0 warnings)** | — |
| Frontend typecheck | `npm run typecheck` (`tsc --noEmit`) | **Passed** | — |
| Frontend build | `npm run build` (`vite build`) | **Passed (1.12s)** | Single JS bundle `682.34 kB` (>500 kB warning; routes/graph/charts not code-split). |
| Live runtime | `GET /api/v1/health/ready`, `GET http://localhost:5173/` | **Healthy** | Backend `8000` (`database: ok`, `postgis: 3.7.1`), Frontend `5173` (`HTTP 200`). |

---

## 1. Backend Endpoint Inventory

All API routes are mounted under `/api/v1` (`backend/app/main.py`, `backend/app/api/v1/router.py`).  
Roles: `ADMIN`, `ANALYST`, `OPERATOR`, `VIEWER` (`backend/app/models/user.py`). `CurrentUser` = any active authenticated user (`backend/app/api/dependencies.py`).

### 1.1 Health & Auth & Identity

| Method | Path | Request Shape | Response Shape | Required Role | Tenant Scoping | Pagination / Filtering | Source |
|---|---|---|---|---|---|---|---|
| `GET` | `/health` | — | `HealthResponse` (`service`, `version`, `environment`, `timestamp`) | Public | N/A | — | `endpoints/health.py` |
| `GET` | `/health/ready` | — | `ReadinessResponse` (`status`, `checks.{database,postgis}`) | Public | N/A | — | `endpoints/health.py` |
| `POST` | `/auth/register` | `RegisterRequest` (`email`, `password`, `full_name`, `organisation_name`) | `UserRead` (`201`) | Public | Creates new Org + `ADMIN` user | — | `endpoints/auth.py` |
| `POST` | `/auth/login` | `LoginRequest` (`email`, `password`) | `TokenResponse` + `HttpOnly` refresh cookie | Public | Derived from user | — | `endpoints/auth.py` |
| `POST` | `/auth/refresh` | `circuit_refresh_token` cookie | `TokenResponse` + rotated cookie | Cookie | Derived from token | — | `endpoints/auth.py` |
| `POST` | `/auth/logout` | `circuit_refresh_token` cookie | `204 No Content` | Cookie | Revokes token family | — | `endpoints/auth.py` |
| `GET` | `/auth/me` | — | `UserRead` | `CurrentUser` | Caller's user | — | `endpoints/auth.py` |
| `GET` | `/users/me` | — | `UserRead` | `CurrentUser` | Caller's user | — | `endpoints/users.py` |
| `PATCH` | `/users/me` | `UserUpdate` (`full_name`, `password`, etc.) | `UserRead` | `CurrentUser` | Caller's user | — | `endpoints/users.py` |
| `POST` | `/organisations` | `OrganisationCreate` | `OrganisationRead` (`201`) | `ADMIN` | Caller's org | — | `endpoints/organisations.py` |
| `GET` | `/organisations/me` | — | `OrganisationRead` | `CurrentUser` | Caller's `organisation_id` | — | `endpoints/organisations.py` |
| `PATCH` | `/organisations/me` | `OrganisationUpdate` | `OrganisationRead` | `ADMIN` | Caller's `organisation_id` | — | `endpoints/organisations.py` |
| `GET` | `/organisations/{organisation_id}` | Path `organisation_id` | `OrganisationRead` | `ADMIN` | Must match caller's org | — | `endpoints/organisations.py` |
| `GET` | `/audit-events` | Query `limit` (1–100, default 20) | `list[AuditEventRead]` | `CurrentUser` | Caller's `organisation_id` | `limit` only (no offset/filters) | `endpoints/audit_events.py` |

### 1.2 Ingestion & Extraction (`/ingestion/*`, `endpoints/ingestion.py`)

`UploadUser` = `ADMIN | ANALYST | OPERATOR`.

| Method | Path | Request Shape | Response Shape | Required Role | Tenant Scoping | Pagination / Filtering |
|---|---|---|---|---|---|---|
| `POST` | `/ingestion/documents` | Multipart `file`, `document_category`, `description`, `source_reference` | `DocumentUploadResponse` (`201`) | `UploadUser` | `actor.organisation_id` | — |
| `GET` | `/ingestion/documents` | Query params | `IngestionDocumentList` (`items`, `total`, `page`, `page_size`, `total_pages`) | `CurrentUser` | `actor.organisation_id` | `page`, `page_size`, `search`, `format`, `status`, `processing_status`, `date_from`, `date_to`, `sort_by`, `sort_order` |
| `GET` | `/ingestion/documents/{document_id}` | Path `document_id` | `IngestionDocumentRead` | `CurrentUser` | `actor.organisation_id` | — |
| `GET` | `/ingestion/documents/{document_id}/download` | Path `document_id` | `StreamingResponse` (attachment + `nosniff`) | `CurrentUser` | `actor.organisation_id` | — |
| `POST` | `/ingestion/documents/{document_id}/archive` | Path `document_id` | `IngestionDocumentRead` | `UploadUser` | `actor.organisation_id` | — |
| `DELETE` | `/ingestion/documents/{document_id}` | Path `document_id` | `204 No Content` (soft-delete) | `UploadUser` | `actor.organisation_id` | — |
| `GET` | `/ingestion/documents/{document_id}/jobs` | Path `document_id` | `IngestionJobList` | `CurrentUser` | `actor.organisation_id` | `page`, `page_size`, `status` |
| `GET` | `/ingestion/documents/{document_id}/events` | Path `document_id` | `list[ProcessingEventRead]` | `CurrentUser` | `actor.organisation_id` | `limit` (1–500), `offset` |
| `GET` | `/ingestion/jobs` | Query params | `IngestionJobList` | `CurrentUser` | `actor.organisation_id` | `page`, `page_size`, `document_id`, `status`, `job_type` |
| `GET` | `/ingestion/jobs/{job_id}` | Path `job_id` | `IngestionJobRead` | `CurrentUser` | `actor.organisation_id` | — |
| `GET` | `/ingestion/documents/{document_id}/stages` | Path `document_id` | `JobStageList` | `CurrentUser` | `actor.organisation_id` | — |
| `GET` | `/ingestion/jobs/{job_id}/stages` | Path `job_id` | `JobStageList` | `CurrentUser` | `actor.organisation_id` | — |
| `POST` | `/ingestion/jobs/{job_id}/retry` | Path `job_id` | `JobRetryResponse` | `UploadUser` (in service) | `actor.organisation_id` | — |
| `POST` | `/ingestion/jobs/{job_id}/cancel` | Path `job_id` | `JobCancelResponse` | `UploadUser` (in service) | `actor.organisation_id` | — |
| `POST` | `/ingestion/documents/{document_id}/reprocess` | Path `document_id` | `JobRetryResponse` | `UploadUser` | `actor.organisation_id` | — |
| `POST` | `/ingestion/documents/{document_id}/extract` | Query `force_ocr` | `ExtractionStartResponse` | `UploadUser` | `actor.organisation_id` | — |
| `GET` | `/ingestion/documents/{document_id}/extraction` | Path `document_id` | `ExtractionResultRead` | `CurrentUser` | `actor.organisation_id` | — |
| `GET` | `/ingestion/documents/{document_id}/extraction/history` | Path `document_id` | `ExtractionResultList` | `CurrentUser` | `actor.organisation_id` | `page`, `page_size` |
| `GET` | `/ingestion/documents/{document_id}/extraction/compare` | Query `from`, `to` (UUIDs) | `ExtractionVersionCompare` | `CurrentUser` | **MISSING ORG FILTER (see §4)** | — |
| `GET` | `/ingestion/documents/{document_id}/materials` | Path `document_id` | `list[MaterialCandidateRead]` | `CurrentUser` | `actor.organisation_id` | — |
| `GET` | `/ingestion/documents/{document_id}/properties` | Path `document_id` | `list[ExtractedMeasurementRead]` | `CurrentUser` | `actor.organisation_id` | — |
| `GET` | `/ingestion/documents/{document_id}/evidence/{evidence_id}` | Path `document_id`, `evidence_id` | `EvidenceRecordRead` | `CurrentUser` | `actor.organisation_id` | — |
| `GET` | `/ingestion/documents/{document_id}/quality-findings` | Path `document_id` | `QualityFindingList` | `CurrentUser` | `actor.organisation_id` | — |

### 1.3 Material Intelligence & Application Suitability (`/material-intelligence/*`)

`_WRITE_ROLES` = `ADMIN | ANALYST | OPERATOR`.

| Method | Path | Request Shape | Response Shape | Required Role | Tenant Scoping | Pagination / Filtering | Source |
|---|---|---|---|---|---|---|---|
| `GET` | `/material-intelligence/material-concepts` | Query `search`, `limit` | `list[MaterialConceptRead]` | `CurrentUser` | Global (`NULL`) + caller's org | `search`, `limit` (1–500) | `material_intelligence.py` |
| `POST` | `/material-intelligence/material-concepts` | `MaterialConceptCreate` | `MaterialConceptRead` (`201`) | `_WRITE_ROLES` | **Sets `organisation_id=None` (global!)** | — | `material_intelligence.py` |
| `GET` | `/material-intelligence/property-definitions` | Query `search`, `limit` | `list[PropertyDefinitionRead]` | `CurrentUser` | Global (`NULL`) + caller's org | `search`, `limit` (1–500) | `material_intelligence.py` |
| `POST` | `/material-intelligence/property-definitions` | `PropertyDefinitionCreate` | `PropertyDefinitionRead` (`201`) | `_WRITE_ROLES` | Caller's `organisation_id` | — | `material_intelligence.py` |
| `POST` | `/material-intelligence/profiles` | `MaterialProfileCreate` | `MaterialProfileRead` (`201`) | `_WRITE_ROLES` (`ADMIN` for `GLOBAL_REFERENCE`) | Caller's org (or `None` if global) | — | `material_intelligence.py` |
| `GET` | `/material-intelligence/profiles` | Query params | `MaterialProfileListResponse` | `CurrentUser` | Global + caller's org | `profile_type`, `organisation_id`, `material_concept_id`, `page`, `page_size` | `material_intelligence.py` |
| `GET` | `/material-intelligence/profiles/{profile_id}` | Path `profile_id` | `MaterialProfileRead` | `CurrentUser` | Global or caller's org | — | `material_intelligence.py` |
| `PATCH` | `/material-intelligence/profiles/{profile_id}` | `MaterialProfileUpdate` | `MaterialProfileRead` | `_WRITE_ROLES` (`ADMIN` for global) | Global or caller's org | — | `material_intelligence.py` |
| `GET` | `/material-intelligence/profiles/{profile_id}/statistics` | Query filters | `dict` (variability stats) | `CurrentUser` | Profile check (`organisation_id` query param not clamped!) | `status`, `start_date`, `end_date`, `facility_reference`, `measurement_basis`, `property_definition_id` | `material_intelligence.py` |
| `GET` | `/material-intelligence/profiles/{profile_id}/completeness` | Path `profile_id` | `dict` | `CurrentUser` | Profile check | — | `material_intelligence.py` |
| `POST` | `/material-intelligence/profiles/{profile_id}/observations` | `MaterialPropertyObservationCreate` | `MaterialPropertyObservationRead` (`201`) | `_WRITE_ROLES` | Caller's org + provenance check | — | `material_intelligence.py` |
| `GET` | `/material-intelligence/profiles/{profile_id}/observations` | Query `status` | `list[MaterialPropertyObservationRead]` | `CurrentUser` | Profile check | `status` | `material_intelligence.py` |
| `POST` | `/material-intelligence/observations/compare` | `CompareObservationsRequest` | Comparison `dict` | `CurrentUser` | Both observations org-checked | — | `material_intelligence.py` |
| `GET` | `/material-intelligence/observations/{observation_id}` | Path `observation_id` | `MaterialPropertyObservationRead` | `CurrentUser` | Profile check | — | `material_intelligence.py` |
| `POST` | `/material-intelligence/observations/{observation_id}/validate` | Path `observation_id` | Validation `dict` | `CurrentUser` | Profile check | — | `material_intelligence.py` |
| `POST`/`PATCH` | `/material-intelligence/observations/{observation_id}/review` | `ReviewObservationRequest` / query | `MaterialPropertyObservationRead` | `_WRITE_ROLES` | Profile check | — | `material_intelligence.py` |
| `POST` | `/material-intelligence/observations/{observation_id}/supersede` | `SupersedeObservationRequest` | `MaterialPropertyObservationRead` | `_WRITE_ROLES` | Profile + provenance check | — | `material_intelligence.py` |
| `GET` | `/material-intelligence/observations/{observation_id}/versions` | Path `observation_id` | `list[ObservationVersionRead]` | `CurrentUser` | Profile check | — | `material_intelligence.py` |
| `POST`/`GET` | `/material-intelligence/observations/{observation_id}/conditions` | `MeasurementConditionCreate` / — | `MeasurementConditionRead` | `_WRITE_ROLES` (POST) / `CurrentUser` (GET) | Profile check | — | `material_intelligence.py` |
| `GET`/`POST` | `/material-intelligence/applications` | `IndustrialApplicationCreate` | `IndustrialApplicationRead` | `CurrentUser` (GET) / `_WRITE_ROLES` (POST) | Global + caller's org | `scope`, `industrial_sector`, `is_active`, `search`, `limit` | `application_suitability.py` |
| `GET`/`PATCH`/`DELETE` | `/material-intelligence/applications/{application_id}` | `IndustrialApplicationUpdate` | `IndustrialApplicationRead` / `204` | `CurrentUser` (GET) / `_WRITE_ROLES` | Global or caller's org | — | `application_suitability.py` |
| `GET`/`POST` | `/material-intelligence/applications/{application_id}/requirements` | `ApplicationRequirementCreate` | `ApplicationRequirementRead` | `CurrentUser` (GET) / `_WRITE_ROLES` | App org check | — | `application_suitability.py` |
| `GET`/`PATCH`/`DELETE` | `/material-intelligence/applications/{application_id}/requirements/{requirement_id}` | `ApplicationRequirementUpdate` | `ApplicationRequirementRead` / `204` | `CurrentUser` (GET) / `_WRITE_ROLES` | App org check | — | `application_suitability.py` |
| `POST` | `/material-intelligence/suitability/evaluate` | `SuitabilityAssessmentRequest` | `SuitabilityAssessmentResponse` (`201`) | `CurrentUser` **(no write role check!)** | Caller's org | — | `application_suitability.py` |
| `GET` | `/material-intelligence/suitability` | Query `material_profile_id`, `application_id`, `status`, `limit` | `list[MaterialApplicationSuitabilityRead]` | `CurrentUser` | Caller's org | `limit` (default 100) | `application_suitability.py` |
| `GET` | `/material-intelligence/suitability/{assessment_id}` | Path `assessment_id` | `MaterialApplicationSuitabilityRead` | `CurrentUser` | Caller's org | — | `application_suitability.py` |
| `PATCH` | `/material-intelligence/suitability/{assessment_id}/status` | `MaterialApplicationSuitabilityUpdate` | `MaterialApplicationSuitabilityRead` | `CurrentUser` **(no write role check!)** | Caller's org | — | `application_suitability.py` |
| `GET` | `/material-intelligence/suitability/{assessment_id}/requirements` | Path `assessment_id` | `list[ApplicationRequirementAssessmentRead]` | `CurrentUser` | Caller's org | — | `application_suitability.py` |

### 1.4 Reports (`/reports/*`, `endpoints/reports.py`)

| Method | Path | Request Shape | Response Shape | Required Role | Tenant Scoping | Pagination / Filtering |
|---|---|---|---|---|---|---|
| `POST` | `/reports` | `AssessmentReportCreate` | `AssessmentReportRead` (`201`) | `CurrentUser` **(no write role check!)** | Caller's `organisation_id` | — |
| `GET` | `/reports` | Query params | `AssessmentReportListResponse` | `CurrentUser` | Caller's `organisation_id` | `material_profile_id`, `application_id`, `status`, `page`, `page_size` |
| `GET` | `/reports/{report_id}` | Path `report_id` | `AssessmentReportRead` | `CurrentUser` | Caller's `organisation_id` | — |
| `PATCH` | `/reports/{report_id}` | `AssessmentReportUpdate` (`title`) | `AssessmentReportRead` | `CurrentUser` **(no write role check!)** | Caller's `organisation_id` | — |
| `GET` | `/reports/{report_id}/download` | Path `report_id` | `StreamingResponse` (`application/pdf`) | `CurrentUser` | Caller's `organisation_id` | — |

### 1.5 Standards (`/standards/*`, `endpoints/standards.py`)

`_WRITE_ROLES` = `ADMIN | ANALYST | OPERATOR`, `_REVIEW_ROLES` = `ADMIN | ANALYST`.

| Method | Path | Request Shape | Response Shape | Required Role | Tenant Scoping | Pagination / Filtering |
|---|---|---|---|---|---|---|
| `GET` | `/standards` | Query params | `list[StandardRead]` | `CurrentUser` | Global (`NULL`) + caller's org | `search`, `status`, `verification_status`, `industry`, `material_category`, `application_category`, `limit`, `offset` |
| `POST` | `/standards` | `StandardCreate` | `StandardRead` (`201`) | `_WRITE_ROLES` | Caller's org (or global) | — |
| `GET`/`PATCH`/`DELETE` | `/standards/{standard_id}` | `StandardUpdate` | `StandardRead` / `204` | `CurrentUser` (GET) / `_WRITE_ROLES` | Global or caller's org | — |
| `POST` | `/standards/{standard_id}/review` | `StandardReviewAction` | `StandardRead` | `_REVIEW_ROLES` | Org-scoped | — |
| `GET`/`POST` | `/standards/{standard_id}/editions` | `StandardEditionCreate` | `list[StandardEditionRead]` / `StandardEditionRead` | `CurrentUser` (GET) / `_WRITE_ROLES` | Parent standard visibility | `status`, `limit`, `offset` |
| `GET`/`PATCH` | `/standards/{standard_id}/editions/{edition_id}` | `StandardEditionUpdate` | `StandardEditionRead` | `CurrentUser` (GET) / `_WRITE_ROLES` | Parent standard visibility | — |
| `POST` | `/standards/{standard_id}/editions/{edition_id}/review` | `StandardReviewAction` | `StandardEditionRead` | `_REVIEW_ROLES` | Parent standard visibility | — |
| `GET`/`POST` | `/standards/{standard_id}/editions/{edition_id}/clauses` | `StandardClauseCreate` | `list[StandardClauseRead]` / `StandardClauseRead` | `CurrentUser` (GET) / `_WRITE_ROLES` | Parent standard visibility | `verification_status`, `limit`, `offset` |
| `GET` | `/standards/clauses/{clause_id}` | Path `clause_id` | `StandardClauseRead` | `CurrentUser` | Org-scoped | — |
| `PATCH` | `/standards/{standard_id}/editions/{edition_id}/clauses/{clause_id}` | `StandardClauseUpdate` | `StandardClauseRead` | `_WRITE_ROLES` | Parent standard visibility | — |
| `GET` | `/standards/reference/governance-states` | — | `list[str]` | Public | N/A | — |
| `GET` | `/standards/reference/verification-statuses` | — | `list[str]` | Public | N/A | — |

### 1.6 Knowledge Graph & Network (`/knowledge-graph/*`, `endpoints/knowledge_graph.py`)

`_WRITE_ROLES` = `ADMIN | ANALYST | OPERATOR`, `_REVIEW_ROLES` = `ADMIN | ANALYST`.

| Method | Path | Request Shape | Response Shape | Required Role | Tenant Scoping | Pagination / Filtering |
|---|---|---|---|---|---|---|
| `GET`/`POST` | `/knowledge-graph/nodes` | `GraphNodeCreate` | `list[GraphNodeListItem]` / `GraphNodeRegisterResponse` | `CurrentUser` (GET) / `_WRITE_ROLES` | Caller's org + global | `entity_type`, `node_status`, `source_type`, `search`, `page`, `page_size` |
| `GET`/`PATCH` | `/knowledge-graph/nodes/{node_id}` | `GraphNodeUpdate` | `GraphNodeRead` | `CurrentUser` (GET) / `_WRITE_ROLES` | Caller's org + global | — |
| `GET`/`POST` | `/knowledge-graph/relationships` | `GraphRelationshipCreate` | `list[GraphRelationshipRead]` / `GraphRelationshipRead` | `CurrentUser` (GET) / `_WRITE_ROLES` | Caller's org | `source_node_id`, `target_node_id`, `relationship_type`, `relationship_status`, `verification_status`, `page`, `page_size` |
| `GET`/`PATCH` | `/knowledge-graph/relationships/{relationship_id}` | `GraphRelationshipUpdate` | `GraphRelationshipRead` | `CurrentUser` (GET) / `_WRITE_ROLES` | Caller's org | — |
| `POST` | `/knowledge-graph/relationships/{relationship_id}/verify` | `GraphRelationshipVerify` | `GraphRelationshipRead` | `_REVIEW_ROLES` | Caller's org | — |
| `POST` | `/knowledge-graph/relationships/{relationship_id}/reject` | — | `GraphRelationshipRead` | `_REVIEW_ROLES` | Caller's org | — |
| `GET`/`POST` | `/knowledge-graph/facilities` | `FacilityCreate` | `list[FacilityRead]` / `FacilityRead` | `CurrentUser` (GET) / `_WRITE_ROLES` | Caller's org | `facility_type`, `industrial_sector`, `status`, `verification_status`, `search`, `page`, `page_size` |
| `GET` | `/knowledge-graph/facilities/{facility_id}` | Path `facility_id` | `FacilityRead` | `CurrentUser` | Caller's org | — |
| `GET` | `/knowledge-graph/facilities/{facility_id}/graph` | Query `max_depth` (1–10) | Traversal `dict` | `CurrentUser` | Caller's org + global | `max_depth` |
| `GET`/`POST` | `/knowledge-graph/processes` | `IndustrialProcessCreate` | `list[IndustrialProcessRead]` / `IndustrialProcessRead` | `CurrentUser` (GET) / `_WRITE_ROLES` | Caller's org | `facility_id`, `process_category`, `industrial_sector`, `status`, `page`, `page_size` |
| `GET`/`PATCH` | `/knowledge-graph/processes/{process_id}` | `IndustrialProcessUpdate` | `IndustrialProcessRead` | `CurrentUser` (GET) / `_WRITE_ROLES` | Caller's org | — |
| `GET` | `/knowledge-graph/processes/{process_id}/inputs-outputs` | Path `process_id` | `{process_id, inputs, outputs}` | `CurrentUser` | Caller's org | — |
| `GET`/`POST` | `/knowledge-graph/resource-flows` | `ResourceFlowCreate` | `list[ResourceFlowRead]` / `ResourceFlowRead` | `CurrentUser` (GET) / `_WRITE_ROLES` | Caller's org | `source_facility_id`, `source_process_id`, `destination_facility_id`, `destination_process_id`, `destination_application_id`, `material_profile_id`, `flow_type`, `flow_status`, `is_potential`, `page`, `page_size` |
| `GET`/`PATCH` | `/knowledge-graph/resource-flows/{flow_id}` | `ResourceFlowUpdate` | `ResourceFlowRead` | `CurrentUser` (GET) / `_WRITE_ROLES` | Caller's org | — |
| `POST` | `/knowledge-graph/traverse` | `TraverseRequest` | `{root_node_id, nodes, edges, truncated}` | `CurrentUser` | Caller's org + global | `direction`, `max_depth`, `node_types`, `relationship_types`, `relationship_statuses`, `verification_statuses` |
| `GET` | `/knowledge-graph/nodes/{node_id}/connections` | Path `node_id` | `dict` | `CurrentUser` | Caller's org | `direction`, `relationship_type`, `relationship_status`, `limit`, `offset` |
| `GET` | `/knowledge-graph/nodes/{node_id}/evidence` | Path `node_id` | `list/dict` | `CurrentUser` | Caller's org | — |
| `GET`/`POST`/`PATCH` | `/knowledge-graph/pathways` & `/{pathway_id}` | `IndustrialSymbiosisPathway*` | `IndustrialSymbiosisPathwayRead` | `CurrentUser` (GET) / `_WRITE_ROLES` | Caller's org | `pathway_status`, `search`, `page`, `page_size` |
| `POST` | `/knowledge-graph/pathways/{pathway_id}/review` | `PathwayReview` | `IndustrialSymbiosisPathwayRead` | `_REVIEW_ROLES` | Caller's org | — |
| `GET` | `/knowledge-graph/reference/{node-types,relationship-types,flow-types,pathway-statuses,relationship-statuses}` | — | Reference option lists | Public | N/A | — |

---

## 2. Capability Coverage Matrix

| Capability | Status | Proof (Backend & Frontend File Paths) |
|---|---|---|
| **Document upload, extraction stages, quality gate, retry, download, version history** | **PARTIAL** | Backend complete (`endpoints/ingestion.py`, `orchestrator.py`, `quality_gate.py`). Frontend `DocumentLibraryPage.tsx` + `DocumentDetailsPanel.tsx` + `DocumentUploadZone.tsx` exist, but `ingestion.service.ts` has `getEvidence` wrong URL, `getExtractionHistory` wrong return type (`ExtractionResult[]` vs `ExtractionResultList`), and `createDownloadUrl` lacks auth header. |
| **Material resolution, candidate concepts, material profiles** | **PARTIAL** | Backend has `/material-concepts`, `/profiles`, `/documents/{id}/materials` (`material_intelligence.py`, `ingestion.py`). Frontend `MaterialLibraryPage.tsx` only renders a flat `listProfiles()` table — `MaterialProfileExplorer.tsx` is orphaned (not routed in `/resources/materials`), and there is no candidate approve/reject UI or backend endpoint for candidate resolution. |
| **Property observations, units, measurement basis, test methods, source evidence** | **PARTIAL** | Backend complete (`material_intelligence.py`, `property_comparability.py`, `property_validation.py`). Frontend `PropertyLibraryPage.tsx` & `EvidenceLibraryPage.tsx` have **dead row clicks** (no `onRowClick` on `DataTable`, so `DetailDrawer` never opens). `ScientificPropertyViewer.tsx` & `VariabilityAnalysis.tsx` are orphaned from `/resources/properties`. |
| **Application registry, requirements, suitability assessment, missing tests, reports** | **PARTIAL** | Backend complete (`application_suitability.py`, `reports.py`). Frontend `NewAssessmentPage.tsx` runs the 5-step stepper, `AssessmentHistoryPage.tsx` lists assessments (no drilldown to requirement outcomes/missing tests), `AssessmentReportsPage.tsx` lists reports (**no download button**), and **no Applications registry tab/page** is routed under `/assessments`. |
| **Standards, editions, clauses, governance, verification, publication** | **PARTIAL** | Backend complete (`endpoints/standards.py`, `standard_service.py`). Frontend has `StandardsLibraryPage.tsx`, `StandardDetailPage.tsx`, `StandardsReviewQueuePage.tsx`, `StandardsEditionsPage.tsx`, `StandardsCreatePage.tsx` — but `/standards/new` is **not in `router.tsx`** (caught by `:standardId`!), `/standards/editions` is a separate tab instead of inside detail, and `StandardsReviewQueuePage.tsx` has no inline review/publish action. |
| **Facilities, processes, resource flows, pathways, knowledge graph** | **PARTIAL** | Backend complete (`endpoints/knowledge_graph.py`). Frontend has `NetworkOverviewPage.tsx`, `FacilitiesPage.tsx`, `FacilityDetailPage.tsx`, `ProcessesPage.tsx`, `ProcessDetailPage.tsx`, `ResourceFlowsPage.tsx`, `GraphExplorerPage.tsx` (`KnowledgeGraphExplorer.tsx`). Missing: dedicated Pathways UI/tab, create/edit forms for facilities/processes/flows in `/network/*`, and mobile list view fallback in `GraphExplorerPage.tsx`. |
| **Organisation, users, roles, audit trail, system health** | **PARTIAL** | Backend has `/organisations/me`, `/users/me`, `/audit-events`, `/health/ready`. **Backend gap:** no endpoints to list/invite/manage organisation users or change roles (`endpoints/users.py` only has `/me`). Frontend `UsersRolesPage.tsx` only shows current user + static role card; `SettingsPage.tsx` (user profile edit) is unrouted. |
| **Global search** | **MISSING** (Backend) / **PARTIAL** (Frontend) | No backend global search endpoint across entities. `Header.tsx` search bar only redirects to `/resources/documents?search=...`. |
| **Notifications** | **MISSING** | No backend notifications endpoint/model. `Header.tsx` renders a dead `<Bell>` button with no `onClick`. |

---

## 3. Frontend Defects

1. **Dead UI controls:**
   - `frontend/src/components/layout/Header.tsx` (L109–115): Notifications `<button aria-label="Notifications">` has no `onClick` handler and no popover/backend backing.
   - `frontend/src/features/resources/PropertyLibraryPage.tsx` (L62–74): `DetailDrawer` for profile properties is wired to `selectedProfile`, but `DataTable` has no `onRowClick` prop — clicking a row does nothing.
   - `frontend/src/features/resources/EvidenceLibraryPage.tsx` (L63–99): Same bug — `DataTable` has no `onRowClick` prop, so `selectedDoc` is never set and the drawer never opens.
   - `frontend/src/features/assessments/AssessmentReportsPage.tsx`: Lists generated reports with no Download button/action despite `reportsService.downloadReport` existing.
   - `frontend/src/features/assessments/AssessmentHistoryPage.tsx`: Lists past assessments with no row click or detail drawer to inspect requirement-level outcomes or missing tests.
2. **Broken routes & navigation:**
   - `frontend/src/features/standards/StandardsLibraryPage.tsx` (L110): "Create standard" button navigates to `/standards/new`, which is not defined in `router.tsx` — it matches `standards/:standardId` and sends `"new"` as a UUID to `GET /standards/new`, failing with `422`. `StandardsCreatePage.tsx` is unrouted.
   - `frontend/src/features/settings/SettingsPage.tsx`: Exists with profile/organisation editing, but is not routed anywhere (`/settings` redirects to `/administration`). `Header.tsx` "Account settings" links to `/administration/users` (a read-only role page) instead of user profile settings.
   - `frontend/src/components/layout/Header.tsx` (L76): Clicking the CIRCUIT brand logo calls `toggleSidebar()`, unexpectedly toggling the sidebar.
3. **Hardcoded / misleading data:**
   - `frontend/src/features/overview/OverviewPage.tsx` (L21–59, L261): `WORKFLOW_STEPS` and `PIPELINE_STAGES` are hardcoded static arrays (`Processing`, `Awaiting Review`, `Requires Action`, `Completed` with no counts), even though L261 claims `"Pipeline counts are derived from real assessment records."`
   - `frontend/src/features/overview/useOverviewMetrics.ts` (L81): `publishedStandards` calls `standardsService.listStandards()` with no `status: 'PUBLISHED'` filter, counting draft/under-review standards as published.
   - `frontend/src/features/compatibility/`, `digital-twin/`, `optimisation/`, `passports/`: Legacy `ModulePlaceholder` pages still exist in `src/features/` (though redirected in `router.tsx`).
4. **API client contract bugs & console errors:**
   - `frontend/src/services/ingestion.service.ts` (L195–200): `getEvidence(evidenceId)` calls `/ingestion/documents/evidence/${evidenceId}` instead of `/ingestion/documents/${documentId}/evidence/${evidenceId}` (always 404/422).
   - `frontend/src/services/ingestion.service.ts` (L150–153): `createDownloadUrl(documentId)` returns an unauthenticated URL; browser navigation to it fails with `401`.
   - `frontend/src/services/ingestion.service.ts` (L174–179): `getExtractionHistory` types return as `ExtractionResult[]`, but backend returns `ExtractionResultList` (`{ items, total, page, page_size, total_pages }`).
   - `frontend/src/features/resources/ResourcesPage.test.tsx`: Logs `TypeError: ingestionService.getJobStages is not a function` and `getQualityFindings is not a function` to stderr.
5. **Design system & performance gaps (relative to target spec):**
   - Current theme (`tailwind.config.js`) uses "Botanical Industrial" (`#F8F7F0` cream, `#0D3024` deep green, DM Serif Display, JetBrains Mono) instead of "Coastal Editorial Industrial" (`#F0E7DA` paper, `#1B4A5E` teal, `#6F9BAA` dusty-blue, Bebas Neue, IBM Plex Mono, Inter, self-hosted fonts).
   - `vite build` produces a single `682.34 kB` JS chunk; routes, graph (`KnowledgeGraphExplorer`), and charts (`recharts`) are not lazy-loaded.

---

## 4. Security and Integrity Risks

1. **Cross-tenant data leak in `compare_extraction_versions` (HIGH):**
   - `backend/app/api/v1/endpoints/ingestion.py` (L590–617): Queries `ExtractionVersion` by `id` and `document_id` **without** filtering by `organisation_id == actor.organisation_id` or calling `IngestionService.get_document(actor, document_id)`. Any authenticated user in Org B who obtains a `document_id` and two `version_id`s from Org A can diff and read Org A's extracted material and property names.
2. **Missing RBAC write-role checks on Suitability & Reporting endpoints (MEDIUM):**
   - `backend/app/api/v1/endpoints/application_suitability.py` (L354, L498): `POST /material-intelligence/suitability/evaluate` and `PATCH /material-intelligence/suitability/{assessment_id}/status` only require `CurrentUser` — a `VIEWER` can trigger evaluations and mutate assessment statuses.
   - `backend/app/api/v1/endpoints/reports.py` (L34, L108): `POST /reports` and `PATCH /reports/{report_id}` only require `CurrentUser` — a `VIEWER` can generate and rename reports.
3. **Global ontology pollution in `POST /material-concepts` (MEDIUM):**
   - `backend/app/api/v1/endpoints/material_intelligence.py` (L555–600): `create_material_concept` allows any `_WRITE_ROLES` user (`OPERATOR`, `ANALYST`, `ADMIN`) to create a `MaterialConcept` with `organisation_id=None` (globally visible to all tenants), unlike `create_property_definition` which sets `organisation_id=current_user.organisation_id`.
4. **Unclamped `organisation_id` query filter in `get_profile_statistics` (LOW):**
   - `backend/app/api/v1/endpoints/material_intelligence.py` (L861–881): Accepts `organisation_id` query param and passes it to `service.get_statistics(...)` without checking it matches `current_user.organisation_id` (relevant when querying a `GLOBAL_REFERENCE` profile).
5. **Audit events readable by `VIEWER` (LOW):**
   - `backend/app/api/v1/endpoints/audit_events.py` (L17): `GET /audit-events` requires `CurrentUser` rather than `ADMIN` (or `ADMIN | ANALYST`).
6. **File upload & download posture (VERIFIED SAFE):**
   - `file_validator.py` enforces extension/MIME/magic-byte alignment, rejects encrypted PDFs, bounds CSV rows/columns/chars, and checks ZIP uncompressed size/ratio against zip bombs.
   - `local.py` writes atomically via temp file + `os.replace`, keys by `{organisation_id}/{document_id}/original`, and rejects path traversal (`_resolve_key`).
   - Downloads stream with `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`, and `Cache-Control: private, no-store`.

---

## 5. Proposed Route Map & Backend Gaps

### 5.1 Proposed Route Map (Phase 2 Alignment)

| Section | Base Route | Secondary Tabs / Sub-routes | Legacy Redirects |
|---|---|---|---|
| **Overview** | `/overview` | None | `/` → `/overview` |
| **Resources** | `/resources` | `/resources/documents`, `/resources/documents/:documentId`, `/resources/materials`, `/resources/properties`, `/resources/evidence` | `/material-intelligence` → `/resources/materials`, `/passports` → `/resources/evidence` |
| **Assessments** | `/assessments` | `/assessments/new`, `/assessments/history`, `/assessments/history/:assessmentId`, `/assessments/reports`, `/assessments/applications` | `/application-suitability`, `/compatibility` → `/assessments/new`, `/reports` → `/assessments/reports` |
| **Standards** | `/standards` | `/standards/library`, `/standards/review-queue`, `/standards/:standardId` (editions & clauses live inside detail; remove `/standards/editions` tab, add `/standards/new` or modal) | — |
| **Network** | `/network` | `/network/summary` (alias `/network/overview`), `/network/facilities`, `/network/facilities/:facilityId`, `/network/processes`, `/network/processes/:processId`, `/network/flows` (alias `/network/resource-flows`), `/network/graph` | `/knowledge-graph` → `/network/graph`, `/transformation`, `/optimisation`, `/digital-twin` → `/network/summary` |
| **Administration** | `/administration` | `/administration` (Organisation), `/administration/users`, `/administration/audit`, `/administration/health` (alias `/administration/system`) | `/settings` → `/administration` (profile settings in header profile menu) |

### 5.2 Backend Gaps (Do Not Fake in UI)

1. **Organisation user management:** No `GET /users` (org member list), `POST /users/invite`, or `PATCH /users/{id}/role` endpoints exist (`endpoints/users.py` only has `/me`).
2. **Global search:** No cross-entity search endpoint exists (`/search`).
3. **Notifications:** No notifications model or `/notifications` endpoint exists.
4. **Candidate material resolution workflow:** `GET /ingestion/documents/{id}/materials` returns extracted candidates, but there is no backend endpoint to approve/reject/link a candidate directly to a `MaterialConcept`/`MaterialProfile`.
5. **Audit trail pagination & filtering:** `GET /audit-events` only supports `limit` (no `offset`/`page`, `action`, `actor_user_id`, or date range filters).
6. **Global property observations listing:** Observations can only be listed per-profile (`GET /profiles/{profile_id}/observations`), not across all profiles in an organisation.
7. **Overview pipeline counts:** No dedicated summary/counts endpoint; metrics require 6 parallel list requests (and `listStandards` does not return a `total` count wrapper, only an array capped at `limit`).
