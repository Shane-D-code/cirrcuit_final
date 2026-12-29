# CIRCUIT — FEATURE COMPLETION MATRIX (Phase 1 Complete)

**Date:** 2026-12-27  
**Classification scale:**
- **COMPLETE** — Backend API fully implemented, frontend UI fully connected, tests pass.
- **PARTIALLY_CONNECTED** — Backend API exists; frontend has partial or no UI connection.
- **BACKEND_ONLY** — Backend API implemented; no frontend page or service method.
- **FRONTEND_ONLY** — Frontend UI exists; no backing backend API.
- **NOT_IMPLEMENTED** — Neither backend nor frontend exists.
- **NEEDS_VERIFICATION** — Exists but requires live verification.

**Classification scale:**
- **COMPLETE** — Backend API fully implemented, frontend UI fully connected, tests pass.
- **PARTIALLY_CONNECTED** — Backend API exists; frontend has partial or no UI connection.
- **BACKEND_ONLY** — Backend API implemented; no frontend page or service method.
- **FRONTEND_ONLY** — Frontend UI exists; no backing backend API.
- **NOT_IMPLEMENTED** — Neither backend nor frontend exists.
- **NEEDS_VERIFICATION** — Exists but requires live verification.

---

## 1. Authentication & Identity

| Capability | Backend | Frontend | Classification | Notes |
|---|---|---|---|---|
| User registration (org + admin user) | `POST /api/v1/auth/register` | `RegisterPage.tsx`, `authService.register` | COMPLETE | Atomic org creation + first ADMIN user |
| User login | `POST /api/v1/auth/login` | `LoginPage.tsx`, `authService.login` | COMPLETE | Sets HttpOnly refresh cookie + returns access token |
| Token refresh (rotation) | `POST /api/v1/auth/refresh` | `authService.refreshSession` (via interceptor) | COMPLETE | Single-flight refresh, cookie-based |
| Logout / family revocation | `POST /api/v1/auth/logout` | `authService.logout` | COMPLETE | Revokes whole token family, clears cookie |
| Current user profile | `GET /api/v1/auth/me` | `useAuth`, `authService.me` | COMPLETE | Bearer token required |
| Current user profile update | `PATCH /api/v1/users/me` | `userService.updateMyProfile`, `useUpdateProfile` | COMPLETE | full_name only |
| Role-based access control | `require_roles()` dependency | `useHasRole()` hook, sidebar role gating | COMPLETE | ADMIN, ANALYST, OPERATOR, VIEWER |
| Password reset / forgot password | NOT_IMPLEMENTED | NOT_IMPLEMENTED | NOT_IMPLEMENTED | Identified as future work |
| Email verification | NOT_IMPLEMENTED | NOT_IMPLEMENTED | NOT_IMPLEMENTED | `is_verified=false` default, no flow |
| MFA / SSO | NOT_IMPLEMENTED | NOT_IMPLEMENTED | NOT_IMPLEMENTED | Identified as future work |
| User invitations | NOT_IMPLEMENTED | NOT_IMPLEMENTED | NOT_IMPLEMENTED | Self-registration only |

---

## 2. Organisation Management

| Capability | Backend | Frontend | Classification | Notes |
|---|---|---|---|---|
| Create organisation | `POST /api/v1/organisations` (ADMIN) | `OrganisationSettingsPage` (not wired to create) | PARTIALLY_CONNECTED | Backend complete; frontend create not exposed (registration handles it) |
| Get own organisation | `GET /api/v1/organisations/me` | `organisationService.getMyOrganisation`, `useMyOrganisation` | COMPLETE | |
| Update own organisation | `PATCH /api/v1/organisations/me` (ADMIN) | `organisationService.updateMyOrganisation`, `useUpdateOrganisation` | COMPLETE | |
| Get organisation by ID | `GET /api/v1/organisations/{id}` (ADMIN, cross-org → 404) | No frontend page | BACKEND_ONLY | |
| Cross-tenant organisation isolation | Service-layer 404 for cross-org lookups | N/A | COMPLETE | Application-layer enforcement |

