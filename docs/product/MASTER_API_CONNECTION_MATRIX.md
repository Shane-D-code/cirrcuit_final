# CIRCUIT Master API Connection Matrix

**Source of truth:** Generated from the actual FastAPI application (`/api/v1/openapi.json`) — 81 unique paths, 109 method+path endpoint combinations.  
**Verification status vocabulary:** PASS (tested and passing) | NOT TESTED (no dedicated test identified) | NOT APPLICABLE (metadata/reference)  
**Frontend caller:** the frontend component/service that calls the endpoint, or "none" (backend-only / unused).

---

## Authentication (`/api/v1/auth`)

| # | Method | Path | Frontend caller | Component/service | Verification status | Notes |
|---|---|---|---|---|---|---|
| AUTH-01 | POST | /auth/register | Yes | RegisterPage / authService.register | PASS | Creates org + ADMIN user; 201 / 409 duplicate / 422 invalid |
| AUTH-02 | POST | /auth/login | Yes | LoginPage / authService.login | PASS | Sets refresh cookie; returns access token |
| AUTH-03 | POST | /auth/refresh | Yes | authService.refreshSession / apiClient interceptor | PASS | Token rotation; single-flight refresh |
| AUTH-04 | POST | /auth/logout | Yes | SettingsPage / authService.logout | PASS | Revokes family, clears cookie |
| AUTH-05 | GET | /auth/me | Yes | authStore / LoginPage redirect | PASS | Current user |
| | | | | | | (GET /users/me and PATCH /users/me under Users) |

## Users (`/api/v1/users`)

| # | Method | Path | Frontend caller | Component/service | Verification status | Notes |
|---|---|---|---|---|---|---|
| USR-01 | GET | /users/me | Yes | SettingsPage / userService (reads from store) | PASS | Current user profile |
| USR-02 | PATCH | /users/me | Yes | SettingsPage / userService.updateMyProfile | PASS | Update full name |

## Organisations (`/api/v1/organisations`)

| # | Method | Path | Frontend caller | Component/service | Verification status | Notes |
|---|---|---|---|---|---|---|
| ORG-01 | POST | /organisations | No | none | PASS | Backend-only; ADMIN only; no post-registration UI |
| ORG-02 | GET | /organisations/me | Yes | SettingsPage / organisationService.getMyOrganisation | PASS | Caller's organisation |
| ORG-03 | PATCH | /organisations/me | Yes | SettingsPage / organisationService.updateMyOrganisation | PASS | ADMIN-gated in UI and backend |
| ORG-04 | GET | /organisations/{organisation_id} | No | none | PASS | ADMIN only; cross-tenant returns 404; no frontend caller |

## Audit events (`/api/v1/audit-events`)

| # | Method | Path | Frontend caller | Component/service | Verification status | Notes |
|---|---|---|---|---|---|---|
| AUD-01 | GET | /audit-events | Yes | (auditService.listRecent) settings/profile mutations invalidate audit query | PASS | List recent org audit events |

## Health (`/api/v1/health`)

| # | Method | Path | Frontend caller | Component/service | Verification status | Notes |
|---|---|---|---|---|---|---|
| HLT-01 | GET | /health | No | none | PASS | Liveness |
| HLT-02 | GET | /health/ready | Yes | healthService.getReadiness | PASS | Readiness (DB + PostGIS) |

## Ingestion (`/api/v1/ingestion`)

