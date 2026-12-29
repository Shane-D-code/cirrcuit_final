# CIRCUIT Master Product Inventory

**Platform:** CIRCUIT — Global Industrial Symbiosis Intelligence & Orchestration Platform  
**Status:** Baseline captured from the current repository (Batch 01–04 + engineering hardening)  
**Source of truth:** The committed codebase, database migrations, API routes, frontend components and tests.  
**Status vocabulary:** NOT IMPLEMENTED | PARTIALLY IMPLEMENTED | IMPLEMENTED | CONNECTED | TESTED | BENCHMARKED | ACCEPTED | BLOCKED

---

## How to read this inventory

Each module contains a feature table. Columns:

- **Feature ID** — stable reference (e.g. `AUTH-01`)
- **Feature name**
- **Purpose**
- **Frontend route** — React route that exposes the feature (or "none")
- **Frontend components** — key components that implement the UI
- **API service** — frontend service module (or "none")
- **Backend endpoint** — HTTP method + path (or "none")
- **Service method** — backend service/repository method (or "none")
- **Database models** — ORM tables involved
- **Required permissions** — roles / tenant scope
- **Tests** — backend test file(s) / frontend test file(s)
- **Status** — current status per the vocabulary above
- **Missing functionality** — what remains to reach ACCEPTED

A feature may only become ACCEPTED after implementation, integration, tests and benchmarks pass. A module is not accepted because one component works.

---

## Module A — Authentication and Organisation Management

| Feature ID | Feature name | Purpose | Frontend route | Frontend components | API service | Backend endpoint | Service method | Database models | Required permissions | Tenant scope | Tests | Status | Missing functionality |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AUTH-01 | User registration | Create organisation + first ADMIN user atomically | /register | RegisterPage, AuthLayout | authService.register | POST /auth/register | AuthService.register | users, organisations, refresh_tokens, audit_events | public | creates organisation | test_auth.py | TESTED | None known |
| AUTH-02 | Login | Authenticate, issue short-lived access token + rotating refresh cookie | /login | LoginPage | authService.login | POST /auth/login | AuthService.login | users, refresh_tokens | public | caller's org | test_auth.py | TESTED | None known |
| AUTH-03 | Logout | Revoke refresh-token family, clear HttpOnly cookie | /settings | SettingsPage (sign out) | authService.logout | POST /auth/logout | AuthService.logout | refresh_tokens, audit_events | authenticated | caller's org | test_auth.py | TESTED | None known |
| AUTH-04 | Refresh token rotation | Rotate refresh token, issue new access token | (cookie-driven) | — | authService.refreshSession | POST /auth/refresh | AuthService.refresh | refresh_tokens | authenticated (cookie) | caller's org | test_auth.py | TESTED | None known |
| AUTH-05 | Session restoration | Restore session from HttpOnly refresh cookie at startup | (bootstrap) | AuthBootstrap | authService.refreshSession | POST /auth/refresh | AuthService.refresh | users | unauthenticated->authenticated | caller's org | test_auth.py | TESTED | None known |
| AUTH-06 | Current user profile | Return authenticated user | /auth/me (UI: settings) | SettingsPage | userService.updateMyProfile (PATCH) | GET /auth/me | — | users | authenticated | caller's org | test_auth.py | TESTED | GET /users/me also exists; UI reads from store |
| AUTH-07 | Update user profile | Update full name | /settings | SettingsPage | userService.updateMyProfile | PATCH /users/me | UserService.update_me | users | authenticated | caller's org | test_users.py | TESTED | None known |
| AUTH-08 | Organisation creation | Create an organisation record (administrators only) | (via registration; no standalone UI) | — | organisationService (get/update only) | POST /organisations | OrganisationService.create_organisation | organisations, audit_events | ADMIN | actor's org | test_organisations.py | PARTIALLY IMPLEMENTED | No frontend UI to create an organisation after registration; registration creates the first one |
| AUTH-09 | Organisation management | Read/update caller's organisation | /settings | SettingsPage | organisationService | GET/PATCH /organisations/me | OrganisationService.get_me/update_me | organisations | authenticated / ADMIN for write | caller's org | test_organisations.py | TESTED | None known |
| AUTH-10 | Organisation by ID | Read an organisation within isolation boundary | none | — | — | GET /organisations/{id} | OrganisationService.get_by_id | organisations | ADMIN | caller's org | test_organisations.py | TESTED | No frontend caller |
| AUTH-11 | Role assignment | Role enum ADMIN/ANALYST/OPERATOR/VIEWER | /settings (read role only) | SettingsPage | — | — | — | users | — | caller's org | test_rbac_complete.py | PARTIALLY IMPLEMENTED | No UI to assign/change roles |
| AUTH-12 | Role enforcement | Backend role checks on write endpoints | — | — | — | (all write endpoints) | require_roles / _require_write_role | users | role-based | caller's org | test_rbac_complete.py | TESTED | Frontend role-based UI gating (useHasRole) exists but coarse |
| AUTH-13 | Token expiry / security | Short-lived access tokens, rotating hashed refresh tokens, family revocation on reuse | — | — | — | — | AuthService | refresh_tokens | — | caller's org | test_auth_hardening.py | TESTED | None known |
| AUTH-14 | Password handling | Argon2id hashing, strength policy (min 12, upper/lower/digit) | /register, /login | RegisterPage, LoginPage | authService | — | AuthService | users | — | caller's org | test_auth.py | TESTED | No password reset / change flow (deferred, documented) |
| AUTH-15 | Account security | is_active, is_verified flags; last_login_at | /settings | SettingsPage | — | GET /users/me | — | users | authenticated | caller's org | test_users.py | PARTIALLY IMPLEMENTED | No email verification, no MFA/SSO (deferred, documented) |

