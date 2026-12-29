# CIRCUIT — Frontend Coverage Matrix (`FRONTEND_COVERAGE.md`)

**Source of Truth:** `http://127.0.0.1:8000/api/v1/openapi.json` (**95 paths, 131 operations**) + backend endpoint/service code + `frontend/src/`.

## Critical Findings Verified in Code

1. **`PATCH /api/v1/material-intelligence/suitability/{assessment_id}/status` IS open to read-only (`VIEWER`) users:**
   - [application_suitability.py](file:///Users/shantanu/Circuit/backend/app/api/v1/endpoints/application_suitability.py#L493-L522) uses `current_user: CurrentUser` without `_require_write_role(current_user)`.
   - [suitability_service.py](file:///Users/shantanu/Circuit/backend/app/modules/material_intelligence/services/suitability_service.py#L189-L212) checks `organisation_id` only, not `role`. Any `VIEWER` can mutate `assessment_status` (`DRAFT` / `COMPLETED` / `REQUIRES_REVIEW`).
   - **Related:** `POST /api/v1/material-intelligence/suitability/evaluate` ([application_suitability.py](file:///Users/shantanu/Circuit/backend/app/api/v1/endpoints/application_suitability.py#L348-L358)) and `POST`/`PATCH /api/v1/reports` ([reports.py](file:///Users/shantanu/Circuit/backend/app/api/v1/endpoints/reports.py#L28-L120)) also lack write-role checks (`CurrentUser` only).
2. **Standards Endpoints Verified:**
   - **17 operations** across 13 paths exist in `openapi.json` and [standards.py](file:///Users/shantanu/Circuit/backend/app/api/v1/endpoints/standards.py): full CRUD for standards, editions, and clauses (except no `DELETE` for editions or clauses), plus `/review` transitions on standards and editions, `GET /standards/clauses/{clause_id}`, and 2 reference metadata endpoints.
3. **Reports Endpoints Verified:**
   - **5 operations** across 3 paths exist in `openapi.json` and [reports.py](file:///Users/shantanu/Circuit/backend/app/api/v1/endpoints/reports.py): `POST /reports` (PDF generation), `GET /reports` (paginated list), `GET /reports/{report_id}`, `PATCH /reports/{report_id}` (title only), and `GET /reports/{report_id}/download` (PDF stream). There is **no** CSV export endpoint and **no** delete endpoint.
4. **Pagination & Totals Note for Overview:**
   - `GET /ingestion/documents`, `GET /material-intelligence/profiles`, and `GET /reports` return `{ items, total, page, page_size, total_pages }`.
   - `GET /material-intelligence/suitability` and `GET /knowledge-graph/facilities` return plain arrays capped by `limit` (default `100` and `500`), **not** `{ total }` wrappers. Per rule §3 ("If an endpoint returns no total, do not count a single page; omit the card and report the gap"), Overview must only show real `total` counts for Documents, Material Profiles, and Reports, and report the missing `total` wrapper for Assessments and Facilities.

---

## Complete Endpoint Coverage (131 Operations)

Legend for **Current UI State**:
- **Wired**: Called by a routed screen with working UI.
- **Partial**: Called by a routed screen, but missing actions/fields/detail view.
- **Service Only**: Method exists in `api.service.ts` / `services/*.ts`, not wired to any routed screen.
- **Broken**: Wired in frontend with wrong URL/contract or unrouted target.
- **Unwired**: Exists in backend & OpenAPI; no frontend service method or screen yet.

### 1. Health & Authentication & Identity (14 Operations)

| Method | Path | Required Role | Target Screen | Current UI State |
|---|---|---|---|---|
| `GET` | `/api/v1/health` | Public | Administration → System Health | Wired (`SystemHealthPage.tsx`) |
| `GET` | `/api/v1/health/ready` | Public | Administration → System Health | Wired (`SystemHealthPage.tsx`) |
| `POST` | `/api/v1/auth/register` | Public | `/register` | Wired (`RegisterPage.tsx`) |
| `POST` | `/api/v1/auth/login` | Public | `/login` | Wired (`LoginPage.tsx`) |
| `POST` | `/api/v1/auth/refresh` | Cookie | Auth bootstrap / 401 interceptor | Wired (`api.ts`, `AuthBootstrap.tsx`) |
| `POST` | `/api/v1/auth/logout` | Cookie | Account menu → Sign out | Wired (`Header.tsx`, `useLogout.ts`) |
| `GET` | `/api/v1/auth/me` | `CurrentUser` | Auth bootstrap | Wired (`AuthBootstrap.tsx`) |
| `GET` | `/api/v1/users/me` | `CurrentUser` | Account menu → Profile (`/account`) | Partial (`AuthBootstrap` uses `/auth/me`; `SettingsPage` uses store) |
| `PATCH` | `/api/v1/users/me` | `CurrentUser` | Account menu → Profile (`/account`) | Wired (`SettingsPage.tsx`) |
| `POST` | `/api/v1/organisations` | `ADMIN` | Administration → Organisation | Unwired (no multi-org switcher; single-org context) |
| `GET` | `/api/v1/organisations/me` | `CurrentUser` | Administration → Organisation | Wired (`OrganisationSettingsPage.tsx`) |
| `PATCH` | `/api/v1/organisations/me` | `ADMIN` | Administration → Organisation | Wired (`OrganisationSettingsPage.tsx`) |
| `GET` | `/api/v1/organisations/{organisation_id}` | `ADMIN` | Administration → Organisation | Unwired (redundant with `/organisations/me`) |
| `GET` | `/api/v1/audit-events` | `CurrentUser` | Administration → Audit & Overview | Wired (`AuditTrailPage.tsx`, `OverviewPage.tsx`; missing filter UI) |

### 2. Ingestion & Document Processing (23 Operations)

| Method | Path | Required Role | Target Screen | Current UI State |
|---|---|---|---|---|
| `POST` | `/api/v1/ingestion/documents` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Documents (Upload drawer) | Wired (`DocumentUploadZone.tsx`) |
| `GET` | `/api/v1/ingestion/documents` | `CurrentUser` | Resources → Documents, Overview | Wired (`DocumentLibrary.tsx`) |
| `GET` | `/api/v1/ingestion/documents/{document_id}` | `CurrentUser` | Resources → Documents → Detail | Wired (`DocumentDetailsPanel.tsx`) |
| `GET` | `/api/v1/ingestion/documents/{document_id}/download` | `CurrentUser` | Resources → Documents | Partial (`downloadDocument` works; `createDownloadUrl` unauthenticated) |
| `POST` | `/api/v1/ingestion/documents/{document_id}/archive` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Documents | Wired (`DocumentLibrary.tsx`) |
| `DELETE` | `/api/v1/ingestion/documents/{document_id}` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Documents | Wired (`DocumentLibrary.tsx`) |
| `GET` | `/api/v1/ingestion/documents/{document_id}/jobs` | `CurrentUser` | Resources → Documents → Detail | Wired (`DocumentDetailsPanel.tsx`) |
| `GET` | `/api/v1/ingestion/documents/{document_id}/events` | `CurrentUser` | Resources → Documents → Detail | Wired (`ProcessingEventTimeline.tsx`) |
| `GET` | `/api/v1/ingestion/jobs` | `CurrentUser` | Overview (failed jobs) | Partial (`useOverviewMetrics.ts`) |
| `GET` | `/api/v1/ingestion/jobs/{job_id}` | `CurrentUser` | Resources → Documents → Detail | Service Only (`ingestion.service.ts`) |
| `GET` | `/api/v1/ingestion/documents/{document_id}/stages` | `CurrentUser` | Resources → Documents → Detail | Service Only (`ingestion.service.ts`) |
| `GET` | `/api/v1/ingestion/jobs/{job_id}/stages` | `CurrentUser` | Resources → Documents → Detail | Wired (`DocumentDetailsPanel.tsx`) |
| `POST` | `/api/v1/ingestion/jobs/{job_id}/retry` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Documents → Detail | Wired (`DocumentDetailsPanel.tsx`) |
| `POST` | `/api/v1/ingestion/jobs/{job_id}/cancel` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Documents → Detail | Wired (`DocumentDetailsPanel.tsx`) |
| `POST` | `/api/v1/ingestion/documents/{document_id}/reprocess` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Documents → Detail | Wired (`DocumentDetailsPanel.tsx`) |
| `POST` | `/api/v1/ingestion/documents/{document_id}/extract` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Documents → Detail | Wired (`DocumentDetailsPanel.tsx`) |
| `GET` | `/api/v1/ingestion/documents/{document_id}/extraction` | `CurrentUser` | Resources → Documents → Detail | Wired (`DocumentDetailsPanel.tsx`) |
| `GET` | `/api/v1/ingestion/documents/{document_id}/extraction/history` | `CurrentUser` | Resources → Documents → Detail (Versions) | Broken (service types array instead of `ExtractionResultList`) |
| `GET` | `/api/v1/ingestion/documents/{document_id}/extraction/compare` | `CurrentUser` | Resources → Documents → Detail (Versions) | Service Only (`ingestion.service.ts`) |
| `GET` | `/api/v1/ingestion/documents/{document_id}/materials` | `CurrentUser` | Resources → Documents → Detail | Wired (`DocumentDetailsPanel.tsx`) |
| `GET` | `/api/v1/ingestion/documents/{document_id}/properties` | `CurrentUser` | Resources → Documents → Detail | Wired (`DocumentDetailsPanel.tsx`) |
| `GET` | `/api/v1/ingestion/documents/{document_id}/evidence/{evidence_id}` | `CurrentUser` | Resources → Documents / Properties (Evidence drawer) | Broken (`getEvidence` omits `{document_id}` in URL) |
| `GET` | `/api/v1/ingestion/documents/{document_id}/quality-findings` | `CurrentUser` | Resources → Documents → Detail | Wired (`DocumentDetailsPanel.tsx`) |

### 3. Material Intelligence: Concepts, Profiles, Properties & Observations (21 Operations)

| Method | Path | Required Role | Target Screen | Current UI State |
|---|---|---|---|---|
| `GET` | `/api/v1/material-intelligence/material-concepts` | `CurrentUser` | Resources → Materials | Service Only (`MaterialProfileExplorer.tsx` orphaned) |
| `POST` | `/api/v1/material-intelligence/material-concepts` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Materials | Service Only (`MaterialProfileExplorer.tsx` orphaned) |
| `GET` | `/api/v1/material-intelligence/property-definitions` | `CurrentUser` | Resources → Properties | Service Only (`ScientificPropertyViewer.tsx` orphaned) |
| `POST` | `/api/v1/material-intelligence/property-definitions` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Properties | Service Only (`ScientificPropertyViewer.tsx` orphaned) |
| `GET` | `/api/v1/material-intelligence/profiles` | `CurrentUser` | Resources → Materials, Overview | Partial (`MaterialLibraryPage.tsx` flat table only) |
| `POST` | `/api/v1/material-intelligence/profiles` | `ADMIN \| ANALYST \| OPERATOR` (`ADMIN` for global) | Resources → Materials | Service Only (`MaterialProfileExplorer.tsx` orphaned) |
| `GET` | `/api/v1/material-intelligence/profiles/{profile_id}` | `CurrentUser` | Resources → Materials → Profile Detail | Service Only |
| `PATCH` | `/api/v1/material-intelligence/profiles/{profile_id}` | `ADMIN \| ANALYST \| OPERATOR` (`ADMIN` for global) | Resources → Materials → Profile Detail | Service Only |
| `GET` | `/api/v1/material-intelligence/profiles/{profile_id}/completeness` | `CurrentUser` | Resources → Materials → Profile Detail | Service Only |
| `GET` | `/api/v1/material-intelligence/profiles/{profile_id}/statistics` | `CurrentUser` | Resources → Properties | Service Only (`VariabilityAnalysis.tsx` orphaned) |
| `GET` | `/api/v1/material-intelligence/profiles/{profile_id}/observations` | `CurrentUser` | Resources → Properties & Profile Detail | Broken (`PropertyLibraryPage` row click missing) |
| `POST` | `/api/v1/material-intelligence/profiles/{profile_id}/observations` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Properties | Service Only (`ScientificPropertyViewer.tsx` orphaned) |
| `GET` | `/api/v1/material-intelligence/observations/{observation_id}` | `CurrentUser` | Resources → Properties (Observation drawer) | Service Only |
| `POST` | `/api/v1/material-intelligence/observations/compare` | `CurrentUser` | Resources → Properties (Compare) | Service Only (`ComparabilityView.tsx` orphaned) |
| `POST` | `/api/v1/material-intelligence/observations/{observation_id}/validate` | `CurrentUser` | Resources → Properties (Observation drawer) | Service Only |
| `POST` | `/api/v1/material-intelligence/observations/{observation_id}/review` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Properties (Observation drawer) | Service Only (`ObservationReviewWorkflow.tsx` orphaned) |
| `PATCH` | `/api/v1/material-intelligence/observations/{observation_id}/review` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Properties (Observation drawer) | Unwired (`POST` used in service) |
| `POST` | `/api/v1/material-intelligence/observations/{observation_id}/supersede` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Properties (Observation drawer) | Service Only |
| `GET` | `/api/v1/material-intelligence/observations/{observation_id}/versions` | `CurrentUser` | Resources → Properties (Observation drawer) | Service Only |
| `POST` | `/api/v1/material-intelligence/observations/{observation_id}/conditions` | `ADMIN \| ANALYST \| OPERATOR` | Resources → Properties (Observation drawer) | Unwired |
| `GET` | `/api/v1/material-intelligence/observations/{observation_id}/conditions` | `CurrentUser` | Resources → Properties (Observation drawer) | Unwired |

### 4. Application Registry & Suitability Assessments (15 Operations)

| Method | Path | Required Role | Target Screen | Current UI State |
|---|---|---|---|---|
| `GET` | `/api/v1/material-intelligence/applications` | `CurrentUser` | Assessments → Applications | Wired (`ApplicationsPage.tsx`, `NewAssessmentPage.tsx`) |
| `POST` | `/api/v1/material-intelligence/applications` | `ADMIN \| ANALYST \| OPERATOR` | Assessments → Applications | Service Only (`api.service.ts`) |
| `GET` | `/api/v1/material-intelligence/applications/{application_id}` | `CurrentUser` | Assessments → Applications | Service Only (`api.service.ts`) |
| `PATCH` | `/api/v1/material-intelligence/applications/{application_id}` | `ADMIN \| ANALYST \| OPERATOR` | Assessments → Applications | Service Only (`api.service.ts`) |
| `DELETE` | `/api/v1/material-intelligence/applications/{application_id}` | `ADMIN \| ANALYST \| OPERATOR` | Assessments → Applications | Service Only (`api.service.ts`) |
| `GET` | `/api/v1/material-intelligence/applications/{application_id}/requirements` | `CurrentUser` | Assessments → Applications & New | Service Only (`api.service.ts`) |
| `POST` | `/api/v1/material-intelligence/applications/{application_id}/requirements` | `ADMIN \| ANALYST \| OPERATOR` | Assessments → Applications | Service Only (`api.service.ts`) |
| `GET` | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}` | `CurrentUser` | Assessments → Applications | Service Only (`api.service.ts`) |
| `PATCH` | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}` | `ADMIN \| ANALYST \| OPERATOR` | Assessments → Applications | Service Only (`api.service.ts`) |
| `DELETE` | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}` | `ADMIN \| ANALYST \| OPERATOR` | Assessments → Applications | Service Only (`api.service.ts`) |
| `POST` | `/api/v1/material-intelligence/suitability/evaluate` | `CurrentUser` *(backend gap: no write role check)* | Assessments → New | Wired (`NewAssessmentPage.tsx`) |
| `GET` | `/api/v1/material-intelligence/suitability` | `CurrentUser` | Assessments → Assessments (History) | Wired (`AssessmentHistoryPage.tsx`) |
| `GET` | `/api/v1/material-intelligence/suitability/{assessment_id}` | `CurrentUser` | Assessments → Assessments → Detail | Service Only (`api.service.ts`) |
| `PATCH` | `/api/v1/material-intelligence/suitability/{assessment_id}/status` | `CurrentUser` *(backend security gap: open to `VIEWER`)* | Assessments → Assessments → Detail | Service Only (`api.service.ts`) |
| `GET` | `/api/v1/material-intelligence/suitability/{assessment_id}/requirements` | `CurrentUser` | Assessments → Assessments → Detail & Compare | Service Only (`api.service.ts`) |

### 5. Reports (5 Operations)

| Method | Path | Required Role | Target Screen | Current UI State |
|---|---|---|---|---|
| `POST` | `/api/v1/reports` | `CurrentUser` *(backend gap: no write role check)* | Assessments → Reports & New | Wired (`NewAssessmentPage.tsx`) |
| `GET` | `/api/v1/reports` | `CurrentUser` | Assessments → Reports | Wired (`AssessmentReportsPage.tsx`) |
| `GET` | `/api/v1/reports/{report_id}` | `CurrentUser` | Assessments → Reports (Detail drawer) | Service Only (`reports/api.service.ts`) |
| `PATCH` | `/api/v1/reports/{report_id}` | `CurrentUser` *(backend gap: no write role check)* | Assessments → Reports (Detail drawer) | Service Only (`reports/api.service.ts`) |
| `GET` | `/api/v1/reports/{report_id}/download` | `CurrentUser` | Assessments → Reports | Service Only (missing download button in `AssessmentReportsPage.tsx`) |

### 6. Standards Intelligence (17 Operations)

| Method | Path | Required Role | Target Screen | Current UI State |
|---|---|---|---|---|
| `GET` | `/api/v1/standards` | `CurrentUser` | Standards → Library & Review | Wired (`StandardsLibraryPage.tsx`, `StandardsReviewQueuePage.tsx`) |
| `POST` | `/api/v1/standards` | `ADMIN \| ANALYST \| OPERATOR` | Standards → Library (Create drawer / `/standards/new`) | Wired (`StandardsCreatePage.tsx`) |
| `GET` | `/api/v1/standards/{standard_id}` | `CurrentUser` | Standards → Detail | Wired (`StandardDetailPage.tsx`) |
| `PATCH` | `/api/v1/standards/{standard_id}` | `ADMIN \| ANALYST \| OPERATOR` | Standards → Detail | Service Only (`standards/api.service.ts`) |
| `DELETE` | `/api/v1/standards/{standard_id}` | `ADMIN \| ANALYST \| OPERATOR` | Standards → Detail | Service Only (`standards/api.service.ts`) |
| `POST` | `/api/v1/standards/{standard_id}/review` | `ADMIN \| ANALYST` | Standards → Review & Detail | Service Only (`standards/api.service.ts`) |
| `GET` | `/api/v1/standards/{standard_id}/editions` | `CurrentUser` | Standards → Detail | Wired (`StandardDetailPage.tsx`) |
| `POST` | `/api/v1/standards/{standard_id}/editions` | `ADMIN \| ANALYST \| OPERATOR` | Standards → Detail | Service Only (`standards/api.service.ts`) |
| `GET` | `/api/v1/standards/{standard_id}/editions/{edition_id}` | `CurrentUser` | Standards → Detail | Service Only (`standards/api.service.ts`) |
| `PATCH` | `/api/v1/standards/{standard_id}/editions/{edition_id}` | `ADMIN \| ANALYST \| OPERATOR` | Standards → Detail | Service Only (`standards/api.service.ts`) |
| `POST` | `/api/v1/standards/{standard_id}/editions/{edition_id}/review` | `ADMIN \| ANALYST` | Standards → Review & Detail | Service Only (`standards/api.service.ts`) |
| `GET` | `/api/v1/standards/{standard_id}/editions/{edition_id}/clauses` | `CurrentUser` | Standards → Detail | Wired (`StandardDetailPage.tsx`) |
| `POST` | `/api/v1/standards/{standard_id}/editions/{edition_id}/clauses` | `ADMIN \| ANALYST \| OPERATOR` | Standards → Detail | Service Only (`standards/api.service.ts`) |
| `GET` | `/api/v1/standards/clauses/{clause_id}` | `CurrentUser` | Standards → Detail / Assessments | Unwired |
| `PATCH` | `/api/v1/standards/{standard_id}/editions/{edition_id}/clauses/{clause_id}` | `ADMIN \| ANALYST \| OPERATOR` | Standards → Detail | Service Only (`standards/api.service.ts`) |
| `GET` | `/api/v1/standards/reference/governance-states` | Public | Standards → Filters / Review | Service Only (`standards/api.service.ts`) |
| `GET` | `/api/v1/standards/reference/verification-statuses` | Public | Standards → Filters / Review | Service Only (`standards/api.service.ts`) |

### 7. Knowledge Graph & Industrial Network (36 Operations)

| Method | Path | Required Role | Target Screen | Current UI State |
|---|---|---|---|---|
| `GET` | `/api/v1/knowledge-graph/nodes` | `CurrentUser` | Network → Graph | Service Only (`KnowledgeGraphExplorer.tsx` never loads nodes on mount!) |
| `POST` | `/api/v1/knowledge-graph/nodes` | `ADMIN \| ANALYST \| OPERATOR` | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/nodes/{node_id}` | `CurrentUser` | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |
| `PATCH` | `/api/v1/knowledge-graph/nodes/{node_id}` | `ADMIN \| ANALYST \| OPERATOR` | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/nodes/{node_id}/connections` | `CurrentUser` | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/nodes/{node_id}/evidence` | `CurrentUser` | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/relationships` | `CurrentUser` | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |
| `POST` | `/api/v1/knowledge-graph/relationships` | `ADMIN \| ANALYST \| OPERATOR` | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/relationships/{relationship_id}` | `CurrentUser` | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |
| `PATCH` | `/api/v1/knowledge-graph/relationships/{relationship_id}` | `ADMIN \| ANALYST \| OPERATOR` | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |
| `POST` | `/api/v1/knowledge-graph/relationships/{relationship_id}/verify` | `ADMIN \| ANALYST` | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |
| `POST` | `/api/v1/knowledge-graph/relationships/{relationship_id}/reject` | `ADMIN \| ANALYST` | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |
| `POST` | `/api/v1/knowledge-graph/traverse` | `CurrentUser` | Network → Graph | Wired (`KnowledgeGraphExplorer.tsx`) |
| `GET` | `/api/v1/knowledge-graph/facilities` | `CurrentUser` | Network → Facilities | Wired (`FacilitiesPage.tsx`) |
| `POST` | `/api/v1/knowledge-graph/facilities` | `ADMIN \| ANALYST \| OPERATOR` | Network → Facilities | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/facilities/{facility_id}` | `CurrentUser` | Network → Facilities → Detail | Wired (`FacilityDetailPage.tsx`) |
| `GET` | `/api/v1/knowledge-graph/facilities/{facility_id}/graph` | `CurrentUser` | Network → Facilities → Detail | Wired (`FacilityDetailPage.tsx`) |
| `GET` | `/api/v1/knowledge-graph/processes` | `CurrentUser` | Network → Processes | Wired (`ProcessesPage.tsx`) |
| `POST` | `/api/v1/knowledge-graph/processes` | `ADMIN \| ANALYST \| OPERATOR` | Network → Processes | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/processes/{process_id}` | `CurrentUser` | Network → Processes → Detail | Wired (`ProcessDetailPage.tsx`) |
| `PATCH` | `/api/v1/knowledge-graph/processes/{process_id}` | `ADMIN \| ANALYST \| OPERATOR` | Network → Processes → Detail | Unwired |
| `GET` | `/api/v1/knowledge-graph/processes/{process_id}/inputs-outputs` | `CurrentUser` | Network → Processes → Detail | Wired (`ProcessDetailPage.tsx`) |
| `GET` | `/api/v1/knowledge-graph/resource-flows` | `CurrentUser` | Network → Flows | Wired (`ResourceFlowsPage.tsx`) |
| `POST` | `/api/v1/knowledge-graph/resource-flows` | `ADMIN \| ANALYST \| OPERATOR` | Network → Flows | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/resource-flows/{flow_id}` | `CurrentUser` | Network → Flows | Service Only (`knowledge-graph/api.service.ts`) |
| `PATCH` | `/api/v1/knowledge-graph/resource-flows/{flow_id}` | `ADMIN \| ANALYST \| OPERATOR` | Network → Flows | Unwired |
| `GET` | `/api/v1/knowledge-graph/pathways` | `CurrentUser` | Network → Pathways | Service Only (`knowledge-graph/api.service.ts`) |
| `POST` | `/api/v1/knowledge-graph/pathways` | `ADMIN \| ANALYST \| OPERATOR` | Network → Pathways | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/pathways/{pathway_id}` | `CurrentUser` | Network → Pathways | Service Only (`knowledge-graph/api.service.ts`) |
| `PATCH` | `/api/v1/knowledge-graph/pathways/{pathway_id}` | `ADMIN \| ANALYST \| OPERATOR` | Network → Pathways | Unwired |
| `POST` | `/api/v1/knowledge-graph/pathways/{pathway_id}/review` | `ADMIN \| ANALYST` | Network → Pathways | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/reference/node-types` | Public | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/reference/relationship-types` | Public | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/reference/flow-types` | Public | Network → Flows | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/reference/pathway-statuses` | Public | Network → Pathways | Service Only (`knowledge-graph/api.service.ts`) |
| `GET` | `/api/v1/knowledge-graph/reference/relationship-statuses` | Public | Network → Graph | Service Only (`knowledge-graph/api.service.ts`) |

---

## Summary of Backend Gaps (Do Not Fake in Frontend)
1. **No user management endpoints:** No org member list, invitations, or role assignment (`GET /users/me` and `PATCH /users/me` only).
2. **No password reset / MFA / email verification endpoints.**
3. **No global search or notifications endpoints.**
4. **No candidate material resolution endpoint** (extracted materials are read-only; no aliases endpoint).
5. **No CSV report export or report delete endpoint.**
6. **No `total` count wrapper on `GET /material-intelligence/suitability` or `GET /knowledge-graph/facilities`** (both return arrays capped by `limit`).
7. **No edit/delete endpoints** for `Facility`, `MaterialConcept`, `PropertyDefinition`, `StandardEdition` delete, or `StandardClause` delete.