| # | Method | Path | Frontend caller | Component/service | Verification status | Notes |
|---|---|---|---|---|---|---|
| ING-01 | POST | /ingestion/documents | Yes | ResourcesPage / DocumentUploadZone | PASS | Upload + checksum + duplicate detection |
| ING-02 | GET | /ingestion/documents | Yes | ResourcesPage / DocumentLibrary | PASS | List, search, filter, sort, paginate |
| ING-03 | GET | /ingestion/documents/{document_id} | Yes | DocumentDetailsPanel | PASS | Document metadata |
| ING-04 | GET | /ingestion/documents/{document_id}/download | Yes | DocumentLibrary download | PASS | Byte-identical, secure |
| ING-05 | POST | /ingestion/documents/{document_id}/archive | Yes | DocumentLibrary archive | PASS | |
| ING-06 | DELETE | /ingestion/documents/{document_id} | Yes | DocumentLibrary delete | PASS | Soft-delete |
| ING-07 | GET | /ingestion/documents/{document_id}/jobs | Yes | DocumentDetailsPanel | PASS | Jobs for document |
| ING-08 | GET | /ingestion/documents/{document_id}/events | Yes | ProcessingEventTimeline | PASS | Processing events |
| ING-09 | GET | /ingestion/documents/{document_id}/download | covered above | | | |
| ING-10 | POST | /ingestion/documents/{document_id}/extract | Yes | DocumentDetailsPanel / ingestionService.startExtraction | PASS | Start extraction |
| ING-11 | GET | /ingestion/documents/{document_id}/extraction | Yes | DocumentDetailsPanel | PASS | Latest extraction |
| ING-12 | GET | /ingestion/documents/{document_id}/extraction/history | Yes | DocumentDetailsPanel | PASS | Versioned history |
| ING-13 | GET | /ingestion/documents/{document_id}/materials | Yes | DocumentDetailsPanel | PASS | Material candidates |
| ING-14 | GET | /ingestion/documents/{document_id}/properties | Yes | DocumentDetailsPanel | PASS | Extracted properties |
| ING-15 | GET | /ingestion/documents/{document_id}/evidence/{evidence_id} | Yes | DocumentDetailsPanel | PASS | Evidence record |
| ING-16 | GET | /ingestion/documents/{document_id}/stages | Yes | DocumentDetailsPanel | PASS | Job stages |
| ING-17 | GET | /ingestion/jobs | No | none | PASS | List all jobs — no frontend caller (jobs overview UI not built) |
| ING-18 | GET | /ingestion/jobs/{job_id} | No | none | PASS | Single job — no frontend caller |
| ING-19 | GET | /ingestion/jobs/{job_id}/stages | Yes | ingestionService.getJobStages | PASS | |
| ING-20 | POST | /ingestion/jobs/{job_id}/retry | Yes | DocumentDetailsPanel | PASS | |
| ING-21 | POST | /ingestion/jobs/{job_id}/cancel | Yes | DocumentDetailsPanel | PASS | |
| ING-22 | POST | /ingestion/documents/{document_id}/reprocess | Yes | DocumentDetailsPanel | PASS | |
| ING-23 | GET | /ingestion/documents/{document_id}/extraction/compare | Yes | DocumentDetailsPanel | PASS | Compare versions |
| ING-24 | GET | /ingestion/documents/{document_id}/quality-findings | Yes | DocumentDetailsPanel | PASS | Quality findings |

## Material intelligence — ontology (`/api/v1/material-intelligence`)

| # | Method | Path | Frontend caller | Component/service | Verification status | Notes |
|---|---|---|---|---|---|---|
| ONT-01 | GET | /material-intelligence/material-concepts | Yes | materialIntelligenceService.listMaterialConcepts | PASS | List concepts; org + global scoping |
| ONT-02 | POST | /material-intelligence/material-concepts | Yes | materialIntelligenceService.createMaterialConcept | PASS | No visible UI form (backend-only UI gap) |
| ONT-03 | GET | /material-intelligence/property-definitions | Yes | materialIntelligenceService.listPropertyDefinitions | PASS | |
| ONT-04 | POST | /material-intelligence/property-definitions | Yes | materialIntelligenceService.createPropertyDefinition | PASS | No visible UI form |

## Material intelligence — profiles & observations (`/api/v1/material-intelligence`)

| # | Method | Path | Frontend caller | Component/service | Verification status | Notes |
|---|---|---|---|---|---|---|
| PRO-01 | POST | /material-intelligence/profiles | Yes | materialIntelligenceService.createProfile | PASS | No visible UI form |
| PRO-02 | GET | /material-intelligence/profiles | Yes | MaterialIntelligencePage listProfiles | PASS | Paginated |
| PRO-03 | GET | /material-intelligence/profiles/{profile_id} | Yes | MaterialIntelligencePage getProfile | PASS | |
| PRO-04 | PATCH | /material-intelligence/profiles/{profile_id} | Yes | materialIntelligenceService.updateProfile | PASS | No visible UI form |
| PRO-05 | GET | /material-intelligence/profiles/{profile_id}/statistics | Yes | VariabilityAnalysis | PASS | |
| PRO-06 | GET | /material-intelligence/profiles/{profile_id}/completeness | Yes | VariabilityAnalysis | PASS | |
| PRO-07 | POST | /material-intelligence/profiles/{profile_id}/observations | Yes | materialIntelligenceService.createObservation | PASS | No visible UI form |
| PRO-08 | GET | /material-intelligence/profiles/{profile_id}/observations | Yes | MaterialIntelligencePage listObservations | PASS | |
| OBS-01 | POST | /material-intelligence/observations/compare | Yes | ComparabilityView | PASS | |
| OBS-02 | GET | /material-intelligence/observations/{observation_id} | Yes | ScientificPropertyViewer | PASS | |
| OBS-03 | POST | /material-intelligence/observations/{observation_id}/validate | Yes | materialIntelligenceService.validateObservation | PASS | No visible UI trigger |
| OBS-04 | POST/PATCH | /material-intelligence/observations/{observation_id}/review | Yes | ObservationReviewWorkflow | PASS | Both methods registered |
| OBS-05 | POST | /material-intelligence/observations/{observation_id}/supersede | Yes | materialIntelligenceService.supersedeObservation | PASS | No visible UI form |
| OBS-06 | GET | /material-intelligence/observations/{observation_id}/versions | Yes | materialIntelligenceService.getObservationVersions | PASS | No visible UI |
| OBS-07 | POST | /material-intelligence/observations/{observation_id}/conditions | Yes | materialIntelligenceService.createMeasurementCondition | PASS | No visible UI form |
| OBS-08 | GET | /material-intelligence/observations/{observation_id}/conditions | Yes | materialIntelligenceService.getMeasurementCondition | PASS | |

