# CIRCUIT — API / FRONTEND CONNECTION MATRIX (Phase 0 Audit)

**Date:** 2026-12-27  
**Purpose:** Map every backend endpoint to its frontend consumer (service method + page/component), and classify the connection state.

**Classification scale:**
- **COMPLETE** — Endpoint implemented, frontend service method exists, page/UI consumes it.
- **PARTIALLY_CONNECTED** — Endpoint and service exist, but UI consumption is partial or indirect.
- **BACKEND_ONLY** — Endpoint implemented; no frontend service method or page.
- **FRONTEND_ONLY** — Frontend page/service exists; no backend endpoint.
- **NOT_IMPLEMENTED** — Neither side exists.
- **NEEDS_VERIFICATION** — Exists but unverified against running server.

---

## 1. Authentication

| Backend Endpoint | Frontend Service Method | Frontend Page/Component | Classification | Notes |
|---|---|---|---|---|
| `POST /api/v1/auth/register` | `authService.register()` | `RegisterPage.tsx` | COMPLETE | |
| `POST /api/v1/auth/login` | `authService.login()` | `LoginPage.tsx` | COMPLETE | Sets refresh cookie |
| `POST /api/v1/auth/refresh` | `authService.refreshSession()` (via Axios interceptor) | All authenticated requests | COMPLETE | Single-flight, cookie-based |
| `POST /api/v1/auth/logout` | `authService.logout()` | `AuthBootstrap`, header sign-out | COMPLETE | Clears cookie |
| `GET /api/v1/auth/me` | `authService.me()` | `useAuth`, `AuthBootstrap` | COMPLETE | Bearer header required |
| `GET /api/v1/users/me` | Not in service (profile read via auth/me) | N/A | BACKEND_ONLY | Duplicate of /auth/me |
| `PATCH /api/v1/users/me` | `userService.updateMyProfile()` | `SettingsPage` | COMPLETE | |

---

## 2. Organisations

| Backend Endpoint | Frontend Service Method | Frontend Page/Component | Classification | Notes |
|---|---|---|---|---|
| `POST /api/v1/organisations` | Not exposed in frontend service | `OrganisationSettingsPage` (not wired) | PARTIALLY_CONNECTED | Backend complete; creation only via registration |
| `GET /api/v1/organisations/me` | `organisationService.getMyOrganisation()` | `OrganisationSettingsPage`, `useMyOrganisation` | COMPLETE | |
| `PATCH /api/v1/organisations/me` | `organisationService.updateMyOrganisation()` | `OrganisationSettingsPage`, `useUpdateOrganisation` | COMPLETE | |
| `GET /api/v1/organisations/{organisation_id}` | None | None | BACKEND_ONLY | Admin-only, cross-org returns 404 |

---

## 3. Audit Events

| Backend Endpoint | Frontend Service Method | Frontend Page/Component | Classification | Notes |
|---|---|---|---|---|
| `GET /api/v1/audit-events` | `auditService.listRecent()` | `AuditTrailPage`, `useAuditEvents` | COMPLETE | Limit 1-100 |

---

## 4. Health

| Backend Endpoint | Frontend Service Method | Frontend Page/Component | Classification | Notes |
|---|---|---|---|---|
| `GET /api/v1/health` | `healthService.getHealth()` | `SystemHealthPage`, `usePlatformHealth` | COMPLETE | |
| `GET /api/v1/health/ready` | `healthService.getReadiness()` | `SystemHealthPage`, `usePlatformHealth` | COMPLETE | 503 handled |

---

## 5. Document Ingestion

