# CIRCUIT Frontend-to-Backend Connection Matrix

**Purpose:** For every frontend route/component/control, record the backend endpoint it calls and whether the connection is working.  
**Source of truth:** `frontend/src/` (components, pages, services, hooks, stores) and `backend/app/api/v1/endpoints/`.  
**Connection status:** CONNECTED | PARTIALLY CONNECTED | NOT CONNECTED | NOT APPLICABLE (placeholder/deferred)

---

## Authentication

| Frontend route/component | Control/action | Frontend service call | Backend endpoint | Status | Notes |
|---|---|---|---|---|---|
| /register (RegisterPage) | Create organisation account | authService.register | POST /auth/register | CONNECTED | Registration creates org + ADMIN user; navigates to /login?registered=1 |
| /login (LoginPage) | Sign in | authService.login | POST /auth/login | CONNECTED | Sets session from TokenResponse; field errors on validation |
| /login (LoginPage) | Session restore redirect | useAuthStore status | — | CONNECTED | Redirects to / when authenticated |
| / (ProtectedRoute + AuthBootstrap) | Session restoration at startup | authService.refreshSession | POST /auth/refresh | CONNECTED | HttpOnly refresh cookie; single-flight refresh |
| /settings (SettingsPage) | Read profile/org | userService / organisationService | GET /users/me, GET /organisations/me | CONNECTED | Reads from store + API |
| /settings (SettingsPage) | Update profile | userService.updateMyProfile | PATCH /users/me | CONNECTED | Zod validation, server field errors |
| /settings (SettingsPage) | Update organisation | organisationService.updateMyOrganisation | PATCH /organisations/me | CONNECTED | Admin-gated in UI; backend enforces ADMIN |
| /settings (SettingsPage) | Sign out | authService.logout | POST /auth/logout | CONNECTED | Clears cookie + store, navigates to /login |
| API client (api.ts) | 401 auto-refresh | refreshClient.post | POST /auth/refresh | CONNECTED | Single-flight retry; prevents token-rotation races |
| API client (api.ts) | Auth header | useAuthStore accessToken | Authorization: Bearer | CONNECTED | withCredentials: true for cookie |

---

## Document Management (Resource Discovery)

| Frontend route/component | Control/action | Frontend service call | Backend endpoint | Status | Notes |
|---|---|---|---|---|---|
| /resources (ResourcesPage) | List documents | ingestionService.listDocuments | GET /ingestion/documents | CONNECTED | Paginated, search, filter, sort; staleTime 0 |
| /resources (DocumentUploadZone) | Upload document | ingestionService.uploadDocument | POST /ingestion/documents | CONNECTED | FormData, progress events, duplicate handling |
| /resources (DocumentLibrary) | Download | ingestionService.downloadDocument | GET /ingestion/documents/{id}/download | CONNECTED | Blob download, filename handling |
| /resources (DocumentLibrary) | Archive | ingestionService.archiveDocument | POST /ingestion/documents/{id}/archive | CONNECTED | Refetches list after |
| /resources (DocumentLibrary) | Delete | ingestionService.deleteDocument | DELETE /ingestion/documents/{id} | CONNECTED | Confirm dialog, refetches |
| /resources (DocumentDetailsPanel) | Open document details | ingestionService.getDocument | GET /ingestion/documents/{id} | CONNECTED | Via selected document |
| /resources (DocumentDetailsPanel) | Processing jobs | ingestionService.listDocumentJobs | GET /ingestion/documents/{id}/jobs | CONNECTED | Polled every 2s until terminal |
| /resources (ProcessingEventTimeline) | Processing events | ingestionService.listDocumentEvents | GET /ingestion/documents/{id}/events | CONNECTED | Chronological events |
| /resources (DocumentDetailsPanel) | Extraction | ingestionService.getExtraction | GET /ingestion/documents/{id}/extraction | CONNECTED | Latest extraction result |
| /resources (DocumentDetailsPanel) | Materials | ingestionService.getMaterials | GET /ingestion/documents/{id}/materials | CONNECTED | Material candidates |
| /resources (DocumentDetailsPanel) | Properties | ingestionService.getProperties | GET /ingestion/documents/{id}/properties | CONNECTED | Extracted properties |
| /resources (DocumentDetailsPanel) | Evidence | ingestionService.getEvidence | GET /ingestion/documents/{id}/evidence/{id} | CONNECTED | Evidence record |
| /resources (DocumentDetailsPanel) | Stages | ingestionService.getDocumentStages | GET /ingestion/documents/{id}/stages | CONNECTED | Job stages |
| /resources (DocumentDetailsPanel) | Quality findings | ingestionService.getQualityFindings | GET /ingestion/documents/{id}/quality-findings | CONNECTED | Quality findings |
| /resources (DocumentDetailsPanel) | Extraction history | ingestionService.getExtractionHistory | GET /ingestion/documents/{id}/extraction/history | CONNECTED | Versioned history |
| /resources (DocumentDetailsPanel) | Compare versions | ingestionService.compareExtractionVersions | GET /ingestion/documents/{id}/extraction/compare | CONNECTED | from/to version query |
| /resources (DocumentDetailsPanel) | Retry job | ingestionService.retryJob | POST /ingestion/jobs/{id}/retry | CONNECTED | |
| /resources (DocumentDetailsPanel) | Cancel job | ingestionService.cancelJob | POST /ingestion/jobs/{id}/cancel | CONNECTED | |
| /resources (DocumentDetailsPanel) | Reprocess | ingestionService.reprocessDocument | POST /ingestion/documents/{id}/reprocess | CONNECTED | |
| /resources (JobStatusBadge) | Status display | — | — | CONNECTED | Derived from document.processing_status |

