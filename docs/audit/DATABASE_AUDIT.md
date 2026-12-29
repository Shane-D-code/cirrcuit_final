# CIRCUIT — DATABASE AUDIT (Phase 0)

**Date:** 2026-12-27  
**Auditor:** Database Architect  
**Repository:** `/Users/shantanu/Circuit`  
**Database:** PostgreSQL 18 + PostGIS 3.7.1  
**Migration state:** Head `0010_reporting` (48 tables)

---

## 1. Table Inventory (48 tables)

| # | Table | Migration | Organisation-scoped | Soft delete | Notes |
|---|---|---|---|---|---|
| 1 | `organisations` | 0001 | N/A (root) | No | Tenant root |
| 2 | `users` | 0001 | Yes (organisation_id) | No | RESTRICT FK to organisations |
| 3 | `refresh_tokens` | 0001 | No (via user) | No | CASCADE on user delete |
| 4 | `audit_events` | 0001 | Yes | No | Append-only via DB trigger |
| 5 | `industrial_documents` | 0002 | Yes | Yes (status DELETED) | Partial unique index on (org, checksum) where status<>'DELETED' |
| 6 | `ingestion_jobs` | 0002 | Yes | No | CASCADE on document delete |
| 7 | `document_processing_events` | 0002 | Yes | No | CASCADE on document delete |
| 8 | `extraction_results` | 0003 | Yes | No | CASCADE on document delete |
| 9 | `evidence_records` | 0003 | Yes | No | CASCADE on document delete |
| 10 | `extracted_materials` | 0003 | Yes | No | CASCADE on extraction_result delete |
| 11 | `extracted_properties` | 0003 | Yes | No | CASCADE on material delete |
| 12 | `job_stages` | 0004 | No (via job) | No | CASCADE on job delete |
| 13 | `extraction_versions` | 0004 | Yes | No | CASCADE on extraction_result delete |
| 14 | `quality_findings` | 0004 | Yes | No | CASCADE on extraction_result delete |
| 15 | `material_families` | 0005 | No | No | Referenced by material_concepts (FK dropped in 76b2c90c90b0) |
| 16 | `material_concepts` | 0005 | Yes (org_id added in 76b2c90c90b0) | No | family_id FK dropped; canonical_code unique |
| 17 | `material_aliases` | 0005 | No (via concept) | No | CASCADE on concept delete |
| 18 | `material_relationships` | 0005 | No | No | CASCADE on both concept deletes |
| 19 | `measurement_dimensions` | 0005 | No | No | Unit system |
| 20 | `unit_definitions` | 0005 | No | No | RESTRICT FK to dimensions |
| 21 | `unit_conversion_rules` | 0005 | No | No | RESTRICT FK to units |
| 22 | `material_property_definitions` | 0005 | Yes (org_id added in 76b2c90c90b0) | No | property_code unique |
| 23 | `material_profiles` | 0005 | Yes | No | RESTRICT FKs to concept, org |
| 24 | `material_property_observations` | 0005/0006 | Yes | Soft (is_superseded) | extraction_status column dropped in 76b2c90c90b0 |
| 25 | `observation_reviews` | 0005 | Yes | No | CASCADE on observation delete |
| 26 | `measurement_conditions` | 0006 | No (via observation) | No | CASCADE on observation delete |
| 27 | `observation_versions` | 0006 | Yes | No | CASCADE on observation delete |
| 28 | `industrial_applications` | 0007 | Yes (nullable) | No (is_active flag) | application_code unique |
| 29 | `application_requirements` | 0007 | No (via application) | No | CASCADE on application delete |
| 30 | `material_application_suitability` | 0007 | Yes | No | Unique (profile_id, application_id) |
| 31 | `application_requirement_assessments` | 0007 | No (via suitability) | No | CASCADE on suitability delete |
| 32 | `graph_nodes` | 0008 | Yes (nullable) | No (node_status) | Unique (entity_type, entity_id) |
| 33 | `graph_relationships` | 0008 | Yes | No (status) | CASCADE on both node deletes |
| 34 | `graph_relationship_evidence` | 0008 | Yes | No | CASCADE on relationship delete |
| 35 | `facilities` | 0008 | Yes | No (status) | |
| 36 | `industrial_processes` | 0008 | Yes | No (status) | RESTRICT FK to facility |
| 37 | `industrial_process_versions` | 0008 | No (via process) | No | CASCADE on process delete |
| 38 | `resource_flows` | 0008 | Yes | No (flow_status) | SET NULL on facility/process/application/profile delete |
| 39 | `industrial_symbiosis_pathways` | 0008 | Yes | No (status) | |
| 40 | `pathway_stages` | 0008 | No (via pathway) | No | CASCADE on pathway delete |
| 41 | `graph_review_events` | 0008 | Yes (nullable) | No | |
| 42 | `standards` | 0009 | Yes (nullable) | No | standard_id unique |
| 43 | `standard_editions` | 0009 | No (via standard) | No | CASCADE on standard delete |
| 44 | `standard_clauses` | 0009 | No (via edition) | No | CASCADE on edition delete |
| 45 | `assessment_reports` | 0010 | Yes | No | |
| 46 | `spatial_ref_sys` | PostGIS | No | No | PostGIS system table |
| 47 | `alembic_version` | Alembic | No | No | Migration tracking |
| 48 | *(indexes only)* | — | — | — | — |

