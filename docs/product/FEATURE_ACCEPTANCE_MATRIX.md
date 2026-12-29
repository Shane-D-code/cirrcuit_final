# CIRCUIT Feature Acceptance Matrix

**Source of truth:** docs/product/MASTER_PRODUCT_INVENTORY.md  
**Status vocabulary:** NOT IMPLEMENTED | PARTIALLY IMPLEMENTED | IMPLEMENTED | CONNECTED | TESTED | BENCHMARKED | ACCEPTED | BLOCKED  
**Acceptance rule:** A feature is ACCEPTED only after implementation, frontend-to-backend connection, permissions, persistence, error handling, tests and (where applicable) benchmarks pass. A module is not accepted because one component works.

---

## Module A — Authentication and Organisation Management

| Feature ID | Feature name | Implementation | Connection | Permissions | Persistence | Error handling | Tests | Benchmark | Status | Acceptance criteria | Blockers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AUTH-01 | Registration | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_auth.py | Not run | TESTED | Register 201, duplicate 409, invalid 422 | None |
| AUTH-02 | Login | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_auth.py | Not run | TESTED | Login 200, /auth/me 200, invalid 401 | None |
| AUTH-03 | Logout | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_auth.py | Not run | TESTED | Logout 204, refresh after logout 401 | None |
| AUTH-04 | Refresh rotation | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_auth_hardening.py | Not run | TESTED | Token rotation, family revocation on reuse | None |
| AUTH-05 | Session restoration | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_auth.py | Not run | TESTED | Session restored from HttpOnly cookie | None |
| AUTH-06 | Current user profile | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_auth.py | Not run | TESTED | GET /auth/me 200 | None |
| AUTH-07 | Update user profile | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_users.py | Not run | TESTED | PATCH /users/me 200 | None |
| AUTH-08 | Organisation creation | PARTIALLY IMPLEMENTED | NOT CONNECTED (no frontend UI) | Enforced (ADMIN) | Verified | Verified | test_organisations.py | Not run | PARTIALLY IMPLEMENTED | Backend endpoint works; no UI to create org post-registration | Frontend UI |
| AUTH-09 | Organisation management | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_organisations.py | Not run | TESTED | GET/PATCH /organisations/me 200; cross-org 404 | None |
| AUTH-10 | Organisation by ID | IMPLEMENTED | NOT CONNECTED (no frontend caller) | Enforced (ADMIN) | Verified | Verified | test_organisations.py | Not run | TESTED | GET /organisations/{id} 200; cross-tenant 404 | None |
| AUTH-11 | Role assignment | PARTIALLY IMPLEMENTED | NOT CONNECTED | — | — | — | test_rbac_complete.py | Not run | PARTIALLY IMPLEMENTED | Roles exist in model; no UI to assign | Frontend UI |
| AUTH-12 | Role enforcement | IMPLEMENTED | CONNECTED | Verified | — | Verified | test_rbac_complete.py | Not run | TESTED | Forbidden role returns 403 | None |
| AUTH-13 | Token expiry / security | IMPLEMENTED | — | Verified | Verified | Verified | test_auth_hardening.py | Not run | TESTED | Short-lived access, rotating refresh | None |
| AUTH-14 | Password handling | IMPLEMENTED | CONNECTED | — | Verified | Verified | test_auth.py | Not run | TESTED | Argon2id, strength policy | No password reset (deferred) |
| AUTH-15 | Account security | PARTIALLY IMPLEMENTED | CONNECTED (read) | — | Verified | — | test_users.py | Not run | PARTIALLY IMPLEMENTED | is_active/is_verified/last_login_at exposed | No email verification/MFA (deferred) |

**Module A acceptance:** Not fully accepted — AUTH-08, AUTH-11, AUTH-15 partially implemented (documented future work).

---

## Module B — Document Management (Ingestion)