**Unused backend endpoints (no frontend caller):** GET /ingestion/jobs (list all jobs), GET /ingestion/jobs/{id} (single job). These are documented backend capabilities; intended for a jobs overview that does not exist yet.

---

## Material Intelligence

| Frontend route/component | Control/action | Frontend service call | Backend endpoint | Status | Notes |
|---|---|---|---|---|---|
| /material-intelligence (MaterialIntelligencePage) | List profiles | materialIntelligenceService.listProfiles | GET /material-intelligence/profiles | CONNECTED | Paginated, filters |
| /material-intelligence (MaterialProfileExplorer) | Select profile | — | — | CONNECTED | Calls getProfile via query |
| /material-intelligence | Get profile | materialIntelligenceService.getProfile | GET /profiles/{id} | CONNECTED | Observation count |
| /material-intelligence | Create profile | materialIntelligenceService.createProfile | POST /profiles | CONNECTED | Not exposed as a visible form in current UI |
| /material-intelligence | Update profile | materialIntelligenceService.updateProfile | PATCH /profiles/{id} | CONNECTED | Not exposed as a visible form in current UI |
| /material-intelligence | Profile statistics | materialIntelligenceService.getStatistics | GET /profiles/{id}/statistics | CONNECTED | Via VariabilityAnalysis |
| /material-intelligence | Profile completeness | materialIntelligenceService.getCompleteness | GET /profiles/{id}/completeness | CONNECTED | Via VariabilityAnalysis |
| /material-intelligence | List observations | materialIntelligenceService.listObservations | GET /profiles/{id}/observations | CONNECTED | Status filter |
| /material-intelligence | Create observation | materialIntelligenceService.createObservation | POST /profiles/{id}/observations | CONNECTED | Not exposed as a visible form in current UI |
| /material-intelligence | Get observation | materialIntelligenceService.getObservation | GET /observations/{id} | CONNECTED | With validation + conditions |
| /material-intelligence | Review observation | materialIntelligenceService.reviewObservation | POST /observations/{id}/review | CONNECTED | Via ObservationReviewWorkflow |
| /material-intelligence | Supersede observation | materialIntelligenceService.supersedeObservation | POST /observations/{id}/supersede | CONNECTED | Not exposed as a visible form in current UI |
| /material-intelligence | Observation versions | materialIntelligenceService.getObservationVersions | GET /observations/{id}/versions | CONNECTED | Not exposed as a visible form in current UI |
| /material-intelligence | Create measurement condition | materialIntelligenceService.createMeasurementCondition | POST /observations/{id}/conditions | CONNECTED | Not exposed as a visible form in current UI |
| /material-intelligence | Get measurement condition | materialIntelligenceService.getMeasurementCondition | GET /observations/{id}/conditions | CONNECTED | |
| /material-intelligence | Compare observations | materialIntelligenceService.compareObservations | POST /observations/compare | CONNECTED | Via ComparabilityView |
| /material-intelligence | Validate observation | materialIntelligenceService.validateObservation | POST /observations/{id}/validate | CONNECTED | Not exposed as a visible form in current UI |
| /material-intelligence | List material concepts | materialIntelligenceService.listMaterialConcepts | GET /material-concepts | CONNECTED | Not exposed as a visible form in current UI |
| /material-intelligence | Create material concept | materialIntelligenceService.createMaterialConcept | POST /material-concepts | CONNECTED | Not exposed as a visible form in current UI |
| /material-intelligence | List property definitions | materialIntelligenceService.listPropertyDefinitions | GET /property-definitions | CONNECTED | Not exposed as a visible form in current UI |
| /material-intelligence | Create property definition | materialIntelligenceService.createPropertyDefinition | POST /property-definitions | CONNECTED | Not exposed as a visible form in current UI |