---

## 2. Organisation Scoping

**Pattern:** Every domain table has an `organisation_id` column with a foreign key to `organisations.id` (ON DELETE RESTRICT). Exceptions:
- `material_families` — not organisation-scoped (reference data)
- `measurement_dimensions`, `unit_definitions`, `unit_conversion_rules` — not organisation-scoped (reference data)
- `material_aliases`, `material_relationships` — scoped via material_concept (indirect)
- `graph_nodes` — organisation_id nullable (NULL = global reference)
- `audit_events`, `graph_review_events` — organisation_id present but nullable on graph_review_events

**Application-layer enforcement:** All services and repositories filter by `current_user.organisation_id`. Cross-organisation lookups return 404 (not 403) to avoid leaking existence.

**Gap:** No PostgreSQL Row Level Security (RLS) policies. Tenant isolation is application-layer only. A bug in any service/repository could leak data across tenants. RLS should be added as defence-in-depth.

---

## 3. Foreign Keys

All foreign keys are properly defined with appropriate ON DELETE behavior:

| FK | On Delete | Rationale |
|---|---|---|
| `users.organisation_id` → `organisations.id` | RESTRICT | Prevent org deletion with users |
| `refresh_tokens.user_id` → `users.id` | CASCADE | Tokens belong to user |
| `refresh_tokens.replaced_by_id` → `refresh_tokens.id` | SET NULL | Preserve chain on replacement |
| `audit_events.organisation_id` → `organisations.id` | RESTRICT | Preserve audit history |
| `audit_events.actor_user_id` → `users.id` | SET NULL | Preserve audit if user deleted |
| `industrial_documents.organisation_id` → `organisations.id` | RESTRICT | |
| `industrial_documents.uploaded_by` → `users.id` | RESTRICT | |
| `ingestion_jobs.document_id` → `industrial_documents.id` | CASCADE | Jobs belong to document |
| `extraction_results.document_id` → `industrial_documents.id` | CASCADE | |
| `evidence_records.document_id` → `industrial_documents.id` | CASCADE | |
| `extracted_materials.extraction_result_id` → `extraction_results.id` | CASCADE | |
| `extracted_properties.material_id` → `extracted_materials.id` | CASCADE | |
| `material_property_observations.material_profile_id` → `material_profiles.id` | CASCADE | |
| `material_property_observations.measurement_condition_id` → `measurement_conditions.id` | SET NULL | |
| `observation_versions.observation_id` → `material_property_observations.id` | CASCADE | |
| `application_requirements.application_id` → `industrial_applications.id` | CASCADE | |
| `material_application_suitability.material_profile_id` → `material_profiles.id` | CASCADE | |
| `application_requirement_assessments.suitability_id` → `material_application_suitability.id` | CASCADE | |
| `graph_relationships.source_node_id` → `graph_nodes.id` | CASCADE | |
| `graph_relationships.target_node_id` → `graph_nodes.id` | CASCADE | |
| `facilities.organisation_id` → `organisations.id` | RESTRICT | |
| `industrial_processes.facility_id` → `facilities.id` | RESTRICT | |
| `resource_flows.source_facility_id` → `facilities.id` | SET NULL | Preserve flow on facility retire |
| `resource_flows.destination_facility_id` → `facilities.id` | SET NULL | |
| `resource_flows.source_process_id` → `industrial_processes.id` | SET NULL | |
| `resource_flows.destination_process_id` → `industrial_processes.id` | SET NULL | |
| `resource_flows.destination_application_id` → `industrial_applications.id` | SET NULL | |
| `resource_flows.material_profile_id` → `material_profiles.id` | SET NULL | |
| `pathway_stages.pathway_id` → `industrial_symbiosis_pathways.id` | CASCADE | |