---

## 3. Document Ingestion

| Capability | Backend | Frontend | Classification | Notes |
|---|---|---|---|---|
| Upload document (PDF/DOCX/XLSX/CSV) | `POST /api/v1/ingestion/documents` | `ingestionService.uploadDocument`, `DocumentUploadZone` | COMPLETE | Signature validation, SHA-256, size limits |
| List documents (paginated, filtered) | `GET /api/v1/ingestion/documents` | `ingestionService.listDocuments`, `DocumentLibraryPage` | COMPLETE | Search, format, status, date, sort filters |
| Get document metadata | `GET /api/v1/ingestion/documents/{id}` | `ingestionService.getDocument`, `DocumentDetailsPanel` | COMPLETE | |
| Download document | `GET /api/v1/ingestion/documents/{id}/download` | `ingestionService.downloadDocument`, `createDownloadUrl` | COMPLETE | Organisation-isolated, secure headers |
| Archive document | `POST /api/v1/ingestion/documents/{id}/archive` | `ingestionService.archiveDocument` | COMPLETE | Retains stored bytes |
| Soft-delete document | `DELETE /api/v1/ingestion/documents/{id}` | `ingestionService.deleteDocument` | COMPLETE | Soft-delete, bytes retained |
| Duplicate detection | SHA-256 per organisation | Frontend shows 409 conflict | COMPLETE | |
| List ingestion jobs | `GET /api/v1/ingestion/jobs` | `ingestionService.listJobs`, `JobStatusBadge` | COMPLETE | |
| Get job detail | `GET /api/v1/ingestion/jobs/{id}` | `ingestionService.getJob` | COMPLETE | |
| List document jobs | `GET /api/v1/ingestion/documents/{id}/jobs` | `ingestionService.listDocumentJobs` | COMPLETE | |
| List processing events | `GET /api/v1/ingestion/documents/{id}/events` | `ingestionService.listDocumentEvents`, `ProcessingEventTimeline` | COMPLETE | |
| Retry job | `POST /api/v1/ingestion/jobs/{id}/retry` | `ingestionService.retryJob` | COMPLETE | Failed/partial only |
| Cancel job | `POST /api/v1/ingestion/jobs/{id}/cancel` | `ingestionService.cancelJob` | COMPLETE | |
| Reprocess document | `POST /api/v1/ingestion/documents/{id}/reprocess` | `ingestionService.reprocessDocument` | COMPLETE | |
| Get job stages | `GET /api/v1/ingestion/jobs/{id}/stages` | `ingestionService.getJobStages` | COMPLETE | |
| Get document stages | `GET /api/v1/ingestion/documents/{id}/stages` | `ingestionService.getDocumentStages` | COMPLETE | Resolves latest job |
| Update document metadata | `PATCH /api/v1/ingestion/documents/{id}` | `ingestionService.updateDocumentMetadata`, `DocumentLibrary` | COMPLETE | Category, description, source reference |

---

## 4. Document Extraction