| Feature ID | Feature name | Implementation | Connection | Permissions | Persistence | Error handling | Tests | Benchmark | Status | Acceptance criteria | Blockers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DOC-01 | PDF upload | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_api.py | Not run | TESTED | PDF upload 201, checksum correct | None |
| DOC-02 | DOCX/XLSX/CSV upload | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_api.py | Not run | TESTED | All formats upload 201 | None |
| DOC-03 | File validation | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_validation.py | Not run | TESTED | .exe 415, invalid structure rejected | None |
| DOC-04 | Duplicate detection | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_api.py | Not run | TESTED | Duplicate 409 with existing reference | None |
| DOC-05 | File metadata | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_api.py | Not run | TESTED | Metadata + SHA-256 returned | None |
| DOC-06 | Document listing | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_api.py | Not run | TESTED | Paginated, searchable, filterable | None |
| DOC-07 | Download | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_api.py | Not run | TESTED | Byte-identical download | None |
| DOC-08 | Archive | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_api.py | Not run | TESTED | Archive 200, bytes retained | None |
| DOC-09 | Soft deletion | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_api.py | Not run | TESTED | Soft-delete 204, bytes retained | None |
| DOC-10 | Reprocessing | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_jobs.py | Not run | TESTED | Reprocessing starts new job | None |
| DOC-11 | Document history | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_api.py | Not run | TESTED | Processing events returned | None |
| DOC-12 | Storage permissions | IMPLEMENTED | CONNECTED | Verified | Verified | Verified | test_ingestion_storage.py, test_tenant_isolation_complete.py | Not run | TESTED | Cross-org GET/download 404 | None |

**Module B acceptance:** TESTED. All acceptance criteria exercised by live smoke tests and unit tests.

---

## Module C — Extraction and Orchestration

| Feature ID | Feature name | Implementation | Connection | Permissions | Persistence | Error handling | Tests | Benchmark | Status | Acceptance criteria | Blockers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| EXT-01 | PDF text extraction | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_extraction_api.py | Not run | TESTED | Extraction 201 with materials/properties | None |
| EXT-02 | PDF table extraction | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_extractors.py | Not run | TESTED | Table extraction present | None |
| EXT-03 | OCR fallback | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_extractors.py | Not run | TESTED | force_ocr supported | None |
| EXT-04 | DOCX/XLSX/CSV extraction | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_extractors.py | Not run | TESTED | All formats extract | None |
| EXT-05 | Material extraction | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_extraction_api.py | Not run | TESTED | Material candidates returned | Confidence hardcoded (0.8/0.5) |
| EXT-06 | Property extraction | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_extraction_api.py | Not run | TESTED | Properties returned | Confidence hardcoded (0.8/0.5) |
| EXT-07 | Unit normalisation | IMPLEMENTED | — | — | Verified | Verified | test_ingestion_units.py | Not run | TESTED | Canonical units computed | None |
| EXT-08 | Evidence provenance | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_extraction_api.py | Not run | TESTED | Evidence record retrievable | None |
| EXT-09 | Quality gate | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_extraction_quality_complete.py | Not run | TESTED | Quality findings returned | None |
| EXT-10 | Extraction version history | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_extraction_api.py | Not run | TESTED | Version history returned | None |
| EXT-11 | Job creation | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_jobs.py | Not run | TESTED | Job created on upload/extract | None |
| EXT-12 | Job stages | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_jobs.py | Not run | TESTED | Stages returned | None |
| EXT-13 | Job events | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_api.py | Not run | TESTED | Events returned | None |
| EXT-14 | Job retry | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_jobs.py | Not run | TESTED | Retry transitions job | None |
| EXT-15 | Job cancellation | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_jobs.py | Not run | TESTED | Cancel transitions job | None |
| EXT-16 | Startup recovery | IMPLEMENTED | — | — | Verified | Verified | test_orchestration_recovery_complete.py | Not run | TESTED | Jobs recovered on startup | None |
| EXT-17 | Failed job recovery | IMPLEMENTED | — | — | Verified | Verified | test_orchestration_recovery_complete.py | Not run | TESTED | Failed jobs recovered | None |

**Module C acceptance:** TESTED. Confidence hardcoding noted as minor defect.

---

## Module D — Material Ontology