| Backend Endpoint | Frontend Service Method | Frontend Page/Component | Classification | Notes |
|---|---|---|---|---|
| `POST /api/v1/ingestion/documents` | `ingestionService.uploadDocument()` | `DocumentUploadZone.tsx` | COMPLETE | Multipart upload with progress |
| `GET /api/v1/ingestion/documents` | `ingestionService.listDocuments()` | `DocumentLibraryPage.tsx` | COMPLETE | Paginated, filtered |
| `GET /api/v1/ingestion/documents/{id}` | `ingestionService.getDocument()` | `DocumentDetailsPanel.tsx` | COMPLETE | |
| `GET /api/v1/ingestion/documents/{id}/download` | `ingestionService.downloadDocument()` | `createDownloadUrl()` | COMPLETE | Blob download |
| `POST /api/v1/ingestion/documents/{id}/archive` | `ingestionService.archiveDocument()` | Document library actions | COMPLETE | |
| `DELETE /api/v1/ingestion/documents/{id}` | `ingestionService.deleteDocument()` | Document library actions | COMPLETE | Soft-delete |
| `GET /api/v1/ingestion/documents/{id}/jobs` | `ingestionService.listDocumentJobs()` | Document details | COMPLETE | |
| `GET /api/v1/ingestion/documents/{id}/events` | `ingestionService.listDocumentEvents()` | `ProcessingEventTimeline.tsx` | COMPLETE | |
| `GET /api/v1/ingestion/jobs` | `ingestionService.listJobs()` | Document library | COMPLETE | |
| `GET /api/v1/ingestion/jobs/{id}` | `ingestionService.getJob()` | Document library | COMPLETE | |
| `POST /api/v1/ingestion/jobs/{id}/retry` | `ingestionService.retryJob()` | Job actions | COMPLETE | |
| `POST /api/v1/ingestion/jobs/{id}/cancel` | `ingestionService.cancelJob()` | Job actions | COMPLETE | |
| `POST /api/v1/ingestion/documents/{id}/reprocess` | `ingestionService.reprocessDocument()` | Document actions | COMPLETE | |
| `GET /api/v1/ingestion/documents/{id}/stages` | `ingestionService.getDocumentStages()` | Document details | COMPLETE | Resolves latest job |
| `GET /api/v1/ingestion/jobs/{id}/stages` | `ingestionService.getJobStages()` | Job details | COMPLETE | |
| `PATCH /api/v1/ingestion/documents/{id}` | `ingestionService.updateDocumentMetadata()` | `DocumentLibrary` | COMPLETE | Category, description, source reference |

---

## 6. Document Extraction

| Backend Endpoint | Frontend Service Method | Frontend Page/Component | Classification | Notes |
|---|---|---|---|---|
| `POST /api/v1/ingestion/documents/{id}/extract` | `ingestionService.startExtraction()` | Document actions | COMPLETE | |
| `GET /api/v1/ingestion/documents/{id}/extraction` | `ingestionService.getExtraction()` | Document details | COMPLETE | Latest result |
| `GET /api/v1/ingestion/documents/{id}/extraction/history` | `ingestionService.getExtractionHistory()` | Document details | COMPLETE | |
| `GET /api/v1/ingestion/documents/{id}/materials` | `ingestionService.getMaterials()` | Material library | COMPLETE | |
| `GET /api/v1/ingestion/documents/{id}/properties` | `ingestionService.getProperties()` | Property library | COMPLETE | |
| `GET /api/v1/ingestion/documents/{id}/evidence/{evidence_id}` | `ingestionService.getEvidence()` | Evidence library | COMPLETE | |
| `GET /api/v1/ingestion/documents/{id}/extraction/compare` | `ingestionService.compareExtractionVersions()` | Document details | COMPLETE | |
| `GET /api/v1/ingestion/documents/{id}/quality-findings` | `ingestionService.getQualityFindings()` | Document details | COMPLETE | |

---

## 7. Material Intelligence