**Module A status:** PARTIALLY IMPLEMENTED / TESTED. Core auth lifecycle works end-to-end. Missing: post-registration organisation creation UI, role assignment UI, password reset, email verification, MFA (all documented as future work in README).

---

## Module B — Document Management (Ingestion)

| Feature ID | Feature name | Purpose | Frontend route | Frontend components | API service | Backend endpoint | Service method | Database models | Required permissions | Tenant scope | Tests | Status | Missing functionality |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DOC-01 | PDF upload | Upload and validate industrial PDF | /resources | DocumentUploadZone, DocumentLibrary | ingestionService.uploadDocument | POST /ingestion/documents | IngestionService.upload_document | documents, ingestion_jobs | ADMIN/ANALYST/OPERATOR | caller's org | test_ingestion_api.py | TESTED | None known |
| DOC-02 | DOCX/XLSX/CSV upload | Upload and validate other document formats | /resources | DocumentUploadZone | ingestionService.uploadDocument | POST /ingestion/documents | IngestionService.upload_document | documents, ingestion_jobs | ADMIN/ANALYST/OPERATOR | caller's org | test_ingestion_api.py | TESTED | None known |
| DOC-03 | File validation | Signature/structure validation, allowed extensions, size limits | /resources | DocumentUploadZone | ingestionService.uploadDocument | POST /ingestion/documents | IngestionService.upload_document | documents | ADMIN/ANALYST/OPERATOR | caller's org | test_ingestion_validation.py | TESTED | None known |
| DOC-04 | Duplicate detection | SHA-256 checksum duplicate detection (409) | /resources | DocumentUploadZone | ingestionService.uploadDocument | POST /ingestion/documents | IngestionService.upload_document | documents | ADMIN/ANALYST/OPERATOR | caller's org | test_ingestion_api.py | TESTED | None known |
| DOC-05 | File metadata | Document registry metadata + SHA-256 | /resources | DocumentLibrary, DocumentDetailsPanel | ingestionService.getDocument | GET /ingestion/documents/{id} | IngestionService.get_document | documents | authenticated | caller's org | test_ingestion_api.py | TESTED | None known |
| DOC-06 | Document listing | Paginated, searchable, filterable document library | /resources | DocumentLibrary | ingestionService.listDocuments | GET /ingestion/documents | IngestionService.list_documents | documents | authenticated | caller's org | test_ingestion_api.py | TESTED | None known |
| DOC-07 | Download | Secure byte-identical download | /resources | DocumentLibrary (download) | ingestionService.downloadDocument | GET /ingestion/documents/{id}/download | IngestionService.open_download | documents | authenticated | caller's org | test_ingestion_api.py | TESTED | None known |
| DOC-08 | Archive | Archive without deleting stored original | /resources | DocumentLibrary (archive) | ingestionService.archiveDocument | POST /ingestion/documents/{id}/archive | IngestionService.archive_document | documents | ADMIN/ANALYST/OPERATOR | caller's org | test_ingestion_api.py | TESTED | None known |
| DOC-09 | Soft deletion | Soft-delete retaining stored bytes | /resources | DocumentLibrary (delete) | ingestionService.deleteDocument | DELETE /ingestion/documents/{id} | IngestionService.delete_document | documents | ADMIN/ANALYST/OPERATOR | caller's org | test_ingestion_api.py | TESTED | None known |
| DOC-10 | Reprocessing | Reprocess a document (new extraction job) | /resources | DocumentDetailsPanel | ingestionService.reprocessDocument | POST /ingestion/documents/{id}/reprocess | IngestionOrchestrator.create_extraction_job + run_job | ingestion_jobs | ADMIN/ANALYST/OPERATOR | caller's org | test_ingestion_jobs.py | TESTED | None known |
| DOC-11 | Document history | Processing events and job history | /resources | DocumentDetailsPanel, ProcessingEventTimeline | ingestionService.listDocumentEvents | GET /ingestion/documents/{id}/events | IngestionService.list_document_events | processing_events | authenticated | caller's org | test_ingestion_api.py | TESTED | None known |
| DOC-12 | Storage permissions | Organisation-isolated file storage | /resources | — | — | (all doc endpoints enforce org) | IngestionService | documents, storage files | authenticated | caller's org | test_ingestion_storage.py, test_tenant_isolation_complete.py | TESTED | None known |

**Module B status:** TESTED. Full document lifecycle connected frontend-to-backend.

---

## Module C — Extraction and Orchestration