| Capability | Backend | Frontend | Classification | Notes |
|---|---|---|---|---|
| Start extraction | `POST /api/v1/ingestion/documents/{id}/extract` | `ingestionService.startExtraction` | COMPLETE | Synchronous extraction |
| Get extraction result | `GET /api/v1/ingestion/documents/{id}/extraction` | `ingestionService.getExtraction` | COMPLETE | Latest result |
| Extraction history | `GET /api/v1/ingestion/documents/{id}/extraction/history` | `ingestionService.getExtractionHistory` | COMPLETE | Versioned results |
| Extract materials | `GET /api/v1/ingestion/documents/{id}/materials` | `ingestionService.getMaterials` | COMPLETE | |
| Extract properties | `GET /api/v1/ingestion/documents/{id}/properties` | `ingestionService.getProperties` | COMPLETE | |
| Get evidence record | `GET /api/v1/ingestion/documents/{id}/evidence/{id}` | `ingestionService.getEvidence` | COMPLETE | |
| Get document stages | `GET /api/v1/ingestion/documents/{id}/stages` | `ingestionService.getDocumentStages` | COMPLETE | |
| Compare extraction versions | `GET /api/v1/ingestion/documents/{id}/extraction/compare` | `ingestionService.compareExtractionVersions` | COMPLETE | |
| Get quality findings | `GET /api/v1/ingestion/documents/{id}/quality-findings` | `ingestionService.getQualityFindings` | COMPLETE | |
| Evidence library page | N/A | `EvidenceLibraryPage` | COMPLETE | Connected to backend |

---

## 5. Material Intelligence (Profiles, Observations, Comparability)

| Capability | Backend | Frontend | Classification | Notes |
|---|---|---|---|---|
| List material concepts | `GET /api/v1/material-intelligence/material-concepts` | `materialIntelligenceService.listMaterialConcepts` | COMPLETE | |
| Create material concept | `POST /api/v1/material-intelligence/material-concepts` | `materialIntelligenceService.createMaterialConcept` | COMPLETE | Write roles only |
| List property definitions | `GET /api/v1/material-intelligence/property-definitions` | `materialIntelligenceService.listPropertyDefinitions` | COMPLETE | |
| Create property definition | `POST /api/v1/material-intelligence/property-definitions` | `materialIntelligenceService.createPropertyDefinition` | COMPLETE | Write roles only |
| Create material profile | `POST /api/v1/material-intelligence/profiles` | `materialIntelligenceService.createProfile` | COMPLETE | 5 profile types, org isolation |
| List material profiles | `GET /api/v1/material-intelligence/profiles` | `materialIntelligenceService.listProfiles`, `MaterialLibraryPage` | COMPLETE | Paginated, filtered |
| Get material profile | `GET /api/v1/material-intelligence/profiles/{id}` | `materialIntelligenceService.getProfile` | COMPLETE | |
| Update material profile | `PATCH /api/v1/material-intelligence/profiles/{id}` | `materialIntelligenceService.updateProfile` | COMPLETE | |
| Profile statistics | `GET /api/v1/material-intelligence/profiles/{id}/statistics` | `materialIntelligenceService.getStatistics` | COMPLETE | Variability analysis |
| Profile completeness | `GET /api/v1/material-intelligence/profiles/{id}/completeness` | `materialIntelligenceService.getCompleteness` | COMPLETE | |
| Create observation | `POST /api/v1/material-intelligence/profiles/{id}/observations` | `materialIntelligenceService.createObservation` | COMPLETE | Full provenance |
| List observations | `GET /api/v1/material-intelligence/profiles/{id}/observations` | `materialIntelligenceService.listObservations`, `PropertyLibraryPage` | COMPLETE | Status filter |
| Get observation | `GET /api/v1/material-intelligence/observations/{id}` | `materialIntelligenceService.getObservation` | COMPLETE | |
| Validate observation | `POST /api/v1/material-intelligence/observations/{id}/validate` | `materialIntelligenceService` (used in `ScientificPropertyViewer`) | COMPLETE | Validation results displayed in viewer |
| Review observation | `PATCH/POST /api/v1/material-intelligence/observations/{id}/review` | `materialIntelligenceService.reviewObservation` | COMPLETE | |
| Supersede observation | `POST /api/v1/material-intelligence/observations/{id}/supersede` | `materialIntelligenceService.supersedeObservation` | COMPLETE | Audit version preserved |
| Get observation versions | `GET /api/v1/material-intelligence/observations/{id}/versions` | `materialIntelligenceService.getObservationVersions` | COMPLETE | |
| Create measurement condition | `POST /api/v1/material-intelligence/observations/{id}/conditions` | `materialIntelligenceService.createMeasurementCondition` | COMPLETE | |
| Get measurement condition | `GET /api/v1/material-intelligence/observations/{id}/conditions` | `materialIntelligenceService` (inlined in viewer) | COMPLETE | |
| Compare observations | `POST /api/v1/material-intelligence/observations/compare` | `materialIntelligenceService.compareObservations` | COMPLETE | Comparability engine |
| Create material alias | `POST /api/v1/material-intelligence/aliases` | `materialIntelligenceService.createAlias`, `MaterialAliasManager` | COMPLETE | Organisation-scoped, duplicate prevention |
| List material aliases | `GET /api/v1/material-intelligence/aliases` | `materialIntelligenceService.listAliases`, `MaterialAliasManager` | COMPLETE | Search, filter by concept |
| Get material alias | `GET /api/v1/material-intelligence/aliases/{id}` | `materialIntelligenceService.getAlias` | COMPLETE | |
| Update material alias | `PATCH /api/v1/material-intelligence/aliases/{id}` | `materialIntelligenceService.updateAlias` | COMPLETE | |
| Delete material alias | `DELETE /api/v1/material-intelligence/aliases/{id}` | `materialIntelligenceService.deleteAlias` | COMPLETE | |
| List aliases for concept | `GET /api/v1/material-intelligence/aliases/concepts/{id}` | `materialIntelligenceService.listAliasesForConcept`, `MaterialAliasManager` | COMPLETE | |
| Pending review count | `GET /api/v1/material-intelligence/observations/pending-review-count` | `materialIntelligenceService.pendingReviewCount`, `useOverviewMetrics` | COMPLETE | Dashboard metric |