| Backend Endpoint | Frontend Service Method | Frontend Page/Component | Classification | Notes |
|---|---|---|---|---|
| `GET /api/v1/material-intelligence/material-concepts` | `materialIntelligenceService.listMaterialConcepts()` | MaterialIntelligencePage | COMPLETE | |
| `POST /api/v1/material-intelligence/material-concepts` | `materialIntelligenceService.createMaterialConcept()` | MaterialIntelligencePage | COMPLETE | |
| `GET /api/v1/material-intelligence/property-definitions` | `materialIntelligenceService.listPropertyDefinitions()` | MaterialIntelligencePage | COMPLETE | |
| `POST /api/v1/material-intelligence/property-definitions` | `materialIntelligenceService.createPropertyDefinition()` | MaterialIntelligencePage | COMPLETE | |
| `POST /api/v1/material-intelligence/profiles` | `materialIntelligenceService.createProfile()` | MaterialIntelligencePage | COMPLETE | |
| `GET /api/v1/material-intelligence/profiles` | `materialIntelligenceService.listProfiles()` | `MaterialLibraryPage` | COMPLETE | |
| `GET /api/v1/material-intelligence/profiles/{id}` | `materialIntelligenceService.getProfile()` | MaterialIntelligencePage | COMPLETE | |
| `PATCH /api/v1/material-intelligence/profiles/{id}` | `materialIntelligenceService.updateProfile()` | MaterialIntelligencePage | COMPLETE | |
| `GET /api/v1/material-intelligence/profiles/{id}/statistics` | `materialIntelligenceService.getStatistics()` | `VariabilityAnalysis` | COMPLETE | |
| `GET /api/v1/material-intelligence/profiles/{id}/completeness` | `materialIntelligenceService.getCompleteness()` | MaterialIntelligencePage | COMPLETE | |
| `POST /api/v1/material-intelligence/profiles/{id}/observations` | `materialIntelligenceService.createObservation()` | MaterialIntelligencePage | COMPLETE | |
| `GET /api/v1/material-intelligence/profiles/{id}/observations` | `materialIntelligenceService.listObservations()` | `PropertyLibraryPage` | COMPLETE | |
| `GET /api/v1/material-intelligence/observations/{id}` | `materialIntelligenceService.getObservation()` | MaterialIntelligencePage | COMPLETE | |
| `POST /api/v1/material-intelligence/observations/{id}/validate` | None | None | BACKEND_ONLY | Frontend service method missing |
| `POST/PATCH /api/v1/material-intelligence/observations/{id}/review` | `materialIntelligenceService.reviewObservation()` | MaterialIntelligencePage | COMPLETE | |
| `POST /api/v1/material-intelligence/observations/{id}/supersede` | `materialIntelligenceService.supersedeObservation()` | MaterialIntelligencePage | COMPLETE | |
| `GET /api/v1/material-intelligence/observations/{id}/versions` | `materialIntelligenceService.getObservationVersions()` | MaterialIntelligencePage | COMPLETE | |
| `POST /api/v1/material-intelligence/observations/{id}/conditions` | None | None | BACKEND_ONLY | Frontend service method missing |
| `GET /api/v1/material-intelligence/observations/{id}/conditions` | None | None | BACKEND_ONLY | Frontend service method missing |
| `POST /api/v1/material-intelligence/observations/compare` | `materialIntelligenceService.compareObservations()` | `ComparabilityView` | COMPLETE | |

---

## 7b. Material Aliases

| Backend Endpoint | Frontend Service Method | Frontend Page/Component | Classification | Notes |
|---|---|---|---|---|
| `POST /api/v1/material-intelligence/aliases` | `materialIntelligenceService.createAlias()` | `MaterialAliasManager` | COMPLETE | Organisation-scoped |
| `GET /api/v1/material-intelligence/aliases` | `materialIntelligenceService.listAliases()` | `MaterialAliasManager` | COMPLETE | Search, filter by concept |
| `GET /api/v1/material-intelligence/aliases/{id}` | `materialIntelligenceService.getAlias()` | `MaterialAliasManager` | COMPLETE | |
| `PATCH /api/v1/material-intelligence/aliases/{id}` | `materialIntelligenceService.updateAlias()` | `MaterialAliasManager` | COMPLETE | |
| `DELETE /api/v1/material-intelligence/aliases/{id}` | `materialIntelligenceService.deleteAlias()` | `MaterialAliasManager` | COMPLETE | |
| `GET /api/v1/material-intelligence/aliases/concepts/{id}` | `materialIntelligenceService.listAliasesForConcept()` | `MaterialAliasManager` | COMPLETE | |
| `GET /api/v1/material-intelligence/observations/pending-review-count` | `materialIntelligenceService.pendingReviewCount()` | `OverviewPage` metric | COMPLETE | Dashboard metric |