| Feature ID | Feature name | Purpose | Frontend route | Frontend components | API service | Backend endpoint | Service method | Database models | Required permissions | Tenant scope | Tests | Status | Missing functionality |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EXT-01 | PDF text extraction | Extract text from PDF | /resources | DocumentDetailsPanel | ingestionService.getExtraction | POST /ingestion/documents/{id}/extract | ExtractionService.extract_document | extraction_results, extraction_versions | ADMIN/ANALYST/OPERATOR | caller's org | test_ingestion_extraction_api.py | TESTED | None known |
| EXT-02 | PDF table extraction | Extract tables from PDF | /resources | DocumentDetailsPanel | ingestionService.getProperties | (via extraction result) | ExtractionService | extraction_results | ADMIN/ANALYST/OPERATOR | caller's org | test_ingestion_extractors.py | TESTED | None known |
| EXT-03 | OCR fallback | OCR for scanned pages | /resources | DocumentDetailsPanel | ingestionService.startExtraction (force_ocr) | POST /ingestion/documents/{id}/extract?force_ocr | ExtractionService.extract_document(force_ocr) | extraction_versions | ADMIN/ANALYST/OPERATOR | caller's org | test_ingestion_extractors.py | TESTED | None known |
| EXT-04 | DOCX/XLSX/CSV extraction | Extract from office/CSV formats | /resources | DocumentDetailsPanel | ingestionService.getExtraction | POST /ingestion/documents/{id}/extract | ExtractionService.extract_document | extraction_results | ADMIN/ANALYST/OPERATOR | caller's org | test_ingestion_extractors.py | TESTED | None known |
| EXT-05 | Material extraction | Extract material identities | /resources | DocumentDetailsPanel | ingestionService.getMaterials | GET /ingestion/documents/{id}/materials | ExtractionService.list_materials_for_result | extraction_results | authenticated | caller's org | test_ingestion_extraction_api.py | TESTED | Confidence hardcoded (0.8/0.5) in endpoint |
| EXT-06 | Property extraction | Extract material properties | /resources | DocumentDetailsPanel | ingestionService.getProperties | GET /ingestion/documents/{id}/properties | ExtractionService.list_properties_for_material | extraction_results | authenticated | caller's org | test_ingestion_extraction_api.py | TESTED | Confidence hardcoded (0.8/0.5) in endpoint |
| EXT-07 | Unit normalisation | Normalise extracted values to canonical units | (backend only) | — | — | (inside extraction) | ExtractionService | extraction_results | — | caller's org | test_ingestion_units.py | TESTED | None known |
| EXT-08 | Evidence provenance | Link extracted values to source evidence (page, cell, text) | /resources | DocumentDetailsPanel | ingestionService.getEvidence | GET /ingestion/documents/{id}/evidence/{id} | ExtractionService.get_evidence | evidence_records | authenticated | caller's org | test_ingestion_extraction_api.py | TESTED | None known |
| EXT-09 | Quality gate | Quality findings per extraction | /resources | DocumentDetailsPanel | ingestionService.getQualityFindings | GET /ingestion/documents/{id}/quality-findings | IngestionOrchestrator | quality_findings | authenticated | caller's org | test_extraction_quality_complete.py | TESTED | None known |
| EXT-10 | Extraction version history | Versioned extraction results | /resources | DocumentDetailsPanel | ingestionService.getExtractionHistory | GET /ingestion/documents/{id}/extraction/history | ExtractionService.list_results_for_document | extraction_versions | authenticated | caller's org | test_ingestion_extraction_api.py | TESTED | None known |
| EXT-11 | Job creation | Create ingestion/extraction job | (on upload/extract) | — | ingestionService | POST /ingestion/documents, /extract | IngestionService / ExtractionService | ingestion_jobs | ADMIN/ANALYST/OPERATOR | caller's org | test_ingestion_jobs.py | TESTED | None known |
| EXT-12 | Job claiming / stages | Job lifecycle stages | /resources | DocumentDetailsPanel | ingestionService.getJobStages/getDocumentStages | GET /ingestion/jobs/{id}/stages, /documents/{id}/stages | IngestionOrchestrator | job_stages | authenticated | caller's org | test_ingestion_jobs.py | TESTED | None known |
| EXT-13 | Job events | Processing event history | /resources | ProcessingEventTimeline | ingestionService.listDocumentEvents | GET /ingestion/documents/{id}/events | IngestionService.list_document_events | processing_events | authenticated | caller's org | test_ingestion_api.py | TESTED | None known |
| EXT-14 | Job retry | Retry failed/partial job | /resources | DocumentDetailsPanel | ingestionService.retryJob | POST /ingestion/jobs/{id}/retry | IngestionOrchestrator.retry_job | ingestion_jobs | authenticated | caller's org | test_ingestion_jobs.py | TESTED | None known |
| EXT-15 | Job cancellation | Cancel running/queued job | /resources | DocumentDetailsPanel | ingestionService.cancelJob | POST /ingestion/jobs/{id}/cancel | IngestionOrchestrator.cancel_job | ingestion_jobs | authenticated | caller's org | test_ingestion_jobs.py | TESTED | None known |
| EXT-16 | Startup recovery | Recover and dispatch jobs on startup | (lifespan) | — | — | recover_and_dispatch_jobs | — | ingestion_jobs | — | system | test_orchestration_recovery_complete.py | TESTED | None known |
| EXT-17 | Failed job recovery | Recovery of failed jobs | (background) | — | — | recover_and_dispatch_jobs | — | ingestion_jobs | — | system | test_orchestration_recovery_complete.py | TESTED | None known |

**Module C status:** TESTED. Extraction pipeline connected. Corrupted/empty/large file testing noted in test files.

---

## Module D — Material Ontology

| Feature ID | Feature name | Purpose | Frontend route | Frontend components | API service | Backend endpoint | Service method | Database models | Required permissions | Tenant scope | Tests | Status | Missing functionality |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ONTO-01 | Material concepts | Canonical material identities | /material-intelligence | MaterialProfileExplorer | materialIntelligenceService.list/createMaterialConcept | GET/POST /material-intelligence/material-concepts | (inline in endpoint) | material_concepts | read all / write ADMIN/ANALYST/OPERATOR | global + org-scoped | test_material_ontology_complete.py | TESTED | Organisation scoping recently added (migration 76b2c90c90b0) |
| ONTO-02 | Material families | Family grouping (family_id on concept) | none | — | — | GET /material-concepts | (inline) | material_concepts (family_id) | — | org-scoped | test_material_ontology_complete.py | PARTIALLY IMPLEMENTED | No dedicated family CRUD endpoints/UI; family_id column exists |
| ONTO-03 | Material aliases | Aliases for resolution | none | — | — | — | — | — | — | — | — | NOT IMPLEMENTED | No alias model or endpoints |
| ONTO-04 | Material relationships | Concept relationships | none | — | — | — | — | — | — | — | — | NOT IMPLEMENTED | No ontology relationship endpoints |
| ONTO-05 | Canonical identity | Resolve extracted material to canonical concept | (backend in extraction) | — | — | — | ExtractionService | material_concepts | — | org-scoped | test_material_ontology_complete.py | PARTIALLY IMPLEMENTED | Candidate matching exists in extraction; no dedicated resolution/review UI |
| ONTO-06 | Material search | Search concepts by name/code | /material-intelligence | MaterialProfileExplorer | materialIntelligenceService.listMaterialConcepts (search param) | GET /material-concepts?search= | (inline) | material_concepts | authenticated | global + org | test_material_ontology_complete.py | TESTED | None known |
| ONTO-07 | Ambiguous resolution | Review ambiguous material identities | none | — | — | — | — | — | — | — | — | NOT IMPLEMENTED | No ambiguity review workflow |
| ONTO-08 | Unresolved material review | Review unresolved materials | none | — | — | — | — | — | — | — | — | NOT IMPLEMENTED | No unresolved-material queue |
| ONTO-09 | Organisation-specific aliases | Org-scoped alias data | none | — | — | — | — | material_concepts (org_id) | — | org-scoped | test_material_ontology_complete.py | PARTIALLY IMPLEMENTED | Organisation scoping added; no alias UI |
| ONTO-10 | Global reference data | Shared reference concepts | /material-intelligence | MaterialProfileExplorer | materialIntelligenceService.listMaterialConcepts | GET /material-concepts | (inline) | material_concepts (org_id NULL = global) | authenticated | global + org | test_material_ontology_complete.py | TESTED | None known |
| ONTO-11 | Ontology versioning | ontology_version field on concepts/definitions | /material-intelligence | — | materialIntelligenceService.list/createMaterialConcept, list/createPropertyDefinition | GET/POST /material-concepts, /property-definitions | (inline) | material_concepts, material_property_definitions | — | org-scoped | test_material_ontology_complete.py | TESTED | No version history UI |