**Note:** The material-intelligence backend is fully implemented and tested, but the UI only exposes: profile listing/selection, observation listing, review workflow, variability/completeness, comparability. Profile/observation/condition creation, concept/property-definition management are backend-only with no UI forms.

---

## Application Suitability

| Frontend route/component | Control/action | Frontend service call | Backend endpoint | Status | Notes |
|---|---|---|---|---|---|
| /application-suitability | List profiles | materialIntelligenceService.listProfiles | GET /profiles | CONNECTED | Selector dropdown |
| /application-suitability | List applications | applicationSuitabilityService.listApplications | GET /applications | CONNECTED | Selector dropdown |
| /application-suitability | Run assessment | applicationSuitabilityService.evaluateSuitability | POST /suitability/evaluate | CONNECTED | Single application; loading state; error caught |
| /application-suitability | List assessments | applicationSuitabilityService.listSuitabilityAssessments | GET /suitability | CONNECTED | Not wired to UI list |
| /application-suitability | Get assessment | applicationSuitabilityService.getSuitabilityAssessment | GET /suitability/{id} | CONNECTED | Not wired to UI list |
| /application-suitability | List requirement assessments | applicationSuitabilityService.listRequirementAssessments | GET /suitability/{id}/requirements | CONNECTED | Returned inline from evaluate |
| /application-suitability | Re-evaluate | applicationSuitabilityService.evaluateSuitability | POST /suitability/evaluate | CONNECTED | Re-run button |
| /application-suitability | Update assessment status | applicationSuitabilityService.updateSuitabilityStatus | PATCH /suitability/{id}/status | CONNECTED | Not exposed in UI |
| /application-suitability | CRUD applications | applicationSuitabilityService.* | GET/POST/PATCH/DELETE /applications | CONNECTED | Not exposed in UI (list only) |
| /application-suitability | CRUD requirements | applicationSuitabilityService.* | GET/POST/PATCH/DELETE /applications/{id}/requirements | CONNECTED | Not exposed in UI |

**Gap:** No multi-application comparison view. Backend assesses one application per call; frontend calls it once per selection.

---

## Knowledge Graph