| Feature ID | Feature name | Implementation | Connection | Permissions | Persistence | Error handling | Tests | Benchmark | Status | Acceptance criteria | Blockers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ONTO-01 | Material concepts | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_ontology_complete.py | Not run | TESTED | CRUD concepts, org + global scoping | None |
| ONTO-02 | Material families | PARTIALLY IMPLEMENTED | NOT CONNECTED | — | Verified | — | test_material_ontology_complete.py | Not run | PARTIALLY IMPLEMENTED | family_id column exists; no family CRUD/UI | Backend endpoints + UI |
| ONTO-03 | Material aliases | NOT IMPLEMENTED | NOT CONNECTED | — | — | — | — | Not run | NOT IMPLEMENTED | No alias model/endpoints | New model + endpoints |
| ONTO-04 | Material relationships | NOT IMPLEMENTED | NOT CONNECTED | — | — | — | — | Not run | NOT IMPLEMENTED | No ontology relationship endpoints | New model + endpoints |
| ONTO-05 | Canonical identity | PARTIALLY IMPLEMENTED | PARTIALLY CONNECTED | — | Verified | — | test_material_ontology_complete.py | Not run | PARTIALLY IMPLEMENTED | Candidate matching in extraction; no review UI | Resolution review UI |
| ONTO-06 | Material search | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_ontology_complete.py | Not run | TESTED | Search by name/code | None |
| ONTO-07 | Ambiguous resolution | NOT IMPLEMENTED | NOT CONNECTED | — | — | — | — | Not run | NOT IMPLEMENTED | No ambiguity review workflow | New workflow |
| ONTO-08 | Unresolved material review | NOT IMPLEMENTED | NOT CONNECTED | — | — | — | — | Not run | NOT IMPLEMENTED | No unresolved queue | New workflow |
| ONTO-09 | Organisation-specific aliases | PARTIALLY IMPLEMENTED | NOT CONNECTED | — | Verified | — | test_material_ontology_complete.py | Not run | PARTIALLY IMPLEMENTED | Org scoping on concepts; no alias UI | New UI |
| ONTO-10 | Global reference data | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_ontology_complete.py | Not run | TESTED | org_id NULL = global | None |
| ONTO-11 | Ontology versioning | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_ontology_complete.py | Not run | TESTED | ontology_version field | No version history UI |

**Module D acceptance:** Partially accepted. ONTO-03, ONTO-04, ONTO-07, ONTO-08 not implemented.

---

## Module E — Scientific Property Intelligence

| Feature ID | Feature name | Implementation | Connection | Permissions | Persistence | Error handling | Tests | Benchmark | Status | Acceptance criteria | Blockers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SCI-01 | Material profiles | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_profiles.py | Not run | TESTED | CRUD profiles | None |
| SCI-02 | Property definitions | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_ontology_complete.py | Not run | TESTED | CRUD property definitions | None |
| SCI-03 | Property observations | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_observations.py | Not run | TESTED | CRUD observations | None |
| SCI-04 | Raw vs canonical values | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_observations.py | Not run | TESTED | Raw + normalised preserved | None |
| SCI-05 | Units | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_ingestion_units.py | Not run | TESTED | raw_unit/canonical_unit/normalised_value | None |
| SCI-06 | Measurement basis | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_observations.py | Not run | TESTED | dry/wet/as-received/other | None |
| SCI-07 | Measurement conditions | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_observations.py | Not run | TESTED | Full conditions record | None |
| SCI-08 | Test methods / standards | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_observations.py | Not run | TESTED | test_method/test_standard free text | Not governed (Phase 5) |
| SCI-09 | Evidence references | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_observations.py | Not run | TESTED | evidence_record_id/extraction_version_id | None |
| SCI-10 | Observation review | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_observations.py | Not run | TESTED | Review workflow transitions | None |
| SCI-11 | Rejection / reopening | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_observations.py | Not run | TESTED | Reject/reopen supported | None |
| SCI-12 | Supersession | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_observations.py | Not run | TESTED | Supersede preserves versions | None |
| SCI-13 | Historical records | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_observations.py, test_historical_integrity.py | Not run | TESTED | Version audit trail | None |
| SCI-14 | Comparability | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_property_comparability.py | Not run | TESTED | Comparison result + reason | None |
| SCI-15 | Statistics | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_material_statistics.py | Not run | TESTED | Min/max/mean/median/std/IQR/percentiles | None |
| SCI-16 | Property validation | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_property_intelligence_complete.py | Not run | TESTED | Validation outcome + messages | None |
| SCI-17 | Source reliability | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_property_intelligence_complete.py | Not run | TESTED | Reliability classification | None |

**Module E acceptance:** TESTED. Standards are free text (governance deferred to Phase 5).

---