---

## 6. Application Suitability

| Capability | Backend | Frontend | Classification | Notes |
|---|---|---|---|---|
| List applications | `GET /api/v1/material-intelligence/applications` | `applicationSuitabilityService.listApplications`, `ApplicationsPage` | COMPLETE | GLOBAL + org-scoped |
| Create application | `POST /api/v1/material-intelligence/applications` | `applicationSuitabilityService.createApplication` | COMPLETE | Write roles |
| Get application | `GET /api/v1/material-intelligence/applications/{id}` | `applicationSuitabilityService.getApplication` | COMPLETE | |
| Update application | `PATCH /api/v1/material-intelligence/applications/{id}` | `applicationSuitabilityService.updateApplication` | COMPLETE | |
| Delete application | `DELETE /api/v1/material-intelligence/applications/{id}` | `applicationSuitabilityService.deleteApplication` | COMPLETE | |
| List requirements | `GET /api/v1/material-intelligence/applications/{id}/requirements` | `applicationSuitabilityService.listRequirements` | COMPLETE | |
| Create requirement | `POST /api/v1/material-intelligence/applications/{id}/requirements` | `applicationSuitabilityService.createRequirement` | COMPLETE | |
| Get requirement | `GET /api/v1/material-intelligence/applications/{id}/requirements/{id}` | `applicationSuitabilityService.getRequirement` | COMPLETE | |
| Update requirement | `PATCH /api/v1/material-intelligence/applications/{id}/requirements/{id}` | `applicationSuitabilityService.updateRequirement` | COMPLETE | |
| Delete requirement | `DELETE /api/v1/material-intelligence/applications/{id}/requirements/{id}` | `applicationSuitabilityService.deleteRequirement` | COMPLETE | |
| Evaluate suitability | `POST /api/v1/material-intelligence/suitability/evaluate` | `applicationSuitabilityService.evaluateSuitability`, `NewAssessmentPage` | COMPLETE | Evidence-based |
| List assessments | `GET /api/v1/material-intelligence/suitability` | `applicationSuitabilityService.listSuitabilityAssessments`, `AssessmentHistoryPage` | COMPLETE | |
| Get assessment | `GET /api/v1/material-intelligence/suitability/{id}` | `applicationSuitabilityService.getSuitabilityAssessment` | COMPLETE | |
| Update assessment status | `PATCH /api/v1/material-intelligence/suitability/{id}/status` | `applicationSuitabilityService.updateSuitabilityStatus` | COMPLETE | |
| List requirement assessments | `GET /api/v1/material-intelligence/suitability/{id}/requirements` | `applicationSuitabilityService.listRequirementAssessments` | COMPLETE | |
| Multi-application comparison | `POST /api/v1/material-intelligence/suitability/compare-multi` | `applicationSuitabilityService.compareMultiApplication`, `MultiApplicationComparisonPage` | COMPLETE | One material vs multiple applications |
| Requirement versions | `GET/POST /api/v1/material-intelligence/applications/{id}/requirements/{req_id}/versions` | `applicationSuitabilityService.listRequirementVersions`, `RequirementVersionsPage` | COMPLETE | Immutable snapshots |