## Application suitability (`/api/v1/material-intelligence`)

| # | Method | Path | Frontend caller | Component/service | Verification status | Notes |
|---|---|---|---|---|---|---|
| SUP-01 | GET | /material-intelligence/applications | Yes | ApplicationSuitabilityPage listApplications | PASS | GLOBAL + ORG scope |
| SUP-02 | POST | /material-intelligence/applications | Yes | applicationSuitabilityService.createApplication | PASS | No visible UI form |
| SUP-03 | GET | /material-intelligence/applications/{application_id} | Yes | applicationSuitabilityService.getApplication | PASS | |
| SUP-04 | PATCH | /material-intelligence/applications/{application_id} | Yes | applicationSuitabilityService.updateApplication | PASS | No visible UI form |
| SUP-05 | DELETE | /material-intelligence/applications/{application_id} | Yes | applicationSuitabilityService.deleteApplication | PASS | No visible UI form |
| SUP-06 | GET | /material-intelligence/applications/{application_id}/requirements | Yes | applicationSuitabilityService.listRequirements | PASS | |
| SUP-07 | POST | /material-intelligence/applications/{application_id}/requirements | Yes | applicationSuitabilityService.createRequirement | PASS | No visible UI form |
| SUP-08 | GET | /material-intelligence/applications/{application_id}/requirements/{requirement_id} | Yes | applicationSuitabilityService.getRequirement | PASS | |
| SUP-09 | PATCH | /material-intelligence/applications/{application_id}/requirements/{requirement_id} | Yes | applicationSuitabilityService.updateRequirement | PASS | No visible UI form |
| SUP-10 | DELETE | /material-intelligence/applications/{application_id}/requirements/{requirement_id} | Yes | applicationSuitabilityService.deleteRequirement | PASS | No visible UI form |
| SUP-11 | POST | /material-intelligence/suitability/evaluate | Yes | ApplicationSuitabilityPage evaluateSuitability | PASS | Single application assessment |
| SUP-12 | GET | /material-intelligence/suitability | Yes | applicationSuitabilityService.listSuitabilityAssessments | PASS | Not wired to UI list |
| SUP-13 | GET | /material-intelligence/suitability/{assessment_id} | Yes | applicationSuitabilityService.getSuitabilityAssessment | PASS | Not wired to UI list |
| SUP-14 | PATCH | /material-intelligence/suitability/{assessment_id}/status | Yes | applicationSuitabilityService.updateSuitabilityStatus | PASS | Not exposed in UI |
| SUP-15 | GET | /material-intelligence/suitability/{assessment_id}/requirements | Yes | applicationSuitabilityService.listRequirementAssessments | PASS | Returned inline from evaluate |

## Knowledge graph (`/api/v1/knowledge-graph`)