---

## 8. Application Suitability

| Backend Endpoint | Frontend Service Method | Frontend Page/Component | Classification | Notes |
|---|---|---|---|---|
| `GET /api/v1/material-intelligence/applications` | `applicationSuitabilityService.listApplications()` | `ApplicationsPage` | COMPLETE | |
| `POST /api/v1/material-intelligence/applications` | `applicationSuitabilityService.createApplication()` | `NewAssessmentPage` | COMPLETE | |
| `GET /api/v1/material-intelligence/applications/{id}` | `applicationSuitabilityService.getApplication()` | `NewAssessmentPage` | COMPLETE | |
| `PATCH /api/v1/material-intelligence/applications/{id}` | `applicationSuitabilityService.updateApplication()` | `NewAssessmentPage` | COMPLETE | |
| `DELETE /api/v1/material-intelligence/applications/{id}` | `applicationSuitabilityService.deleteApplication()` | `NewAssessmentPage` | COMPLETE | |
| `GET /api/v1/material-intelligence/applications/{id}/requirements` | `applicationSuitabilityService.listRequirements()` | `NewAssessmentPage` | COMPLETE | |
| `POST /api/v1/material-intelligence/applications/{id}/requirements` | `applicationSuitabilityService.createRequirement()` | `NewAssessmentPage` | COMPLETE | |
| `GET /api/v1/material-intelligence/applications/{id}/requirements/{id}` | `applicationSuitabilityService.getRequirement()` | `NewAssessmentPage` | COMPLETE | |
| `PATCH /api/v1/material-intelligence/applications/{id}/requirements/{id}` | `applicationSuitabilityService.updateRequirement()` | `NewAssessmentPage` | COMPLETE | |
| `DELETE /api/v1/material-intelligence/applications/{id}/requirements/{id}` | `applicationSuitabilityService.deleteRequirement()` | `NewAssessmentPage` | COMPLETE | |
| `POST /api/v1/material-intelligence/suitability/evaluate` | `applicationSuitabilityService.evaluateSuitability()` | `NewAssessmentPage` | COMPLETE | |
| `GET /api/v1/material-intelligence/suitability` | `applicationSuitabilityService.listSuitabilityAssessments()` | `AssessmentHistoryPage` | COMPLETE | |
| `GET /api/v1/material-intelligence/suitability/{id}` | `applicationSuitabilityService.getSuitabilityAssessment()` | `AssessmentHistoryPage` | COMPLETE | |
| `PATCH /api/v1/material-intelligence/suitability/{id}/status` | `applicationSuitabilityService.updateSuitabilityStatus()` | `AssessmentHistoryPage` | COMPLETE | |
| `GET /api/v1/material-intelligence/suitability/{id}/requirements` | `applicationSuitabilityService.listRequirementAssessments()` | `AssessmentHistoryPage` | COMPLETE | |
| `POST /api/v1/material-intelligence/suitability/compare-multi` | `applicationSuitabilityService.compareMultiApplication()` | `MultiApplicationComparisonPage` | COMPLETE | One material vs multiple applications |
| `GET /api/v1/material-intelligence/applications/{id}/requirements/{req_id}/versions` | `applicationSuitabilityService.listRequirementVersions()` | `RequirementVersionsPage` | COMPLETE | |
| `POST /api/v1/material-intelligence/applications/{id}/requirements/{req_id}/versions` | `applicationSuitabilityService.createRequirementVersion()` | `RequirementVersionsPage` | COMPLETE | |