**Module D status:** PARTIALLY IMPLEMENTED. Concepts and property definitions implemented with org scoping. Aliases, relationships, ambiguity review, unresolved queue not implemented.

---

## Module E — Scientific Property Intelligence

| Feature ID | Feature name | Purpose | Frontend route | Frontend components | API service | Backend endpoint | Service method | Database models | Required permissions | Tenant scope | Tests | Status | Missing functionality |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SCI-01 | Material profiles | Scientific material profiles linked to concepts | /material-intelligence | MaterialProfileExplorer, ScientificPropertyViewer | materialIntelligenceService.list/get/create/updateProfile | GET/POST/PATCH /material-intelligence/profiles | MaterialIntelligenceService | material_profiles | write ADMIN/ANALYST/OPERATOR | org-scoped / global | test_material_profiles.py | TESTED | None known |
| SCI-02 | Property definitions | Register measurable properties | /material-intelligence | — | materialIntelligenceService.list/createPropertyDefinition | GET/POST /property-definitions | (inline) | material_property_definitions | read all / write | org-scoped + global | test_material_ontology_complete.py | TESTED | None known |
| SCI-03 | Property observations | Traceable property measurements | /material-intelligence | ScientificPropertyViewer | materialIntelligenceService.list/create/getObservation | GET/POST /profiles/{id}/observations, GET /observations/{id} | MaterialIntelligenceService | material_property_observations | write | org-scoped | test_material_observations.py | TESTED | None known |
| SCI-04 | Raw vs canonical values | Preserve raw + normalised values | /material-intelligence | ScientificPropertyViewer | materialIntelligenceService.getObservation | GET /observations/{id} | MaterialIntelligenceService | material_property_observations | authenticated | org-scoped | test_material_observations.py | TESTED | None known |
| SCI-05 | Units | raw_unit, canonical_unit, normalised_value | /material-intelligence | ScientificPropertyViewer | materialIntelligenceService.getObservation | GET /observations/{id} | MaterialIntelligenceService | material_property_observations | authenticated | org-scoped | test_ingestion_units.py | TESTED | None known |
| SCI-06 | Measurement basis | dry/wet/as-received/other | /material-intelligence | ScientificPropertyViewer | materialIntelligenceService.createObservation | POST /profiles/{id}/observations | MaterialIntelligenceService | material_property_observations | write | org-scoped | test_material_observations.py | TESTED | None known |
| SCI-07 | Measurement conditions | Temperature, pressure, basis, method, standard, lab | /material-intelligence | ScientificPropertyViewer | materialIntelligenceService.create/getMeasurementCondition | POST/GET /observations/{id}/conditions | MaterialIntelligenceService | measurement_conditions | write | org-scoped | test_material_observations.py | TESTED | None known |
| SCI-08 | Test methods / standards | test_method, test_standard free text | /material-intelligence | ScientificPropertyViewer | materialIntelligenceService.createObservation | POST /profiles/{id}/observations | MaterialIntelligenceService | material_property_observations | write | org-scoped | test_material_observations.py | TESTED | Standards are free text, not governed (see Phase 5) |
| SCI-09 | Evidence references | evidence_record_id, extraction_version_id linkage | /material-intelligence | ScientificPropertyViewer | materialIntelligenceService.createObservation | POST /profiles/{id}/observations | MaterialIntelligenceService | material_property_observations, evidence_records | write | org-scoped | test_material_observations.py | TESTED | None known |
| SCI-10 | Observation review | Review workflow UNVERIFIED->PENDING_REVIEW->VERIFIED/REJECTED | /material-intelligence | ObservationReviewWorkflow | materialIntelligenceService.reviewObservation | POST/PATCH /observations/{id}/review | MaterialIntelligenceService.update_observation | material_property_observations, observation_reviews | write | org-scoped | test_material_observations.py | TESTED | None known |
| SCI-11 | Rejection / reopening | Reject and reopen observations | /material-intelligence | ObservationReviewWorkflow | materialIntelligenceService.reviewObservation | POST/PATCH /observations/{id}/review | MaterialIntelligenceService | material_property_observations | write | org-scoped | test_material_observations.py | TESTED | None known |
| SCI-12 | Supersession | Supersede observation, preserve history via versions | /material-intelligence | ScientificPropertyViewer | materialIntelligenceService.supersedeObservation | POST /observations/{id}/supersede | MaterialIntelligenceService.supersede_observation | material_property_observations, observation_versions | write | org-scoped | test_material_observations.py | TESTED | None known |
| SCI-13 | Historical records | Observation version audit trail | /material-intelligence | — | materialIntelligenceService.getObservationVersions | GET /observations/{id}/versions | MaterialIntelligenceService | observation_versions | authenticated | org-scoped | test_material_observations.py, test_historical_integrity.py | TESTED | None known |
| SCI-14 | Comparability | Compare observations (DIRECT/AFTER_CONVERSION/CONDITIONAL/NOT_COMPARABLE) | /material-intelligence | ComparabilityView | materialIntelligenceService.compareObservations | POST /observations/compare | MaterialIntelligenceService.compare_observations | material_property_observations | read | org-scoped | test_property_comparability.py | TESTED | None known |
| SCI-15 | Statistics | Variability statistics (min/max/mean/median/std/IQR/percentiles) | /material-intelligence | VariabilityAnalysis | materialIntelligenceService.getStatistics | GET /profiles/{id}/statistics | MaterialIntelligenceService.get_statistics | material_property_observations | read | org-scoped | test_material_statistics.py | TESTED | None known |
| SCI-16 | Property validation | Validate observation against property definition | /material-intelligence | ScientificPropertyViewer | materialIntelligenceService.validateObservation | POST /observations/{id}/validate | validate_property_observation | material_property_observations, material_property_definitions | read | org-scoped | test_property_intelligence_complete.py | TESTED | None known |
| SCI-17 | Source reliability | Source reliability classification | /material-intelligence | ScientificPropertyViewer | materialIntelligenceService.getObservation | GET /observations/{id} | _serialize_observation (classify_source_reliability) | material_property_observations | read | org-scoped | test_property_intelligence_complete.py | TESTED | None known |