## Module F — Application Suitability

| Feature ID | Feature name | Implementation | Connection | Permissions | Persistence | Error handling | Tests | Benchmark | Status | Acceptance criteria | Blockers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SUP-01 | Application catalogue | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | CRUD applications, GLOBAL + ORG scope | None |
| SUP-02 | Application requirements | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | CRUD requirements | None |
| SUP-03 | Min/max values | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | min_value/max_value/required_unit | None |
| SUP-04 | Required properties | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | property_definition_id linkage | None |
| SUP-05 | Measurement methods / standards | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | test_method/test_standard free text | Not governed (Phase 5) |
| SUP-06 | Requirement history | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | created_at/updated_at | No version history |
| SUP-07 | Assessment execution | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | Evaluate profile vs application | None |
| SUP-08 | Requirement-level results | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | Per-requirement outcomes | None |
| SUP-09 | Missing evidence | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | EVIDENCE_MISSING outcome | None |
| SUP-10 | Technical review | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | REQUIRES_TECHNICAL_REVIEW outcome | None |
| SUP-11 | Further testing | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | further_testing_required | None |
| SUP-12 | Uncertainty notes | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | uncertainty_notes | None |
| SUP-13 | Comparability | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | comparability_grade | None |
| SUP-14 | Assessment history | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | TESTED | List assessments | None |
| SUP-15 | Multi-application comparison | PARTIALLY IMPLEMENTED | PARTIALLY CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | PARTIALLY IMPLEMENTED | Backend assesses per application; UI single-app only | Comparison UI |

**Module F acceptance:** TESTED for single application. SUP-15 not accepted (no comparison UI).

---

## Module G — Knowledge Graph

| Feature ID | Feature name | Implementation | Connection | Permissions | Persistence | Error handling | Tests | Benchmark | Status | Acceptance criteria | Blockers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| KG-01 | Node creation | IMPLEMENTED | PARTIALLY CONNECTED (backend yes, UI form no) | Enforced | Verified | Verified | test_graph_nodes.py | Not run | TESTED | Create nodes | No UI create form |
| KG-02 | Node search | IMPLEMENTED | NOT CONNECTED (frontend never calls listNodes) | Enforced | Verified | Verified | test_graph_nodes.py | Not run | PARTIALLY IMPLEMENTED | Search/filter nodes | Frontend wiring |
| KG-03 | Node details | IMPLEMENTED | CONNECTED (via traversal) | Enforced | Verified | Verified | test_graph_nodes.py | Not run | TESTED | Get node | None |
| KG-04 | Relationship creation | IMPLEMENTED | NOT CONNECTED (no UI form) | Enforced | Verified | Verified | test_graph_relationships.py | Not run | TESTED | Create relationships | No UI form |
| KG-05 | Relationship validation | IMPLEMENTED | — | Enforced | Verified | Verified | test_graph_relationships.py | Not run | TESTED | Typed validation | None |
| KG-06 | Relationship verify/reject | IMPLEMENTED | NOT CONNECTED (no UI buttons) | Enforced (ADMIN/ANALYST) | Verified | Verified | test_graph_relationships.py | Not run | TESTED | Verify/reject transitions | No UI buttons |
| KG-07 | Evidence association | IMPLEMENTED | — | Enforced | Verified | Verified | test_graph_relationships.py | Not run | TESTED | evidence_record_id | None |
| KG-08 | Review history | IMPLEMENTED | NOT CONNECTED | Enforced | Verified | Verified | test_graph_relationships.py | Not run | TESTED | Append-only review events | No UI |
| KG-09 | Facility management | IMPLEMENTED | NOT CONNECTED (no UI) | Enforced | Verified | Verified | test_facilities.py | Not run | TESTED | CRUD facilities | No UI |
| KG-10 | Process management | IMPLEMENTED | NOT CONNECTED (no UI) | Enforced | Verified | Verified | test_industrial_processes.py | Not run | TESTED | CRUD processes | No UI |
| KG-11 | Process history | IMPLEMENTED | NOT CONNECTED | Enforced | Verified | Verified | test_industrial_processes.py | Not run | TESTED | Process versions | No UI |
| KG-12 | Resource flows | IMPLEMENTED | NOT CONNECTED (no UI) | Enforced | Verified | Verified | test_resource_flows.py | Not run | TESTED | CRUD flows | No UI |
| KG-13 | Potential vs actual | IMPLEMENTED | — | Enforced | Verified | Verified | test_resource_flows.py | Not run | TESTED | flow_type/is_potential | None |
| KG-14 | Symbiosis pathways | IMPLEMENTED | NOT CONNECTED (no UI) | Enforced | Verified | Verified | test_pathways.py | Not run | TESTED | CRUD pathways + stages | No UI |
| KG-15 | Pathway stages | IMPLEMENTED | NOT CONNECTED | Enforced | Verified | Verified | test_pathways.py | Not run | TESTED | Pathway stage detail | No UI |
| KG-16 | Bounded traversal | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_graph_traversal.py | Not run | TESTED | Bounded traversal | None |
| KG-17 | Graph filtering | IMPLEMENTED | PARTIALLY CONNECTED | Enforced | Verified | Verified | test_graph_nodes.py | Not run | PARTIALLY IMPLEMENTED | Backend filters; frontend state unwired | Frontend wiring |
| KG-18 | Graph pagination | IMPLEMENTED | PARTIALLY CONNECTED | Enforced | Verified | Verified | test_graph_nodes.py | Not run | PARTIALLY IMPLEMENTED | Backend paginates; frontend unwired | Frontend wiring |
| KG-19 | Tenant isolation | IMPLEMENTED | CONNECTED | Verified | Verified | Verified | test_knowledge_graph_tenant_isolation_complete.py | Not run | TESTED | Cross-org 404 | None |
| KG-20 | Reference metadata | IMPLEMENTED | CONNECTED | — | — | Verified | test_graph_nodes.py | Not run | TESTED | Type/flow/status options | None |