---

## 9. Reports

| Backend Endpoint | Frontend Service Method | Frontend Page/Component | Classification | Notes |
|---|---|---|---|---|
| `POST /api/v1/reports` | `reportsService.generateReport()` | `ReportsPage` | COMPLETE | |
| `GET /api/v1/reports` | `reportsService.listReports()` | `AssessmentReportsPage` | COMPLETE | |
| `GET /api/v1/reports/{id}` | `reportsService.getReport()` | `ReportsPage` | COMPLETE | |
| `PATCH /api/v1/reports/{id}` | `reportsService.updateReport()` | `ReportsPage` | COMPLETE | |
| `GET /api/v1/reports/{id}/download` | `reportsService.downloadReport()` | `ReportsPage` | COMPLETE | Blob download |
| `POST /api/v1/reports/snapshots` | `reportsService.createSnapshot()` | `AssessmentSnapshotsPage` | COMPLETE | Immutable snapshot |
| `GET /api/v1/reports/snapshots` | `reportsService.listSnapshots()` | `AssessmentSnapshotsPage` | COMPLETE | Filter by assessment |
| `GET /api/v1/reports/snapshots/{id}` | `reportsService.getSnapshot()` | `AssessmentSnapshotsPage` | COMPLETE | Full snapshot data |

---

## 10. Standards Intelligence

| Backend Endpoint | Frontend Service Method | Frontend Page/Component | Classification | Notes |
|---|---|---|---|---|
| `GET /api/v1/standards` | `standardsService.listStandards()` | `StandardsLibraryPage` | COMPLETE | |
| `POST /api/v1/standards` | `standardsService.createStandard()` | `StandardsCreatePage` | COMPLETE | |
| `GET /api/v1/standards/{id}` | `standardsService.getStandard()` | `StandardDetailPage` | COMPLETE | |
| `PATCH /api/v1/standards/{id}` | `standardsService.updateStandard()` | `StandardDetailPage` | COMPLETE | |
| `DELETE /api/v1/standards/{id}` | `standardsService.deleteStandard()` | `StandardDetailPage` | COMPLETE | |
| `POST /api/v1/standards/{id}/review` | `standardsService.reviewStandard()` | `StandardsReviewQueuePage` | COMPLETE | |
| `GET /api/v1/standards/{id}/editions` | `standardsService.listEditions()` | `StandardsEditionsPage` | COMPLETE | |
| `POST /api/v1/standards/{id}/editions` | `standardsService.createEdition()` | `StandardsEditionsPage` | COMPLETE | |
| `GET /api/v1/standards/{id}/editions/{id}` | `standardsService.getEdition()` | `StandardsEditionsPage` | COMPLETE | |
| `PATCH /api/v1/standards/{id}/editions/{id}` | `standardsService.updateEdition()` | `StandardsEditionsPage` | COMPLETE | |
| `POST /api/v1/standards/{id}/editions/{id}/review` | `standardsService.reviewEdition()` | `StandardsReviewQueuePage` | COMPLETE | |
| `GET /api/v1/standards/{id}/editions/{id}/clauses` | `standardsService.listClauses()` | `StandardDetailPage` | COMPLETE | |
| `POST /api/v1/standards/{id}/editions/{id}/clauses` | `standardsService.createClause()` | `StandardDetailPage` | COMPLETE | |
| `GET /api/v1/standards/clauses/{id}` | `standardsService.getClause()` | `StandardDetailPage` | COMPLETE | |
| `PATCH /api/v1/standards/{id}/editions/{id}/clauses/{id}` | `standardsService.updateClause()` | `StandardDetailPage` | COMPLETE | |
| `GET /api/v1/standards/reference/governance-states` | `standardsService.governanceStates()` | Standards UI | COMPLETE | |
| `GET /api/v1/standards/reference/verification-statuses` | `standardsService.verificationStatuses()` | Standards UI | COMPLETE | |

---

## 11. Knowledge Graph