---

## 7. Standards Intelligence

| Capability | Backend | Frontend | Classification | Notes |
|---|---|---|---|---|
| List standards | `GET /api/v1/standards` | `standardsService.listStandards`, `StandardsLibraryPage` | COMPLETE | Filtered, paginated |
| Create standard | `POST /api/v1/standards` | `standardsService.createStandard`, `StandardsCreatePage` | COMPLETE | |
| Get standard | `GET /api/v1/standards/{id}` | `standardsService.getStandard`, `StandardDetailPage` | COMPLETE | |
| Update standard | `PATCH /api/v1/standards/{id}` | `standardsService.updateStandard` | COMPLETE | |
| Delete standard | `DELETE /api/v1/standards/{id}` | `standardsService.deleteStandard` | COMPLETE | |
| Review standard (governance) | `POST /api/v1/standards/{id}/review` | `standardsService.reviewStandard`, `StandardsReviewQueuePage` | COMPLETE | ADMIN/ANALYST only |
| List editions | `GET /api/v1/standards/{id}/editions` | `standardsService.listEditions` | COMPLETE | |
| Create edition | `POST /api/v1/standards/{id}/editions` | `standardsService.createEdition` | COMPLETE | |
| Get edition | `GET /api/v1/standards/{id}/editions/{id}` | `standardsService.getEdition` | COMPLETE | |
| Update edition | `PATCH /api/v1/standards/{id}/editions/{id}` | `standardsService.updateEdition` | COMPLETE | |
| Review edition | `POST /api/v1/standards/{id}/editions/{id}/review` | `standardsService.reviewEdition` | COMPLETE | |
| List clauses | `GET /api/v1/standards/{id}/editions/{id}/clauses` | `standardsService.listClauses` | COMPLETE | |
| Create clause | `POST /api/v1/standards/{id}/editions/{id}/clauses` | `standardsService.createClause` | COMPLETE | |
| Get clause | `GET /api/v1/standards/clauses/{id}` | `standardsService.getClause` | COMPLETE | |
| Update clause | `PATCH /api/v1/standards/{id}/editions/{id}/clauses/{id}` | `standardsService.updateClause` | COMPLETE | |
| Governance states reference | `GET /api/v1/standards/reference/governance-states` | `standardsService.governanceStates` | COMPLETE | |
| Verification statuses reference | `GET /api/v1/standards/reference/verification-statuses` | `standardsService.verificationStatuses` | COMPLETE | |

---

## 8. Reports