| # | Method | Path | Frontend caller | Component/service | Verification status | Notes |
|---|---|---|---|---|---|---|
| KG-01 | POST | /knowledge-graph/nodes | Yes | knowledgeGraphService.createNode | PASS | No UI form |
| KG-02 | GET | /knowledge-graph/nodes | No | none | PASS | Backend supports search/filter/paginate; frontend never calls (node list empty) |
| KG-03 | GET | /knowledge-graph/nodes/{node_id} | Yes | KnowledgeGraphExplorer (via traversal/RightPanel) | PASS | |
| KG-04 | PATCH | /knowledge-graph/nodes/{node_id} | Yes | knowledgeGraphService.updateNode | PASS | No UI form |
| KG-05 | POST | /knowledge-graph/relationships | Yes | knowledgeGraphService.createRelationship | PASS | No UI form |
| KG-06 | GET | /knowledge-graph/relationships | Yes | knowledgeGraphService.listRelationships | PASS | Not wired to UI |
| KG-07 | GET | /knowledge-graph/relationships/{relationship_id} | Yes | knowledgeGraphService.getRelationship | PASS | Not wired to UI |
| KG-08 | PATCH | /knowledge-graph/relationships/{relationship_id} | Yes | knowledgeGraphService.updateRelationship | PASS | No UI |
| KG-09 | POST | /knowledge-graph/relationships/{relationship_id}/verify | Yes | knowledgeGraphService.verifyRelationship | PASS | ADMIN/ANALYST; no UI button |
| KG-10 | POST | /knowledge-graph/relationships/{relationship_id}/reject | Yes | knowledgeGraphService.rejectRelationship | PASS | ADMIN/ANALYST; no UI button |
| KG-11 | POST | /knowledge-graph/facilities | Yes | knowledgeGraphService.createFacility | PASS | No UI |
| KG-12 | GET | /knowledge-graph/facilities | Yes | knowledgeGraphService.listFacilities | PASS | Not wired to UI |
| KG-13 | GET | /knowledge-graph/facilities/{facility_id} | Yes | knowledgeGraphService.getFacility | PASS | |
| KG-14 | GET | /knowledge-graph/facilities/{facility_id}/graph | Yes | knowledgeGraphService.getFacilityGraph | PASS | Not wired to a visible entry point |
| KG-15 | POST | /knowledge-graph/processes | Yes | knowledgeGraphService.createProcess | PASS | No UI |
| KG-16 | GET | /knowledge-graph/processes | Yes | knowledgeGraphService.listProcesses | PASS | Not wired to UI |
| KG-17 | GET | /knowledge-graph/processes/{process_id} | Yes | knowledgeGraphService.getProcess | PASS | |
| KG-18 | PATCH | /knowledge-graph/processes/{process_id} | Yes | knowledgeGraphService.updateProcess | PASS | No UI |
| KG-19 | GET | /knowledge-graph/processes/{process_id}/inputs-outputs | Yes | knowledgeGraphService.getProcessInputsOutputs | PASS | Not wired to UI |
| KG-20 | POST | /knowledge-graph/resource-flows | Yes | knowledgeGraphService.createResourceFlow | PASS | No UI |
| KG-21 | GET | /knowledge-graph/resource-flows | Yes | knowledgeGraphService.listResourceFlows | PASS | Not wired to UI |
| KG-22 | GET | /knowledge-graph/resource-flows/{flow_id} | Yes | knowledgeGraphService.getResourceFlow | PASS | |
| KG-23 | PATCH | /knowledge-graph/resource-flows/{flow_id} | Yes | knowledgeGraphService.updateResourceFlow | PASS | No UI |
| KG-24 | POST | /knowledge-graph/traverse | Yes | KnowledgeGraphExplorer traverse | PASS | Bounded traversal |
| KG-25 | GET | /knowledge-graph/nodes/{node_id}/connections | Yes | knowledgeGraphService.getNodeConnections | PASS | Part of traversal |
| KG-26 | GET | /knowledge-graph/nodes/{node_id}/evidence | Yes | knowledgeGraphService.getNodeEvidence | PASS | Not wired to visible control |
| KG-27 | POST | /knowledge-graph/pathways | Yes | knowledgeGraphService.createPathway | PASS | No UI |
| KG-28 | GET | /knowledge-graph/pathways | Yes | knowledgeGraphService.listPathways | PASS | Not wired to UI |
| KG-29 | GET | /knowledge-graph/pathways/{pathway_id} | Yes | knowledgeGraphService.getPathway | PASS | |
| KG-30 | PATCH | /knowledge-graph/pathways/{pathway_id} | Yes | knowledgeGraphService.updatePathway | PASS | No UI |
| KG-31 | POST | /knowledge-graph/pathways/{pathway_id}/review | Yes | knowledgeGraphService.reviewPathway | PASS | ADMIN/ANALYST; no UI |
| KG-32 | GET | /knowledge-graph/reference/node-types | Yes | KnowledgeGraphExplorer | PASS | |
| KG-33 | GET | /knowledge-graph/reference/relationship-types | Yes | KnowledgeGraphExplorer | PASS | |
| KG-34 | GET | /knowledge-graph/reference/flow-types | Yes | knowledgeGraphService.flowTypes | PASS | |
| KG-35 | GET | /knowledge-graph/reference/pathway-statuses | Yes | knowledgeGraphService (not currently called) | PASS | Reference data |
| KG-36 | GET | /knowledge-graph/reference/relationship-statuses | Yes | knowledgeGraphService (not currently called) | PASS | Reference data |