| Backend Endpoint | Frontend Service Method | Frontend Page/Component | Classification | Notes |
|---|---|---|---|---|
| `POST /api/v1/knowledge-graph/nodes` | `knowledgeGraphService.createNode()` | Knowledge graph UI | COMPLETE | |
| `GET /api/v1/knowledge-graph/nodes` | `knowledgeGraphService.listNodes()` | Knowledge graph UI | COMPLETE | |
| `GET /api/v1/knowledge-graph/nodes/{id}` | `knowledgeGraphService.getNode()` | Knowledge graph UI | COMPLETE | |
| `PATCH /api/v1/knowledge-graph/nodes/{id}` | `knowledgeGraphService.updateNode()` | Knowledge graph UI | COMPLETE | |
| `POST /api/v1/knowledge-graph/relationships` | `knowledgeGraphService.createRelationship()` | Knowledge graph UI | COMPLETE | |
| `GET /api/v1/knowledge-graph/relationships` | `knowledgeGraphService.listRelationships()` | Knowledge graph UI | COMPLETE | |
| `GET /api/v1/knowledge-graph/relationships/{id}` | `knowledgeGraphService.getRelationship()` | Knowledge graph UI | COMPLETE | |
| `PATCH /api/v1/knowledge-graph/relationships/{id}` | `knowledgeGraphService.updateRelationship()` | Knowledge graph UI | COMPLETE | |
| `POST /api/v1/knowledge-graph/relationships/{id}/verify` | `knowledgeGraphService.verifyRelationship()` | Knowledge graph UI | COMPLETE | |
| `POST /api/v1/knowledge-graph/relationships/{id}/reject` | `knowledgeGraphService.rejectRelationship()` | Knowledge graph UI | COMPLETE | |
| `POST /api/v1/knowledge-graph/facilities` | `knowledgeGraphService.createFacility()` | `FacilitiesPage` | COMPLETE | |
| `GET /api/v1/knowledge-graph/facilities` | `knowledgeGraphService.listFacilities()` | `FacilitiesPage` | COMPLETE | |
| `GET /api/v1/knowledge-graph/facilities/{id}` | `knowledgeGraphService.getFacility()` | `FacilityDetailPage` | COMPLETE | |
| `GET /api/v1/knowledge-graph/facilities/{id}/graph` | `knowledgeGraphService.getFacilityGraph()` | `FacilityDetailPage` | COMPLETE | |
| `POST /api/v1/knowledge-graph/processes` | `knowledgeGraphService.createProcess()` | `ProcessesPage` | COMPLETE | |
| `GET /api/v1/knowledge-graph/processes` | `knowledgeGraphService.listProcesses()` | `ProcessesPage` | COMPLETE | |
| `GET /api/v1/knowledge-graph/processes/{id}` | `knowledgeGraphService.getProcess()` | `ProcessDetailPage` | COMPLETE | |
| `PATCH /api/v1/knowledge-graph/processes/{id}` | `knowledgeGraphService.updateProcess()` | `ProcessDetailPage` | COMPLETE | |
| `GET /api/v1/knowledge-graph/processes/{id}/inputs-outputs` | `knowledgeGraphService.getProcessInputsOutputs()` | `ProcessDetailPage` | COMPLETE | |
| `POST /api/v1/knowledge-graph/resource-flows` | `knowledgeGraphService.createResourceFlow()` | `ResourceFlowsPage` | COMPLETE | |
| `GET /api/v1/knowledge-graph/resource-flows` | `knowledgeGraphService.listResourceFlows()` | `ResourceFlowsPage` | COMPLETE | |
| `GET /api/v1/knowledge-graph/resource-flows/{id}` | `knowledgeGraphService.getResourceFlow()` | `ResourceFlowsPage` | COMPLETE | |
| `PATCH /api/v1/knowledge-graph/resource-flows/{id}` | `knowledgeGraphService.updateResourceFlow()` | `ResourceFlowsPage` | COMPLETE | |
| `POST /api/v1/knowledge-graph/traverse` | `knowledgeGraphService.traverse()` | `GraphExplorerPage` | COMPLETE | |
| `GET /api/v1/knowledge-graph/nodes/{id}/connections` | `knowledgeGraphService.getNodeConnections()` | Graph explorer | COMPLETE | |
| `GET /api/v1/knowledge-graph/nodes/{id}/evidence` | `knowledgeGraphService.getNodeEvidence()` | Graph explorer | COMPLETE | |
| `POST /api/v1/knowledge-graph/pathways` | `knowledgeGraphService.createPathway()` | Pathways UI | COMPLETE | |
| `GET /api/v1/knowledge-graph/pathways` | `knowledgeGraphService.listPathways()` | Pathways UI | COMPLETE | |
| `GET /api/v1/knowledge-graph/pathways/{id}` | `knowledgeGraphService.getPathway()` | Pathways UI | COMPLETE | |
| `PATCH /api/v1/knowledge-graph/pathways/{id}` | `knowledgeGraphService.updatePathway()` | Pathways UI | COMPLETE | |
| `POST /api/v1/knowledge-graph/pathways/{id}/review` | `knowledgeGraphService.reviewPathway()` | Pathways UI | COMPLETE | |
| `GET /api/v1/knowledge-graph/reference/node-types` | `knowledgeGraphService.nodeTypes()` | Reference UI | COMPLETE | |
| `GET /api/v1/knowledge-graph/reference/relationship-types` | `knowledgeGraphService.relationshipTypes()` | Reference UI | COMPLETE | |
| `GET /api/v1/knowledge-graph/reference/flow-types` | `knowledgeGraphService.flowTypes()` | Reference UI | COMPLETE | |
| `GET /api/v1/knowledge-graph/reference/pathway-statuses` | None | None | BACKEND_ONLY | Frontend service method missing |
| `GET /api/v1/knowledge-graph/reference/relationship-statuses` | None | None | BACKEND_ONLY | Frontend service method missing |
| Graph visualisation | `knowledge-graph/*` endpoints | `CytoscapeGraphExplorer` (`/network/graph`) | COMPLETE | Cytoscape.js, zoom, pan, node selection, filtering |