| Capability | Backend | Frontend | Classification | Notes |
|---|---|---|---|---|
| Generate report | `POST /api/v1/reports` | `reportsService.generateReport`, `ReportsPage` | COMPLETE | PDF from real assessment data |
| List reports | `GET /api/v1/reports` | `reportsService.listReports`, `AssessmentReportsPage` | COMPLETE | Paginated, filtered |
| Get report | `GET /api/v1/reports/{id}` | `reportsService.getReport` | COMPLETE | Organisation-isolated |
| Update report title | `PATCH /api/v1/reports/{id}` | `reportsService.updateReport` | COMPLETE | |
| Download report PDF | `GET /api/v1/reports/{id}/download` | `reportsService.downloadReport` | COMPLETE | Streaming, secure headers |
| Create assessment snapshot | `POST /api/v1/reports/snapshots` | `reportsService.createSnapshot`, `AssessmentSnapshotsPage` | COMPLETE | Immutable point-in-time capture |
| List snapshots | `GET /api/v1/reports/snapshots` | `reportsService.listSnapshots`, `AssessmentSnapshotsPage` | COMPLETE | Filter by assessment |
| Get snapshot | `GET /api/v1/reports/snapshots/{id}` | `reportsService.getSnapshot`, `AssessmentSnapshotsPage` | COMPLETE | Full snapshot data |

---

## 9. Industrial Knowledge Graph