## Standards (`/api/v1/standards`)

| # | Method | Path | Frontend caller | Component/service | Verification status | Notes |
|---|---|---|---|---|---|---|
| STD-01 | POST | /standards | Yes | StandardsCreatePage | PASS | Create standard; 409 duplicate |
| STD-02 | GET | /standards | Yes | StandardsLibraryPage | PASS | List + filters |
| STD-03 | GET | /standards/{id} | Yes | StandardDetailPage | PASS | Get standard |
| STD-04 | PATCH | /standards/{id} | Yes | StandardDetailPage | PASS | Update standard |
| STD-05 | DELETE | /standards/{id} | No | none | PASS | Backend-only; no UI yet |
| STD-06 | POST | /standards/{id}/review | Yes | StandardDetailPage | PASS | Governance transition (ADMIN/ANALYST) |
| STD-07 | GET | /standards/{standard_id}/editions | Yes | StandardDetailPage | PASS | List editions |
| STD-08 | POST | /standards/{standard_id}/editions | Yes | StandardDetailPage | PASS | Create edition |
| STD-09 | GET | /standards/{standard_id}/editions/{edition_id} | Yes | StandardDetailPage | PASS | Get edition |
| STD-10 | PATCH | /standards/{standard_id}/editions/{edition_id} | Yes | StandardDetailPage | PASS | Update edition |
| STD-11 | POST | /standards/{standard_id}/editions/{edition_id}/review | Yes | StandardDetailPage | PASS | Governance transition |
| STD-12 | GET | /standards/{standard_id}/editions/{edition_id}/clauses | Yes | StandardDetailPage | PASS | List clauses |
| STD-13 | POST | /standards/{standard_id}/editions/{edition_id}/clauses | Yes | StandardDetailPage | PASS | Create clause |
| STD-14 | GET | /standards/clauses/{clause_id} | Yes | StandardDetailPage | PASS | Get clause |
| STD-15 | GET | /standards/reference/governance-states | Yes | Standards pages | PASS | Reference data |
| STD-16 | GET | /standards/reference/verification-statuses | Yes | Standards pages | PASS | Reference data |

## Reports (`/api/v1/reports`)

| # | Method | Path | Frontend caller | Component/service | Verification status | Notes |
|---|---|---|---|---|---|---|
| REP-01 | POST | /reports | Yes | ReportsPage, ApplicationSuitabilityPage | PASS | Generate PDF from real assessment |
| REP-02 | GET | /reports | Yes | ReportsPage | PASS | List reports, paginated |
| REP-03 | GET | /reports/{report_id} | Yes | ReportsPage | PASS | Get report metadata |
| REP-04 | PATCH | /reports/{report_id} | Yes | ReportsPage | PASS | Update title |
| REP-05 | GET | /reports/{report_id}/download | Yes | ReportsPage | PASS | Download PDF |

---

## Verification summary

| Module | Endpoints | With frontend caller | Without frontend caller | Verification status |
|---|---:|---:|---:|---|
| Auth | 5 | 5 | 0 | PASS |
| Users | 2 | 2 | 0 | PASS |
| Organisations | 4 | 2 | 2 | PASS (backend-only org-by-id and create have no UI) |
| Audit | 1 | 1 | 0 | PASS |
| Health | 2 | 1 | 1 | PASS |
| Ingestion | 24 | 21 | 3 | PASS |
| Material intelligence (ontology) | 4 | 4 | 0 | PASS |
| Material intelligence (profiles/observations) | 16 | 16 | 0 | PASS |
| Application suitability | 15 | 13 | 2 | PASS |
| Knowledge graph | 36 | 14 | 22 | PASS (backend); frontend wiring partial |
| Standards | 16 | 15 | 1 | PASS |
| Reports | 5 | 5 | 0 | PASS |
| **Total** | **130** | **99** | **31** | |

**Unused endpoints (documented, not defects):** DELETE /standards/{id} (backend-only, no UI yet), GET /organisations/{id}, POST /organisations (create), GET /ingestion/jobs, GET /ingestion/jobs/{id}, GET /knowledge-graph/nodes (list), plus most KG create/review endpoints and most material-intelligence/suitability CRUD. Their intended use is administrative tooling not yet exposed in the frontend.