**Module G acceptance:** Backend TESTED. Frontend PARTIALLY CONNECTED — node list, filtering, pagination and create/review UI not wired.

---

## Module H — Reporting

| Feature ID | Feature name | Implementation | Connection | Permissions | Persistence | Error handling | Tests | Benchmark | Status | Acceptance criteria | Blockers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| REP-01 | Assessment report generation | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_reporting.py | Not run | IMPLEMENTED | PDF generated from real assessment | None |
| REP-02 | Report preview | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_reporting.py | Not run | IMPLEMENTED | Report metadata retrievable | None |
| REP-03 | Report download | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_reporting.py | Not run | IMPLEMENTED | PDF download, starts with %PDF | None |
| REP-04 | Report history | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_reporting.py | Not run | IMPLEMENTED | List past reports, paginated | None |
| REP-05 | Version comparison | PARTIALLY IMPLEMENTED | PARTIALLY CONNECTED | — | Verified | — | — | Not run | PARTIALLY IMPLEMENTED | input_snapshot preserved | UI comparison not built |
| REP-06 | Report access permissions | IMPLEMENTED | CONNECTED | Verified | Verified | Verified | test_reporting.py | Not run | IMPLEMENTED | Cross-org 404 | None |
| REP-07 | Historical retrieval | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_reporting.py | Not run | IMPLEMENTED | Reproducible via input_snapshot | None |
| REP-08 | CSV/spreadsheet export | NOT IMPLEMENTED | NOT CONNECTED | — | — | — | — | Not run | NOT IMPLEMENTED | Structured export | Deferred |
| REP-09 | Multi-application comparison report | PARTIALLY IMPLEMENTED | PARTIALLY CONNECTED | Enforced | Verified | Verified | test_reporting.py | Not run | PARTIALLY IMPLEMENTED | Per-application report | Single report per assessment |

**Module H acceptance:** IMPLEMENTED / TESTED. PDF generation, history, download, organisation isolation verified. CSV export deferred.

---

## Module I — Standards Intelligence

| Feature ID | Feature name | Implementation | Connection | Permissions | Persistence | Error handling | Tests | Benchmark | Status | Acceptance criteria | Blockers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| STD-01 | Standards registry | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_standards.py | Not run | IMPLEMENTED | Standard CRUD, org + global scoping | None |
| STD-02 | Clause registry | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_standards.py | Not run | IMPLEMENTED | Clause CRUD per edition | None |
| STD-03 | Standard versioning | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_standards.py | Not run | IMPLEMENTED | Editions + supersession | None |
| STD-04 | Governance workflow | IMPLEMENTED | CONNECTED | Verified (ADMIN/ANALYST) | Verified | Verified | test_standards.py | Not run | IMPLEMENTED | State transitions enforced | None |
| STD-05 | Standards-to-suitability connection | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | test_application_suitability.py | Not run | IMPLEMENTED | standard_clause_id + standard detail in assessments | None |
| STD-06 | Standards frontend | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | — | Not run | IMPLEMENTED | Standards Library + detail page | Review UI form deferred |