| Frontend route/component | Control/action | Frontend service call | Backend endpoint | Status | Notes |
|---|---|---|---|---|---|
| /knowledge-graph (KnowledgeGraphExplorer) | Load reference types | knowledgeGraphService.nodeTypes/relationshipTypes/flowTypes | GET /knowledge-graph/reference/* | CONNECTED | On mount |
| /knowledge-graph (KnowledgeGraphExplorer) | Traverse graph | knowledgeGraphService.traverse | POST /knowledge-graph/traverse | CONNECTED | On node select; max_depth 2 |
| /knowledge-graph (KnowledgeGraphExplorer) | Node list | — | GET /knowledge-graph/nodes | NOT CONNECTED | `nodes` state initialised to `[]` and never populated; listNodes never called |
| /knowledge-graph (KnowledgeGraphExplorer) | Node filters | (state only) | GET /knowledge-graph/nodes | PARTIALLY CONNECTED | Filter state exists but never sent to backend |
| /knowledge-graph (KnowledgeGraphExplorer) | Node detail (RightPanel) | knowledgeGraphService.getNode | GET /knowledge-graph/nodes/{id} | CONNECTED | Via selected node after traversal |
| /knowledge-graph (KnowledgeGraphExplorer) | Node connections | knowledgeGraphService.getNodeConnections | GET /nodes/{id}/connections | CONNECTED | Part of traversal |
| /knowledge-graph (KnowledgeGraphExplorer) | Node evidence | knowledgeGraphService.getNodeEvidence | GET /nodes/{id}/evidence | CONNECTED | Not wired to a visible control |
| /knowledge-graph (KnowledgeGraphExplorer) | Facility graph | knowledgeGraphService.getFacilityGraph | GET /facilities/{id}/graph | CONNECTED | Not wired to a visible entry point |
| /knowledge-graph | CRUD nodes | knowledgeGraphService.createNode | POST /knowledge-graph/nodes | CONNECTED | No UI form |
| /knowledge-graph | CRUD relationships | knowledgeGraphService.create/update/verify/rejectRelationship | POST/PATCH/POST /relationships | CONNECTED | No UI form/buttons |
| /knowledge-graph | CRUD facilities | knowledgeGraphService.create/get/listFacility | POST/GET /facilities | CONNECTED | No UI |
| /knowledge-graph | CRUD processes | knowledgeGraphService.create/get/list/updateProcess | POST/GET/PATCH /processes | CONNECTED | No UI |
| /knowledge-graph | Process inputs/outputs | knowledgeGraphService.getProcessInputsOutputs | GET /processes/{id}/inputs-outputs | CONNECTED | No UI |
| /knowledge-graph | CRUD resource flows | knowledgeGraphService.create/get/list/updateResourceFlow | POST/GET/PATCH /resource-flows | CONNECTED | No UI |
| /knowledge-graph | CRUD pathways | knowledgeGraphService.create/get/list/update/reviewPathway | POST/GET/PATCH/POST /pathways | CONNECTED | No UI |

**Gap:** Knowledge Graph Explorer is backend-complete but frontend-shell: it never lists nodes, so the graph starts empty and the user cannot create/review nodes, relationships, facilities, processes, flows or pathways from the UI.

---

## Reports

| Frontend route/component | Control/action | Frontend service call | Backend endpoint | Status | Notes |
|---|---|---|---|---|---|
| /reports (ReportsPage) | — | none | none | NOT CONNECTED | ModulePlaceholder; no report service, no report endpoints exist |

**Gap:** Entire reporting module missing from frontend and backend.

---

## Standards

| Frontend route/component | Control/action | Frontend service call | Backend endpoint | Status | Notes |
|---|---|---|---|---|---|
| (none) | — | none | none | NOT CONNECTED | No standards module exists anywhere in the codebase |

**Gap:** Entire standards intelligence module missing (Phase 5).

---

## Overview / Dashboard

| Frontend route/component | Control/action | Frontend service call | Backend endpoint | Status | Notes |
|---|---|---|---|---|---|
| / (OverviewPage) | Organisation info | useMyOrganisation | GET /organisations/me | CONNECTED | Plus authStore user |
| / (OverviewPage) | Metrics | — | — | NOT CONNECTED | METRICS array is hardcoded with empty states; no real metrics from documents/jobs/profiles/assessments |
| / (OverviewPage) | Recent activity / workflow / quick actions | — | — | PARTIALLY CONNECTED | Static components; no live data |

---

## Settings

Covered under Authentication (organisation + profile) — CONNECTED.

---

## Connection summary

| Area | Backend endpoints | Frontend callers | Connected | Partially | Not connected |
|---|---|---|---|---|---|
| Auth | 7 | 7 | 7 | 0 | 0 |
| Documents | 23 | 21 | 21 | 0 | 2 (list jobs, get job — no UI) |
| Material intelligence | 20 | ~12 | ~8 | ~4 | ~8 (backend-only) |
| Application suitability | 15 | 5 | 5 | 0 | 10 (backend-only) + comparison |
| Knowledge graph | 36 | ~6 | ~5 | 2 | ~29 (no UI forms) |
| Reports | 0 | 0 | 0 | 0 | 0 (module missing) |
| Standards | 0 | 0 | 0 | 0 | 0 (module missing) |
| Dashboard | — | — | 1 | 0 | metrics not connected |

**Conclusion:** The backend is substantially complete and the frontend services exist for nearly all endpoints. The main connection gaps are: (1) Reporting and Standards modules do not exist at all; (2) Knowledge Graph Explorer does not list nodes or expose create/review UI; (3) Material-intelligence and suitability backend CRUD operations lack UI forms; (4) Dashboard metrics are not connected to real data; (5) No multi-application comparison view.