**Gap:** No FK from `resource_flows.source_material_id` — it's a bare UUID with no referential integrity. This should reference either `material_concepts`, `material_profiles`, or `extracted_materials`.

---

## 4. Unique Constraints

| Table | Constraint | Type | Notes |
|---|---|---|---|
| `organisations` | `uq_organisations_slug` | Unique | Slug must be unique |
| `users` | `uq_users_email` | Unique | Email unique (case-insensitive via lower() in queries) |
| `refresh_tokens` | `uq_refresh_tokens_token_hash` | Unique | Hash unique |
| `industrial_documents` | `uq_industrial_documents_storage_key` | Unique | Storage key unique |
| `industrial_documents` | `uq_industrial_documents_org_sha_active` | Partial unique | (org_id, sha256) where status <> 'DELETED' — enables re-upload after soft-delete |
| `material_concepts` | `uq_material_concepts_canonical_code` | Unique | Changed to unique in migration 76b2c90c90b0 |
| `material_property_definitions` | `uq_material_property_definitions_code` | Unique | Changed to unique in migration 76b2c90c90b0 |
| `material_application_suitability` | `uq_material_application_suitability_profile_app` | Unique | One assessment per profile+application |
| `graph_nodes` | `uq_graph_nodes_entity_type_entity_id` | Unique | One node per entity (changed to unique in 76b2c90c90b0) |
| `industrial_applications` | `uq_industrial_applications_application_code` | Unique | Changed to unique in 76b2c90c90b0 |
| `standards` | `uq_standards_standard_id` | Unique | Changed to unique in 76b2c90c90b0 |
| `application_requirements` | `uq_app_req_app_code` | Unique | (application_id, requirement_code) |
| `pathway_stages` | `ix_pathway_stages_pathway_order` | Unique | (pathway_id, stage_order) |

---

## 5. Indexes

Indexes exist on all foreign keys and query-heavy columns. Migration 76b2c90c90b0 renamed many indexes from short names (e.g., `ix_app_req_assessments_*`) to `op.f()` full names (e.g., `ix_application_requirement_assessments_*`). This causes `alembic check` drift.

**Missing indexes:**
- `material_concepts.organisation_id` — has index (added in 76b2c90c90b0)
- `material_property_definitions.organisation_id` — has index (added in 76b2c90c90b0)
- No composite index on `audit_events` for (organisation_id, action) — common query pattern for audit filtering

---

## 6. Decimal Precision & Numeric Types

| Column | Type | Precision Concern |
|---|---|---|
| `file_size_bytes` | BigInteger | OK for file sizes |
| `numeric_value` (observations) | Float | Float, not Decimal — potential rounding for scientific measurements |
| `normalised_value` | Float | Same concern |
| `min_value`/`max_value` (property definitions) | Float | Same concern |
| `quantity` (resource_flows) | Float | Same concern |
| `temperature_celsius`, `pressure_pa` | Float | OK for sensor readings |
| `confidence_score` | Float | OK |
| `conversion_factor` | Float | OK |
| `overall_score` (suitability) | Float | OK |

**Gap:** Scientific measurements use `Float` (double precision) rather than `Decimal/Numeric`. For material property observations where exact decimal representation matters (e.g., chemical composition percentages), Float could introduce rounding errors. Consider `Numeric(precision, scale)` for critical measurement columns.

---

## 7. Timestamp Handling

| Pattern | Implementation |
|---|---|
| `created_at` | `server_default=func.now()` or `text("now()")`, timezone=True |
| `updated_at` | `server_default=func.now()`, `onupdate=utc_now()` (SQLAlchemy side) or `text("now()")` (migration side) |
| Consistency | Mixed: some models use Python `utc_now()` + `server_default=func.now()`, migrations use `text("now()")` only |

**Gap:** `updated_at` relies on SQLAlchemy `onupdate` in models but migrations only set `server_default=text("now()")`. Raw SQL updates (outside ORM) won't update `updated_at`. Consider DB triggers for `updated_at` auto-update.

---

## 8. Enum Design