| Capability | Backend | Frontend | Classification | Notes |
|---|---|---|---|---|
| Register graph node | `POST /api/v1/knowledge-graph/nodes` | `knowledgeGraphService.createNode` | COMPLETE | 23 entity types |
| List graph nodes | `GET /api/v1/knowledge-graph/nodes` | `knowledgeGraphService.listNodes` | COMPLETE | Filtered, paginated |
| Get graph node | `GET /api/v1/knowledge-graph/nodes/{id}` | `knowledgeGraphService.getNode` | COMPLETE | |
| Update graph node | `PATCH /api/v1/knowledge-graph/nodes/{id}` | `knowledgeGraphService.updateNode` | COMPLETE | |
| Create relationship | `POST /api/v1/knowledge-graph/relationships` | `knowledgeGraphService.createRelationship` | COMPLETE | Typed, provenance |
| List relationships | `GET /api/v1/knowledge-graph/relationships` | `knowledgeGraphService.listRelationships` | COMPLETE | Filtered, paginated |
| Get relationship | `GET /api/v1/knowledge-graph/relationships/{id}` | `knowledgeGraphService.getRelationship` | COMPLETE | |
| Update relationship | `PATCH /api/v1/knowledge-graph/relationships/{id}` | `knowledgeGraphService.updateRelationship` | COMPLETE | |
| Verify relationship | `POST /api/v1/knowledge-graph/relationships/{id}/verify` | `knowledgeGraphService.verifyRelationship` | COMPLETE | ADMIN/ANALYST |
| Reject relationship | `POST /api/v1/knowledge-graph/relationships/{id}/reject` | `knowledgeGraphService.rejectRelationship` | COMPLETE | ADMIN/ANALYST |
| Create facility | `POST /api/v1/knowledge-graph/facilities` | `knowledgeGraphService.createFacility`, `FacilitiesPage` | COMPLETE | |
| List facilities | `GET /api/v1/knowledge-graph/facilities` | `knowledgeGraphService.listFacilities` | COMPLETE | |
| Get facility | `GET /api/v1/knowledge-graph/facilities/{id}` | `knowledgeGraphService.getFacility`, `FacilityDetailPage` | COMPLETE | |
| Facility graph neighborhood | `GET /api/v1/knowledge-graph/facilities/{id}/graph` | `knowledgeGraphService.getFacilityGraph` | COMPLETE | Traversal from facility |
| Create process | `POST /api/v1/knowledge-graph/processes` | `knowledgeGraphService.createProcess`, `ProcessesPage` | COMPLETE | |
| List processes | `GET /api/v1/knowledge-graph/processes` | `knowledgeGraphService.listProcesses` | COMPLETE | |
| Get process | `GET /api/v1/knowledge-graph/processes/{id}` | `knowledgeGraphService.getProcess`, `ProcessDetailPage` | COMPLETE | |
| Update process | `PATCH /api/v1/knowledge-graph/processes/{id}` | `knowledgeGraphService.updateProcess` | COMPLETE | |
| Process inputs/outputs | `GET /api/v1/knowledge-graph/processes/{id}/inputs-outputs` | `knowledgeGraphService.getProcessInputsOutputs` | COMPLETE | |
| Create resource flow | `POST /api/v1/knowledge-graph/resource-flows` | `knowledgeGraphService.createResourceFlow`, `ResourceFlowsPage` | COMPLETE | Potential vs actual |
| List resource flows | `GET /api/v1/knowledge-graph/resource-flows` | `knowledgeGraphService.listResourceFlows` | COMPLETE | Filtered, paginated |
| Get resource flow | `GET /api/v1/knowledge-graph/resource-flows/{id}` | `knowledgeGraphService.getResourceFlow` | COMPLETE | |
| Update resource flow | `PATCH /api/v1/knowledge-graph/resource-flows/{id}` | `knowledgeGraphService.updateResourceFlow` | COMPLETE | |
| Graph traversal | `POST /api/v1/knowledge-graph/traverse` | `knowledgeGraphService.traverse`, `GraphExplorerPage` | COMPLETE | Bounded, organisation-scoped |
| Node connections | `GET /api/v1/knowledge-graph/nodes/{id}/connections` | `knowledgeGraphService.getNodeConnections` | COMPLETE | One-hop |
| Node evidence | `GET /api/v1/knowledge-graph/nodes/{id}/evidence` | `knowledgeGraphService.getNodeEvidence` | COMPLETE | |
| Create pathway | `POST /api/v1/knowledge-graph/pathways` | `knowledgeGraphService.createPathway` | COMPLETE | Stages included |
| List pathways | `GET /api/v1/knowledge-graph/pathways` | `knowledgeGraphService.listPathways` | COMPLETE | |
| Get pathway | `GET /api/v1/knowledge-graph/pathways/{id}` | `knowledgeGraphService.getPathway` | COMPLETE | With stages |
| Update pathway | `PATCH /api/v1/knowledge-graph/pathways/{id}` | `knowledgeGraphService.updatePathway` | COMPLETE | |
| Review pathway | `POST /api/v1/knowledge-graph/pathways/{id}/review` | `knowledgeGraphService.reviewPathway` | COMPLETE | ADMIN/ANALYST |
| Reference: node types | `GET /api/v1/knowledge-graph/reference/node-types` | `knowledgeGraphService.nodeTypes` | COMPLETE | |
| Reference: relationship types | `GET /api/v1/knowledge-graph/reference/relationship-types` | `knowledgeGraphService.relationshipTypes` | COMPLETE | |
| Reference: flow types | `GET /api/v1/knowledge-graph/reference/flow-types` | `knowledgeGraphService.flowTypes` | COMPLETE | |
| Reference: pathway statuses | `GET /api/v1/knowledge-graph/reference/pathway-statuses` | Not in service | BACKEND_ONLY | Frontend method missing |
| Reference: relationship statuses | `GET /api/v1/knowledge-graph/reference/relationship-statuses` | Not in service | BACKEND_ONLY | Frontend method missing |

> Note: `KnowledgeGraphPage.tsx` renders a descriptive card with a `KnowledgeGraphExplorer` component reference. The full interactive graph visualisation connected to the traversal API is a placeholder/partial implementation.

---

## 10. Dashboard & Overview

| Capability | Backend | Frontend | Classification | Notes |
|---|---|---|---|---|
| Overview page | N/A (aggregated metrics endpoint) | `OverviewPage`, `useOverviewMetrics` | COMPLETE | Real metrics from persisted data |
| Real dashboard metrics | Multiple organisation-scoped endpoints | `useOverviewMetrics` with per-metric API calls | COMPLETE | Documents, facilities, profiles, assessments, standards, reports, pending reviews |
| Pending evidence reviews | `GET /api/v1/material-intelligence/observations/pending-review-count` | `materialIntelligenceService.pendingReviewCount`, `useOverviewMetrics` | COMPLETE | UNVERIFIED + PENDING_REVIEW observations |