**Module E status:** TESTED. Full scientific property intelligence implemented and connected.

---

## Module F — Application Suitability

| Feature ID | Feature name | Purpose | Frontend route | Frontend components | API service | Backend endpoint | Service method | Database models | Required permissions | Tenant scope | Tests | Status | Missing functionality |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SUP-01 | Application catalogue | Industrial applications (GLOBAL + ORGANISATION scoped) | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.list/createApplication | GET/POST /material-intelligence/applications | ApplicationService | industrial_applications | read all / write | global + org | test_application_suitability.py | TESTED | None known |
| SUP-02 | Application requirements | Technical requirements per application | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.list/create/get/update/deleteRequirement | GET/POST/PATCH/DELETE /applications/{id}/requirements | ApplicationService | application_requirements | read all / write | org-scoped + global | test_application_suitability.py | TESTED | None known |
| SUP-03 | Min/max values | required_value, min_value, max_value, required_unit | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.createRequirement | POST /applications/{id}/requirements | ApplicationService.create_requirement | application_requirements | write | org-scoped | test_application_suitability.py | TESTED | None known |
| SUP-04 | Required properties | property_definition_id linkage | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.createRequirement | POST /applications/{id}/requirements | ApplicationService.create_requirement | application_requirements, material_property_definitions | write | org-scoped | test_application_suitability.py | TESTED | None known |
| SUP-05 | Measurement methods / standards | test_method, test_standard free text | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.createRequirement | POST /applications/{id}/requirements | ApplicationService.create_requirement | application_requirements | write | org-scoped | test_application_suitability.py | TESTED | Standards free text, not governed (see Phase 5) |
| SUP-06 | Requirement history | created_at/updated_at on requirements | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.getRequirement | GET /applications/{id}/requirements/{req_id} | ApplicationService | application_requirements | read | org-scoped | test_application_suitability.py | TESTED | No version history |
| SUP-07 | Assessment execution | Evaluate profile vs application | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.evaluateSuitability | POST /suitability/evaluate | SuitabilityService.create_assessment + evaluate_assessment | material_application_suitability, application_requirement_assessments | read | org-scoped | test_application_suitability.py | TESTED | None known |
| SUP-08 | Requirement-level results | Per-requirement outcomes | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.listRequirementAssessments | GET /suitability/{id}/requirements | SuitabilityService.get_requirement_assessments | application_requirement_assessments | read | org-scoped | test_application_suitability.py | TESTED | None known |
| SUP-09 | Missing evidence | EVIDENCE_MISSING outcome | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.evaluateSuitability | POST /suitability/evaluate | SuitabilityService | application_requirement_assessments | read | org-scoped | test_application_suitability.py | TESTED | None known |
| SUP-10 | Technical review | REQUIRES_TECHNICAL_REVIEW outcome | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.evaluateSuitability | POST /suitability/evaluate | SuitabilityService | application_requirement_assessments | read | org-scoped | test_application_suitability.py | TESTED | None known |
| SUP-11 | Further testing | further_testing_required per requirement + overall | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.evaluateSuitability | POST /suitability/evaluate | SuitabilityService | application_requirement_assessments | read | org-scoped | test_application_suitability.py | TESTED | None known |
| SUP-12 | Uncertainty notes | uncertainty_notes per requirement | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.listRequirementAssessments | GET /suitability/{id}/requirements | SuitabilityService | application_requirement_assessments | read | org-scoped | test_application_suitability.py | TESTED | None known |
| SUP-13 | Comparability | comparability_grade per requirement | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.listRequirementAssessments | GET /suitability/{id}/requirements | SuitabilityService | application_requirement_assessments | read | org-scoped | test_application_suitability.py | TESTED | None known |
| SUP-14 | Assessment history | list assessments | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.listSuitabilityAssessments | GET /suitability | SuitabilityService.list_assessments | material_application_suitability | read | org-scoped | test_application_suitability.py | TESTED | None known |
| SUP-15 | Multi-application comparison | Compare multiple applications (NOT in UI; single assessment only) | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService.evaluateSuitability | POST /suitability/evaluate | SuitabilityService | material_application_suitability | read | org-scoped | test_application_suitability.py | PARTIALLY IMPLEMENTED | UI assesses one application at a time; no side-by-side comparison view |