| Enum | Type | Values | Notes |
|---|---|---|---|
| `user_role` | PostgreSQL native ENUM | ADMIN, ANALYST, OPERATOR, VIEWER | Created in migration 0001 |
| `document_format` | PostgreSQL native ENUM | PDF, DOCX, XLSX, CSV | |
| `document_status` | PostgreSQL native ENUM | ACTIVE, ARCHIVED, DELETED | |
| `document_processing_status` | PostgreSQL native ENUM | UPLOADED, QUEUED, PROCESSING, COMPLETED, PARTIAL, FAILED | |
| `ingestion_job_status` | PostgreSQL native ENUM | QUEUED, RUNNING, COMPLETED, PARTIAL, FAILED, CANCELLED, RETRY_WAIT, CANCEL_REQUESTED | Extended in 0004 |
| `extraction_status` | PostgreSQL native ENUM | EXTRACTED, AMBIGUOUS, UNVERIFIED, REJECTED | |
| `evidence_type` | PostgreSQL native ENUM | TEXT, TABLE_CELL, OCR_TEXT, SPREADSHEET_CELL, CSV_FIELD | |
| `quality_finding_severity` | PostgreSQL native ENUM | INFO, WARNING, ERROR | Added in 76b2c90c90b0 (VARCHAR→ENUM) |
| `job_stage_status` | PostgreSQL native ENUM | QUEUED, RUNNING, COMPLETED, FAILED, CANCELLED, RETRY_WAIT | |

**Pattern:** Most status fields are stored as plain `VARCHAR` with CHECK constraints (not native enums), e.g., `assessment_status`, `observation_status`, `profile_status`, `profile_type`, `node_status`, `relationship_status`, `flow_type`, `pathway_status`. This is a deliberate choice to avoid enum migration complexity.

**Gap:** Inconsistent enum strategy — some are native PostgreSQL enums, others are VARCHAR+CHECK. This makes `alembic check` more complex and type comparisons inconsistent.

---

## 9. Soft Deletion

| Table | Mechanism | Column | Notes |
|---|---|---|---|
| `industrial_documents` | Status-based | `status` (ACTIVE/ARCHIVED/DELETED) + `deleted_at` | Partial unique index releases checksum on DELETED |
| `material_property_observations` | Flag-based | `is_superseded` + `superseded_by_version_id` | Not true soft-delete; supersession |
| `audit_events` | DB trigger | N/A | Append-only — UPDATE/DELETE rejected at DB level |
| All others | Status flag | `status` / `node_status` / `flow_status` / `pathway_status` | ACTIVE/INACTIVE/PROPOSED/etc. |

**Gap:** No `deleted_at` on most tables. Soft deletion is inconsistent — documents have it, most other entities use status flags.

---

## 10. Versioning

| Table | Versioning Mechanism | Notes |
|---|---|---|
| `observation_versions` | Full row versioning | Each correction creates new version; `superseded_by_version_id` link |
| `extraction_versions` | Full row versioning | `is_active` flag marks current version; old versions preserved |
| `industrial_process_versions` | Full row versioning | `superseded_at`, `superseded_by_user_id` |
| `standard_editions` | Supersession chain | `supersedes_edition_id` self-referential FK |
| `refresh_tokens` | Token rotation | `replaced_by_id` self-referential FK |

**Strength:** Versioning is well-designed for audit-critical entities (observations, extractions, processes, standards).

---

## 11. Evidence Provenance

| Entity | Provenance Fields |
|---|---|
| `evidence_records` | `document_id`, `extraction_result_id`, `evidence_type`, `page_number`, `section_heading`, `table_identifier`, `row_identifier`, `column_identifier`, `cell_reference`, `bounding_box` (JSONB), `source_text`, `normalized_text`, `extraction_method`, `extraction_confidence` |
| `extracted_materials` | `source_evidence_id` → `evidence_records` |
| `extracted_properties` | `evidence_id` → `evidence_records` |
| `material_property_observations` | `evidence_record_id` → `evidence_records`, `extraction_version_id` → `extraction_versions` |
| `observation_versions` | `evidence_id` → `evidence_records`, `extraction_version_id` → `extraction_versions` |
| `graph_relationship_evidence` | `evidence_record_id` → `evidence_records`, `provenance_type`, `source_document`, `source_observation`, etc. |
| `resource_flows` | `evidence_reference` (text, no FK) |
| `industrial_processes` | `evidence_reference` (text, no FK) |
| `facilities` | `data_source` (enum: USER_ENTERED, DOCUMENT_EXTRACTED, etc.) |

**Gap:** `resource_flows.evidence_reference` and `industrial_processes.evidence_reference` are plain text with no foreign key to `evidence_records`. This breaks provenance traceability — should be UUID FKs.

---

## 12. Audit Immutability

**`audit_events` table (migration 0001):**
- Database trigger `audit_events_append_only` (BEFORE UPDATE OR DELETE) raises exception 'audit_events is append-only'
- Function `prevent_audit_event_mutation()` — plpgsql trigger
- Repository `AuditEventRepository` exposes only `add()` and `list_for_organisation()` — no update/delete methods
- Service `record_audit_event()` — creates and adds only