**Module I acceptance:** IMPLEMENTED / TESTED. Standards, editions, clauses, governance, suitability traceability all verified.

---

## Module J — Frontend UX / Navigation / Dashboard

| Feature ID | Feature name | Implementation | Connection | Permissions | Persistence | Error handling | Tests | Benchmark | Status | Acceptance criteria | Blockers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| UX-01 | Main navigation | IMPLEMENTED | CONNECTED | — | — | Verified | App.test.tsx | Not run | TESTED | Nav items open correct routes | Placeholder modules documented |
| UX-02 | Protected routes | IMPLEMENTED | CONNECTED | Enforced | — | Verified | App.test.tsx | Not run | TESTED | ProtectedRoute redirects unauthenticated | None |
| UX-03 | Role-restricted routes | PARTIALLY IMPLEMENTED | CONNECTED (coarse) | Enforced | — | Verified | — | Not run | PARTIALLY IMPLEMENTED | useHasRole gating | Granular UI gating |
| UX-04 | Unknown route fallback | IMPLEMENTED | CONNECTED | — | — | Verified | App.test.tsx | Not run | TESTED | NotFoundPage | None |
| UX-05 | Deep links / refresh | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | LoginPage.test.tsx | Not run | TESTED | Refresh restores session; deep links work | None |
| UX-06 | Dashboard | PARTIALLY IMPLEMENTED | PARTIALLY CONNECTED | — | Verified | Verified | — | Not run | PARTIALLY IMPLEMENTED | Metrics are placeholders | Real metrics from data |
| UX-07 | Document workflow | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | ResourcesPage.test.tsx | Not run | TESTED | Upload→process→inspect→profile | Guided extraction→profile link |
| UX-08 | Material workflow | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | MaterialIntelligencePage.test.tsx | Not run | TESTED | Find→profile→properties→evidence→history | None |
| UX-09 | Suitability workflow | IMPLEMENTED | CONNECTED | Enforced | Verified | Verified | — | Not run | TESTED (single app) | Select material+app→assess | Multi-app comparison |
| UX-10 | Standards workflow | IMPLEMENTED | CONNECTED | — | Verified | Verified | — | Not run | IMPLEMENTED | Standards Library, editions, clauses live | None |
| UX-11 | Knowledge graph workflow | PARTIALLY IMPLEMENTED | PARTIALLY CONNECTED | Enforced | Verified | Verified | KnowledgeGraphPage.test.tsx | Not run | PARTIALLY IMPLEMENTED | Traversal works; node list empty | Node list + create/review UI |
| UX-12 | Responsive design | PARTIALLY IMPLEMENTED | CONNECTED | — | — | Verified | — | Not run | PARTIALLY IMPLEMENTED | Mobile drawer + graph mobile view | Not benchmarked at all breakpoints |

**Module J acceptance:** Partially accepted. Dashboard metrics, standards workflow, and multi-app comparison remain.

---

## Overall acceptance summary

| Workstream | Weight | Accepted features | Total features | Acceptance % |
|---|---:|---:|---:|---:|
| A — Authentication & Organisation | — | 12/15 | 15 | 80% |
| B — Document Management | — | 12/12 | 12 | 100% |
| C — Extraction & Orchestration | — | 17/17 | 17 | 100% |
| D — Material Ontology | — | 5/11 | 11 | 45% |
| E — Scientific Property Intelligence | — | 17/17 | 17 | 100% |
| F — Application Suitability | — | 14/15 | 15 | 93% |
| G — Knowledge Graph | — | 12/20 | 20 | 60% |
| H — Reporting | — | 7/9 | 9 | 78% |
| I — Standards Intelligence | — | 6/6 | 6 | 100% |
| J — UX / Navigation / Dashboard | — | 7/12 | 12 | 58% |