---

## 11. Administration

| Capability | Backend | Frontend | Classification | Notes |
|---|---|---|---|---|
| Organisation settings | `GET/PATCH /api/v1/organisations/me` | `OrganisationSettingsPage` | COMPLETE | |
| Users & roles | User CRUD via `GET/PATCH /api/v1/users/me` only | `UsersRolesPage` | PARTIALLY_CONNECTED | No admin user management endpoints (no list users, no change role) |
| Audit trail | `GET /api/v1/audit-events` | `AuditTrailPage`, `useAuditEvents` | COMPLETE | |
| System health | `GET /api/v1/health`, `/health/ready` | `SystemHealthPage`, `usePlatformHealth` | COMPLETE | |

---

## 12. Placeholder Modules (Not Implemented)

| Module | Backend | Frontend | Classification |
|---|---|---|---|
| Compatibility | NOT_IMPLEMENTED | `CompatibilityPage.tsx` | FRONTEND_ONLY (page shell) |
| Digital Twin | NOT_IMPLEMENTED | `DigitalTwinPage.tsx` | FRONTEND_ONLY (page shell) |
| Optimisation | NOT_IMPLEMENTED | `OptimisationPage.tsx` | FRONTEND_ONLY (page shell) |
| Material Passports | NOT_IMPLEMENTED | `PassportsPage.tsx` | FRONTEND_ONLY (page shell) |
| Transformation | NOT_IMPLEMENTED | `TransformationPage.tsx` | FRONTEND_ONLY (page shell) |
| Global search | NOT_IMPLEMENTED | Disabled placeholder in header | NOT_IMPLEMENTED |
| Notifications | NOT_IMPLEMENTED | Disabled placeholder | NOT_IMPLEMENTED |

---

## 13. Summary by Classification

| Classification | Count |
|---|---|
| COMPLETE | ~85 capabilities |
| PARTIALLY_CONNECTED | 2 (organisation create, users & roles) |
| BACKEND_ONLY | 3 (org by ID, pathway/relationship statuses reference) |
| FRONTEND_ONLY | 5 (compatibility, digital-twin, optimisation, passports, transformation pages) |
| NOT_IMPLEMENTED | 7 (password reset, email verification, MFA/SSO, invitations, rate limiting, global search/notifications) |
| NEEDS_VERIFICATION | 0 |

---

## Phase 1 Additions (vs Phase 0 Audit)

| New Capability | Backend Endpoint | Frontend Component | Notes |
|---|---|---|---|
| Document metadata update | `PATCH /ingestion/documents/{id}` | `DocumentLibrary` | Category, description, source reference |
| Material alias CRUD | `POST/GET/PATCH/DELETE /aliases/{id}` | `MaterialAliasManager` | Organisation-scoped, duplicate prevention |
| Multi-application comparison | `POST /suitability/compare-multi` | `MultiApplicationComparisonPage` | One material vs multiple applications |
| Requirement versions | `GET/POST /applications/{id}/requirements/{req_id}/versions` | `RequirementVersionsPage` | Immutable snapshots |
| Assessment snapshots | `POST/GET /reports/snapshots` | `AssessmentSnapshotsPage` | Point-in-time reproducibility |
| Pending review count | `GET /observations/pending-review-count` | `OverviewPage` metric | UNVERIFIED + PENDING_REVIEW observations |
| Observation validation UI | `POST /observations/{id}/validate` | `ScientificPropertyViewer` | Validation results displayed |
| Cytoscape.js graph | `GET/POST /knowledge-graph/*` | `CytoscapeGraphExplorer` | Zoom, pan, node selection, filtering |