**Module F status:** TESTED (single application). Multi-application comparison UI missing. Standards references are free text, not governed.

---

## Module G — Knowledge Graph

| Feature ID | Feature name | Purpose | Frontend route | Frontend components | API service | Backend endpoint | Service method | Database models | Required permissions | Tenant scope | Tests | Status | Missing functionality |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| KG-01 | Node creation | Register graph nodes | /knowledge-graph | KnowledgeGraphExplorer | knowledgeGraphService.createNode | POST /knowledge-graph/nodes | GraphNodeService.register_node | graph_nodes | write | org-scoped | test_graph_nodes.py | TESTED | Explorer UI does not list nodes (nodes state always empty) |
| KG-02 | Node search | Search/filter nodes | /knowledge-graph | KnowledgeGraphExplorer (LeftPanel) | knowledgeGraphService.listNodes | GET /knowledge-graph/nodes | GraphNodeService.list_nodes | graph_nodes | read | org-scoped + global | test_graph_nodes.py | PARTIALLY IMPLEMENTED | Backend supports search; frontend never calls listNodes |
| KG-03 | Node details | Node detail view | /knowledge-graph | KnowledgeGraphExplorer (RightPanel) | knowledgeGraphService.getNode | GET /knowledge-graph/nodes/{id} | GraphNodeService.get_node | graph_nodes | read | org-scoped | test_graph_nodes.py | TESTED | RightPanel exists; node loading via traversal |
| KG-04 | Relationship creation | Create typed relationships | /knowledge-graph | KnowledgeGraphExplorer | knowledgeGraphService.createRelationship | POST /knowledge-graph/relationships | GraphRelationshipService.create_relationship | graph_relationships | write | org-scoped | test_graph_relationships.py | TESTED | No UI form to create relationships |
| KG-05 | Relationship validation | Typed relationship validation | /knowledge-graph | — | knowledgeGraphService | POST /knowledge-graph/relationships | GraphRelationshipService | graph_relationships | write | org-scoped | test_graph_relationships.py | TESTED | None known |
| KG-06 | Relationship review / verify / reject | Verify or reject relationships | /knowledge-graph | KnowledgeGraphExplorer | knowledgeGraphService.verifyRelationship/rejectRelationship | POST /relationships/{id}/verify, /reject | GraphRelationshipService.verify/reject_relationship | graph_relationships, graph_review_events | ADMIN/ANALYST | org-scoped | test_graph_relationships.py | TESTED | No UI verify/reject buttons |
| KG-07 | Evidence association | evidence_record_id on relationships | /knowledge-graph | — | knowledgeGraphService.createRelationship | POST /knowledge-graph/relationships | GraphRelationshipService | graph_relationships, graph_relationship_evidence | write | org-scoped | test_graph_relationships.py | TESTED | None known |
| KG-08 | Review history | Append-only review events | /knowledge-graph | — | — | — | GraphRelationshipService | graph_review_events | read | org-scoped | test_graph_relationships.py | TESTED | No UI |
| KG-09 | Facility management | Industrial facilities | /knowledge-graph | KnowledgeGraphExplorer | knowledgeGraphService.create/get/listFacility | POST/GET /knowledge-graph/facilities | FacilityService | facilities | read all / write | org-scoped | test_facilities.py | TESTED | No dedicated facility UI |
| KG-10 | Process management | Industrial processes | /knowledge-graph | KnowledgeGraphExplorer | knowledgeGraphService.create/get/list/updateProcess | POST/GET/PATCH /knowledge-graph/processes | IndustrialProcessService | industrial_processes, industrial_process_versions | read all / write | org-scoped | test_industrial_processes.py | TESTED | No dedicated process UI |
| KG-11 | Process history | Process versions | /knowledge-graph | — | — | — | IndustrialProcessService | industrial_process_versions | read | org-scoped | test_industrial_processes.py | TESTED | No UI |
| KG-12 | Resource flows | ResourceFlow potential vs actual | /knowledge-graph | KnowledgeGraphExplorer | knowledgeGraphService.create/get/list/updateResourceFlow | POST/GET/PATCH /knowledge-graph/resource-flows | ResourceFlowService | resource_flows | read all / write | org-scoped | test_resource_flows.py | TESTED | No UI |
| KG-13 | Potential vs actual transfer | flow_type / is_potential distinction | /knowledge-graph | — | knowledgeGraphService.createResourceFlow | POST /resource-flows | ResourceFlowService.create_flow | resource_flows | write | org-scoped | test_resource_flows.py | TESTED | No UI |
| KG-14 | Symbiosis pathways | Industrial symbiosis pathways with stages | /knowledge-graph | KnowledgeGraphExplorer | knowledgeGraphService.create/get/list/update/reviewPathway | POST/GET/PATCH /knowledge-graph/pathways | SymbiosisPathwayService | industrial_symbiosis_pathways, pathway_stages | read all / write | org-scoped | test_pathways.py | TESTED | No UI |
| KG-15 | Pathway stages | Pathway stage detail | /knowledge-graph | — | knowledgeGraphService.getPathway | GET /pathways/{id} | SymbiosisPathwayService | pathway_stages | read | org-scoped | test_pathways.py | TESTED | No UI |
| KG-16 | Bounded traversal | Bounded graph traversal | /knowledge-graph | KnowledgeGraphExplorer (GraphCanvas) | knowledgeGraphService.traverse/getNodeConnections | POST /traverse, GET /nodes/{id}/connections | GraphTraversalService | graph_nodes, graph_relationships | read | org-scoped | test_graph_traversal.py | TESTED | None known |
| KG-17 | Graph filtering | Node/relationship/verification filters | /knowledge-graph | KnowledgeGraphExplorer (LeftPanel) | knowledgeGraphService.listNodes/listRelationships | GET /nodes, /relationships | GraphNodeService/GraphRelationshipService | graph_nodes, graph_relationships | read | org-scoped | test_graph_nodes.py | PARTIALLY IMPLEMENTED | Backend supports; frontend filter state exists but nodes list not populated |
| KG-18 | Graph pagination | Paginated node/relationship lists | /knowledge-graph | KnowledgeGraphExplorer | knowledgeGraphService.listNodes/listRelationships | GET /nodes, /relationships | — | graph_nodes, graph_relationships | read | org-scoped | test_graph_nodes.py | PARTIALLY IMPLEMENTED | Frontend does not call list endpoints |
| KG-19 | Tenant isolation | Organisation-scoped graph access | /knowledge-graph | — | knowledgeGraphService | (all KG endpoints enforce org) | KG services | graph_nodes, graph_relationships | — | org-scoped | test_knowledge_graph_tenant_isolation_complete.py | TESTED | None known |
| KG-20 | Reference metadata | Node/relationship/flow/pathway type options | /knowledge-graph | KnowledgeGraphExplorer | knowledgeGraphService.nodeTypes/relationshipTypes/flowTypes/… | GET /knowledge-graph/reference/* | (inline) | enums | read | — | test_graph_nodes.py | TESTED | None known |

**Module G status:** TESTED (backend). Frontend explorer loads reference metadata and traverses, but does not populate the node list (never calls listNodes) and has no relationship/facility/process/flow/pathway creation UI. Backend is complete; frontend wiring incomplete.

---

## Module H — Reporting (Phase 6 requirement)

| Feature ID | Feature name | Purpose | Frontend route | Frontend components | API service | Backend endpoint | Service method | Database models | Required permissions | Tenant scope | Tests | Status | Missing functionality |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| REP-01 | Assessment report generation | Professional PDF report from assessment records | /reports | ReportsPage | reportsService.generateReport | POST /reports | ReportService.generate_report | assessment_reports | authenticated | org-scoped | test_reporting.py | IMPLEMENTED | PDF generated with reportlab; reproducibility via input_snapshot |
| REP-02 | Report preview | Report metadata + download | /reports | ReportsPage | reportsService.getReport/downloadReport | GET /reports/{id}, /reports/{id}/download | ReportService.get_report/get_report_pdf | assessment_reports | authenticated | org-scoped | test_reporting.py | IMPLEMENTED | PDF download verified |
| REP-03 | Report download | Download PDF | /reports | ReportsPage | reportsService.downloadReport | GET /reports/{id}/download | ReportService.get_report_pdf | assessment_reports | authenticated | org-scoped | test_reporting.py | IMPLEMENTED | None known |
| REP-04 | Report history | List past reports | /reports | ReportsPage | reportsService.listReports | GET /reports | ReportService.list_reports | assessment_reports | authenticated | org-scoped | test_reporting.py | IMPLEMENTED | Paginated, filterable |
| REP-05 | Version comparison | Not yet in UI | /reports | ReportsPage | — | — | — | assessment_reports | — | — | — | PARTIALLY IMPLEMENTED | input_snapshot preserved; UI comparison not yet built |
| REP-06 | Report access permissions | Organisation-scoped report access | /reports | ReportsPage | — | GET /reports/{id} enforces org | ReportService.get_report | assessment_reports | authenticated | org-scoped | test_reporting.py | IMPLEMENTED | Cross-org 404 verified |
| REP-07 | Historical retrieval | Reproducible historical reports | /reports | ReportsPage | reportsService.getReport | GET /reports/{id} | ReportService.get_report | assessment_reports | authenticated | org-scoped | test_reporting.py | IMPLEMENTED | input_snapshot retains rule versions |
| REP-08 | CSV/spreadsheet export | Structured property export | /reports | ReportsPage | — | — | — | — | — | — | — | NOT IMPLEMENTED | Deferred; PDF is primary export |
| REP-09 | Multi-application comparison report | Compare applications in a report | /reports | ReportsPage | — | — | — | — | — | — | — | PARTIALLY IMPLEMENTED | Backend assesses per application; UI single report per assessment |

**Module H status:** IMPLEMENTED / TESTED. PDF report generation, history, download and organisation isolation work. CSV export and in-UI version comparison deferred.

---

## Module I — Standards Intelligence (Phase 5 requirement)

| Feature ID | Feature name | Purpose | Frontend route | Frontend components | API service | Backend endpoint | Service method | Database models | Required permissions | Tenant scope | Tests | Status | Missing functionality |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| STD-01 | Standards registry | Standard identifier, title, publisher, jurisdiction, industry, category, edition, dates, status | /standards | StandardsLibraryPage, StandardDetailPage | standardsService | GET/POST /standards | StandardService | standards | authenticated | global + org | test_standards.py | IMPLEMENTED | None known |
| STD-02 | Clause registry | Clause number, title, requirement, property, unit, min/max, test method, conditions | /standards | StandardDetailPage | standardsService | GET/POST /standards/{id}/editions/{id}/clauses | StandardService | standard_clauses | authenticated | global + org | test_standards.py | IMPLEMENTED | None known |
| STD-03 | Standard versioning | Multiple editions, effective dates, supersession, reproducible historical assessments | /standards | StandardDetailPage | standardsService | GET/POST /standards/{id}/editions | StandardService | standard_editions | authenticated | global + org | test_standards.py | IMPLEMENTED | None known |
| STD-04 | Governance workflow | DRAFT/UNDER_REVIEW/VERIFIED/PUBLISHED/SUPERSEDED/WITHDRAWN; authorised publishing | /standards | StandardDetailPage | standardsService.reviewStandard/reviewEdition | POST /standards/{id}/review, /editions/{id}/review | StandardService.review/review_edition | standards, standard_editions | ADMIN/ANALYST | global + org | test_standards.py | IMPLEMENTED | State transitions enforced |
| STD-05 | Standards-to-suitability connection | Link requirements to standard + clause; traceable assessment results | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService | POST/PATCH /applications/{id}/requirements | ApplicationService | application_requirements.standard_clause_id | authenticated | org-scoped | test_application_suitability.py | IMPLEMENTED | standard_clause_id on requirements; standard detail in assessments |
| STD-06 | Standards frontend | Standards Library, standard detail, edition history, clause browser | /standards | StandardsLibraryPage, StandardDetailPage | standardsService | GET /standards, /standards/{id} | StandardService | standards | authenticated | global + org | — | IMPLEMENTED | Review UI form deferred |

**Module I status:** IMPLEMENTED / TESTED. Standards, editions, clauses, governance transitions, org-scoping, and suitability traceability work. Standards-to-suitability connection wired.

---

## Module J — Frontend UX / Navigation / Dashboard

| Feature ID | Feature name | Purpose | Frontend route | Frontend components | API service | Backend endpoint | Service method | Database models | Required permissions | Tenant scope | Tests | Status | Missing functionality |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| UX-01 | Main navigation | Sidebar navigation exposing available modules | / | Sidebar, Header | — | — | — | — | — | — | App.test.tsx | TESTED | Some nav items (compatibility, transformation, optimisation, digital-twin, passports) are placeholders with no backend (documented as future work) |
| UX-02 | Protected routes | Authentication check on protected routes | — | ProtectedRoute | — | — | — | — | authenticated | — | App.test.tsx | TESTED | None known |
| UX-03 | Role-restricted routes | Role enforcement in UI | /settings | SettingsPage (isAdmin gating) | useHasRole | — | — | users | role-based | — | — | PARTIALLY IMPLEMENTED | Coarse gating only |
| UX-04 | Unknown route fallback | NotFound page | /* | NotFoundPage | — | — | — | — | — | — | App.test.tsx | TESTED | None known |
| UX-05 | Deep links / refresh | Refresh protected page, deep links | — | AuthBootstrap, ProtectedRoute | authService.refreshSession | POST /auth/refresh | AuthService.refresh | refresh_tokens | — | — | LoginPage.test.tsx | TESTED | None known |
| UX-06 | Dashboard | Organisation overview, recent documents, jobs, profiles, pending reviews, assessments | / | OverviewPage | useMyOrganisation, authStore | GET /organisations/me, /auth/me | — | organisations, users | authenticated | caller's org | — | PARTIALLY IMPLEMENTED | Metrics are placeholders ("No data yet"); no real metrics from documents/jobs/profiles/assessments |
| UX-07 | Document workflow | Upload -> process -> inspect extraction -> profile | /resources | ResourcesPage, DocumentUploadZone, DocumentLibrary, DocumentDetailsPanel | ingestionService | (all ingestion endpoints) | IngestionService | documents, ingestion_jobs | — | caller's org | ResourcesPage.test.tsx | TESTED | Link from extraction to material profile not yet a guided workflow |
| UX-08 | Material workflow | Find material, open profile, inspect properties/evidence/history | /material-intelligence | MaterialIntelligencePage, MaterialProfileExplorer, ScientificPropertyViewer | materialIntelligenceService | (all material-intelligence endpoints) | MaterialIntelligenceService | material_profiles, observations | — | caller's org | MaterialIntelligencePage.test.tsx | TESTED | None known |
| UX-09 | Suitability workflow | Select material + application, run assessment, compare, report | /application-suitability | ApplicationSuitabilityPage | applicationSuitabilityService | (all suitability endpoints) | SuitabilityService | industrial_applications, assessments | — | caller's org | — | TESTED (single app) | Multi-application comparison missing |
| UX-10 | Standards workflow | Search standards, inspect editions/clauses | /standards | StandardsLibraryPage, StandardDetailPage | standardsService | GET /standards, /standards/{id} | StandardService | standards | — | — | — | IMPLEMENTED | Standards Library and detail page live |
| UX-11 | Knowledge graph workflow | Explore facilities, processes, relationships, pathways | /knowledge-graph | KnowledgeGraphExplorer | knowledgeGraphService | (all KG endpoints) | KG services | graph_nodes, relationships | — | caller's org | KnowledgeGraphPage.test.tsx | PARTIALLY IMPLEMENTED | Node list not populated; no create/review UI |
| UX-12 | Responsive design | 360px–1440px breakpoints | — | (Tailwind) | — | — | — | — | — | — | — | PARTIALLY IMPLEMENTED | Mobile drawer + graph mobile view exist; not benchmarked at all breakpoints |

---

## Summary of workstream status

| Module | Overall status | Key gaps |
|---|---|---|
| A — Authentication & Organisation | TESTED | No post-registration org creation UI, no role assignment UI, no password reset/MFA (documented future work) |
| B — Document Management | TESTED | None known |
| C — Extraction & Orchestration | TESTED | Hardcoded confidence values in materials/properties endpoints |
| D — Material Ontology | PARTIALLY IMPLEMENTED | No aliases, relationships, ambiguity review, unresolved queue |
| E — Scientific Property Intelligence | TESTED | Standards are free text, not governed |
| F — Application Suitability | TESTED (single app) | No multi-application comparison UI |
| G — Knowledge Graph | TESTED (backend) / PARTIALLY (frontend) | Node list not populated; no create/review UI for relationships/facilities/processes/flows/pathways |
| H — Reporting | IMPLEMENTED / TESTED | CSV export and in-UI version comparison deferred |
| I — Standards Intelligence | IMPLEMENTED / TESTED | Standards review UI form deferred |
| J — UX / Navigation / Dashboard | PARTIALLY IMPLEMENTED | Dashboard metrics are placeholders; several nav modules are documented placeholders |