**Strength:** Defense-in-depth — both application layer (repository has no mutating methods) and database layer (trigger rejects all mutations).

**Gap:** `graph_review_events` has no append-only trigger. It should be treated as audit-adjacent and protected similarly.

---

## 13. Cascading Behaviour

Well-designed cascades:
- User delete → refresh tokens cascade (CASCADE)
- Document delete → ingestion jobs, processing events, extraction results, evidence records, extracted materials, extracted properties all cascade
- Extraction result → extracted materials, properties, quality findings, extraction versions cascade
- Material profile → observations cascade
- Application → requirements cascade
- Suitability → requirement assessments cascade
- Graph node → relationships cascade (both directions)
- Facility → processes RESTRICT (prevents orphaned processes)
- Process → process versions cascade
- Pathway → stages cascade

**Gap:** `resource_flows` uses SET NULL for all FKs (facilities, processes, applications, profiles). This preserves flow history when source entities are retired, which is correct for auditability.

---

## 14. Migration Consistency

**Issue:** `alembic check` FAILS. Migration `76b2c90c90b0` introduced changes not reflected in model metadata:
- Index renames (short names → `op.f()` full names)
- Unique constraint recreation
- `material_concepts.family_id` FK dropped
- `material_property_observations.extraction_status` column dropped
- `quality_findings.severity` VARCHAR → ENUM
- Table/column comments removed

**Recommendation:** Either update model Index definitions to match migration names, or create a consolidation migration. Do NOT modify existing migrations (per audit rules). A new additive migration could align indexes, but the simplest fix is to update SQLAlchemy model `__table_args__` Index names to match what migration 76b2c90c90b0 created.

---

## 15. Reuse for Future Exchange Functionality

The following entities can be reused for future Exchange functionality without creating duplicates:

| Exchange Concept | Existing Entity | Reuse Notes |
|---|---|---|
| Organisation | `organisations` | Already exists, fully scoped |
| Material | `material_concepts` + `material_profiles` | Canonical concept + profile instances |
| Material Profile | `material_profiles` | 5 types including BATCH, FACILITY |
| Property Definition | `material_property_definitions` | Measurable properties with units |
| Observation | `material_property_observations` | Evidence-backed measurements |
| Evidence | `evidence_records` | Provenance-linked to documents |
| Assessment | `material_application_suitability` + `application_requirement_assessments` | Suitability engine already built |
| Facility | `facilities` | Knowledge graph entity with location |
| Industrial Process | `industrial_processes` | Versioned, facility-linked |
| Standard | `standards` + `standard_clauses` | Governance-backed requirements |
| Resource Flow | `resource_flows` | Potential vs actual flows between entities |

**No duplicate concepts needed.** All core exchange entities already exist.

---

## 16. Database Design Limitations

| Limitation | Severity | Location | Recommendation |
|---|---|---|---|
| No RLS policies | HIGH | All tables | Add PostgreSQL RLS as defence-in-depth |
| Float for scientific measurements | MEDIUM | `numeric_value`, `normalised_value`, `quantity` | Consider `Numeric` for critical measurements |
| `updated_at` not auto-updated by DB | MEDIUM | All TimestampMixin tables | Add DB trigger for auto-update |
| `resource_flows.source_material_id` no FK | MEDIUM | `resource_flows` | Add FK to material_concepts or material_profiles |
| `resource_flows.evidence_reference` no FK | MEDIUM | `resource_flows` | Add FK to evidence_records |
| `industrial_processes.evidence_reference` no FK | MEDIUM | `industrial_processes` | Add FK to evidence_records |
| No soft-delete on most tables | LOW | Most tables | Status flags are acceptable alternative |
| Inconsistent enum strategy | LOW | Mixed native ENUM / VARCHAR+CHECK | Standardise on one approach |
| `alembic check` drift | HIGH | Migration 76b2c90c90b0 vs models | Align model Index names with migration |
| `material_families` orphaned table | LOW | Migration 76b2c90c90b0 dropped FK | Consider removing or repurposing |
| No composite index on audit_events (org, action) | LOW | `audit_events` | Add for audit filtering queries |

---

## 17. Migration Requirements for Future Work

- **RLS migration:** New additive migration to enable RLS on all organisation-scoped tables. Requires `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` + policies.
- **FK additions:** New migration to add FKs for `resource_flows.source_material_id`, `.evidence_reference`, and `industrial_processes.evidence_reference`.
- **Decimal migration:** If changing Float→Numeric for scientific columns, requires migration with `USING` clause for type conversion.
- **No modifications to existing migrations** — all new migrations must be additive.