---

## 12. Frontend-Only / Placeholder Pages (No Backend)

| Frontend Page | Backend Endpoint | Classification | Notes |
|---|---|---|---|
| `CompatibilityPage.tsx` | None | FRONTEND_ONLY | Labelled placeholder |
| `DigitalTwinPage.tsx` | None | FRONTEND_ONLY | Labelled placeholder |
| `OptimisationPage.tsx` | None | FRONTEND_ONLY | Labelled placeholder |
| `PassportsPage.tsx` | None | FRONTEND_ONLY | Labelled placeholder |
| `TransformationPage.tsx` | None | FRONTEND_ONLY | Labelled placeholder |

---

## 13. Missing Frontend Service Methods (Backend Exists, Frontend Missing)

| Backend Endpoint | Missing Frontend Method | Severity |
|---|---|---|
| None — all backend endpoints have frontend service methods | — | — |

---

## 14. Connection Issues Requiring Attention

| Issue | Location | Impact | Recommendation |
|---|---|---|---|
| `use-api.ts` error parsing reads `errData.detail` | `src/hooks/use-api.ts:28` | Error messages show "undefined" | Backend envelope is `{error: {code, message}}`; fix to read `errData.error?.message` |
| `use-api.ts` refetch is a no-op | `src/hooks/use-api.ts:54` | `refetch: async () => {}` does nothing | Implement actual refetch or remove |
| Organisation creation not exposed in frontend | No service method for `POST /api/v1/organisations` | Users cannot create additional orgs from UI | Add `organisationService.createOrganisation()` if needed |
| Knowledge graph reference statuses not consumed | `pathway-statuses`, `relationship-statuses` endpoints | Reference dropdowns incomplete | Add service methods |
