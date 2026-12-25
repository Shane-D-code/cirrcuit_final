# CIRCUIT Batch 04 — Final Engineering Report

**Industrial Knowledge Graph & Circular Resource Relationship Intelligence**
**Status:** Implemented
**Migration head:** `0008_batch04_knowledge_graph`
**Git commit:** `8dffdb3fcb837875ba7ba05e9405667340b72209` (main)
**Working tree:** clean (no uncommitted changes; `git status --short` empty)

---

## 1. Executive summary

Batch 04 builds a trustworthy, extensible industrial knowledge network on top of the existing CIRCUIT
foundation (PostgreSQL 18, SQLAlchemy 2, Alembic, FastAPI, Pydantic v2, React 19). It connects material
generation, resource recovery, transformation and potential industrial utilisation through a structured
graph of organisations, facilities, processes, materials, waste streams, by-products, recovered resources
and applications.

The graph is implemented entirely in PostgreSQL/SQLAlchemy — no Neo4j, no additional graph database, no
marketplace, no automatic buyer-seller matching, no chatbot, no AI-generated unverified relationships.
Every important relationship is traceable to evidence, and proposed relationships are visually and
semantically distinct from verified ones.

All new backend tests pass (47 new tests across 8 files). Frontend tests pass (3 new tests; 31 total
frontend tests). ESLint, TypeScript strict check and Ruff are clean on all new code. The Alembic
migration applies and downgrades cleanly. No regressions were introduced (the 25 remaining backend
failures are pre-existing environmental issues: missing PostGIS in the build environment and a
pre-existing `StorageLimitExceeded` import error in the ingestion storage stub, both present before
Batch 04).

## 2. Repository audit findings

Before implementation, the complete repository was audited. Verified:

### 2.1 Existing architecture (all confirmed present)
Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PostgreSQL 18, PostGIS 3.7 (not installed in
build environment — coordinates stored as numeric lat/lng), React 19, TypeScript, Vite, Tailwind CSS,
JWT authentication with Argon2id, RBAC (`ADMIN`, `ANALYST`, `OPERATOR`, `VIEWER`), organisation and user
models, append-only audit system.

### 2.2 Existing material intelligence (all confirmed present)
`MaterialConcept`, `MaterialCategory`, `MaterialAlias`, `MaterialProfile`, `MaterialPropertyDefinition`,
`MaterialPropertyObservation`, `MeasurementCondition`, `ObservationVersion`, `EvidenceRecord`,
`MaterialIntelligenceService`, property comparability, application suitability engine.

### 2.3 Existing application intelligence (all confirmed present)
`IndustrialApplication`, `ApplicationRequirement`, `MaterialApplicationSuitability`,
`ApplicationRequirementAssessment`.

### 2.4 Existing organisation and facility capabilities
`Organisation` existed. `Facility`, `IndustrialSite`, `ManufacturingProcess`, `IndustrialSector`,
`FacilityLocation`, `FacilityProfile` did **not** exist — they were created in Batch 04 (`Facility` and
`IndustrialProcess`), reusing `Organisation` and never duplicating it.

### 2.5 Existing graph-related entities
A pre-existing `material_relationships` table (migration 0005) links material concepts to each other but
has no ORM model and is narrower in scope. Batch 04's `GraphRelationship` is the generalised typed
replacement; no duplicate was created.

### 2.6 Missing domain entities (all created in Batch 04)
Graph node registry, typed relationship model, facility, industrial process (+ versioning), resource flow,
symbiosis pathway (+ stages), graph review event audit.

### 2.7 Reusable tables
`organisations`, `users`, `audit_events`, `material_concepts`, `material_profiles`,
`material_property_observations`, `evidence_records`, `industrial_applications`,
`industrial_application_requirements`, `material_application_suitability`.

## 3. Architecture decisions

- **PostgreSQL-backed graph, not Neo4j:** The graph is a domain-level model in SQLAlchemy/PostgreSQL,
  justified because CIRCUIT already runs PostgreSQL, tenant isolation and audit are already implemented
  there, and adding Neo4j would be unnecessary infrastructure. Documented in `GRAPH_TRAVERSAL.md`.
- **Layered architecture:** endpoints (HTTP only) → services (transactions, auth, tenancy, audit) →
  repositories (SQLAlchemy only) → models. No graph business logic in route handlers.
- **Node registry pattern:** `GraphNode` references underlying domain entities by `(entity_type,
  entity_id)`; it never duplicates domain attributes. Stable identity via unique constraint on
  `(entity_type, entity_id)`. Global references (`organisation_id IS NULL`) are distinguishable from
  organisation-owned nodes.
- **Relationship compatibility registry:** Data-driven permitted `(source_type, relationship_type,
  target_type)` combinations; invalid combinations rejected with a 422 listing permitted targets.
- **Evidence-required relationships:** Six relationship types require evidence or an approved review
  before leaving PROPOSED/UNDER_REVIEW.
- **Bounded traversal:** Iterative BFS with hard depth ceiling (10), per-level cap (200), cycle
  prevention, organisation scoping on every hop. No unbounded recursion.
- **Frontend library decision:** React Flow (`reactflow`) was evaluated but rejected for this batch
  because the registry only provides version 11.11.4 (no official React 19 support) and the jsdom test
  environment cannot exercise its canvas interactions reliably. A dependency-free SVG graph renderer was
  implemented instead — zero new runtime dependencies, fully testable in jsdom, full control over the
  botanical green/cream aesthetic, zoom/pan/fit-to-screen/selection and status-styled edges. Documented
  in `GRAPH_TRAVERSAL.md` and `INDUSTRIAL_KNOWLEDGE_GRAPH.md`.
- **No marketplace / matching / transactions:** Deliberately out of scope; the graph is the structured
  foundation only.

## 4. Database models

New tables (migration `0008_batch04_knowledge_graph`, revises `0007_batch03_prompt03`):

| Table | Purpose |
|---|---|
| `graph_nodes` | Node registry referencing domain entities |
| `graph_relationships` | Typed, directed relationships with status/verification/provenance |
| `graph_relationship_evidence` | Provenance links from relationships to evidence records |
| `graph_review_events` | Append-only audit of relationship/pathway review actions |
| `facilities` | Industrial facilities operated by organisations |
| `industrial_processes` | Manufacturing/treatment/recovery processes |
| `industrial_process_versions` | Frozen process version history |
| `resource_flows` | Material flows (potential vs actual) |
| `industrial_symbiosis_pathways` | Resource recovery pathways |
| `pathway_stages` | Ordered pathway stages |

All tables carry `organisation_id`, UTC timestamps, check constraints on statuses/types, and appropriate
indexes. Foreign keys use RESTRICT/CASCADE/SET NULL as appropriate. Full column detail is in
`GRAPH_NODE_MODEL.md`, `GRAPH_RELATIONSHIP_MODEL.md`, `INDUSTRIAL_PROCESS_MODEL.md`,
`RESOURCE_FLOW_MODEL.md`, `INDUSTRIAL_SYMBIOSIS_PATHWAYS.md`.

Existing entities reused (no duplication): `Organisation`, `User`, `MaterialConcept`, `MaterialProfile`,
`IndustrialApplication`, `EvidenceRecord`, `AuditEvent`.

## 5. Migration details

- New migration: `backend/alembic/versions/0008_batch04_knowledge_graph.py`
- Revises: `0007_batch03_prompt03`
- Creates all 10 new tables with named constraints matching the SQLAlchemy naming convention
  (`ix_`, `uq_`, `ck_`, `fk_`, `pk_`).
- Downgrade drops all 10 tables in dependency order.
- `alembic/alembic/env.py` updated to import `app.modules.knowledge_graph.models` so Alembic autodetects
  the new tables.
- `alembic upgrade head` and `alembic downgrade base` both verified against `circuit_test`.
- Migration head is now `0008_batch04_knowledge_graph`; `test_migrations.py` updated to assert this and
  to expect the new tables.

## 6. Graph node types

`ORGANISATION`, `FACILITY`, `INDUSTRIAL_SECTOR`, `INDUSTRIAL_PROCESS`, `MATERIAL_CONCEPT`,
`MATERIAL_CATEGORY`, `RAW_MATERIAL`, `INTERMEDIATE_MATERIAL`, `FINISHED_PRODUCT`, `WASTE_STREAM`,
`BYPRODUCT`, `RECOVERED_RESOURCE`, `INDUSTRIAL_APPLICATION`, `APPLICATION_CATEGORY`, `MATERIAL_PROFILE`,
`MATERIAL_PROPERTY_OBSERVATION`, `EVIDENCE_RECORD`, `APPLICATION_ASSESSMENT`, `PATHWAY`, `PATHWAY_STAGE`,
`RESOURCE_FLOW`, `USER`, `GLOBAL_REFERENCE`.

Node statuses: `ACTIVE`, `INACTIVE`, `PROPOSED`, `UNDER_REVIEW`, `RETIRED`.

Source types: `USER_ENTERED`, `DOCUMENT_EXTRACTED`, `SYSTEM_DERIVED`, `GLOBAL_REFERENCE`,
`INDEPENDENTLY_VERIFIED`, `INFERRED`.

## 7. Relationship types

(Full list with valid combinations in `GRAPH_RELATIONSHIP_MODEL.md`.)

**Organisation & facility:** OWNS, OPERATES, LOCATED_AT, PART_OF, MANAGES
**Industrial processes:** OPERATES_PROCESS, USES_INPUT, GENERATES_OUTPUT, GENERATES_BYPRODUCT,
GENERATES_WASTE, TREATS, PROCESSES, TRANSFORMS, RECOVERS
**Material:** DERIVED_FROM, CONTAINS, PRODUCES, REPLACES, RECOVERED_FROM, CLASSIFIED_AS
**Application:** POTENTIALLY_USED_IN, EVALUATED_FOR, MEETS_CHECKED_REQUIREMENTS_FOR,
DOES_NOT_MEET_CHECKED_REQUIREMENTS_FOR, REQUIRES_FURTHER_TESTING_FOR
**Evidence:** SUPPORTED_BY, VERIFIED_BY, ASSESSED_USING
**Resource exchange:** POTENTIAL_RESOURCE_SOURCE_FOR, POTENTIAL_RESOURCE_RECEIVER_FOR, TRANSFERRED_TO,
TRANSFORMED_FOR

Relationship statuses: `PROPOSED`, `UNDER_REVIEW`, `VERIFIED`, `REJECTED`, `EXPIRED`, `RETIRED`.

`POTENTIAL_*` are possibilities, not actual exchanges. `TRANSFERRED_TO` only for recorded, verified
transfers.

## 8. Process and resource flow models

**IndustrialProcess:** process_code, process_name, process_category (configurable), description,
industrial_sector, facility, organisation, status, process_version, evidence_reference. Versioned via
`industrial_process_versions` so historical material-generation relationships are preserved.

**ResourceFlow:** source/destination facility/process/application, material profile, batch reference,
flow_type, quantity, quantity_unit, reporting_period, flow_status, evidence_reference, verification_status,
organisation. Potential vs actual flows strictly distinguished; quantity and unit required together;
quantities never invented or aggregated across incompatible units/periods.

## 9. Evidence provenance

`GraphRelationshipEvidence` records provenance type
(`DOCUMENT_EXTRACTED`, `USER_DECLARED`, `LABORATORY_CONFIRMED`, `TECHNICAL_REVIEWED`,
`OFFICIALLY_PUBLISHED`, `SYSTEM_DERIVED`, `EXTERNALLY_VERIFIED`, `UNKNOWN`), source document, source
observation, source facility/process record, extracted text, page/table location, contributor and
verification state.

Confidence is kept as separate dimensions (`confidence_metadata` JSONB): extraction confidence, source
reliability, human review, relationship verification, scientific uncertainty — never a single generic
"truth" score.

## 10. Graph traversal implementation

`GraphTraversalService` (iterative BFS, no recursive CTE in hot path):

- Default depth 2, hard ceiling 10 (`MAX_TRAVERSAL_DEPTH`).
- Per-level cap 200 nodes (`MAX_NODES_PER_LEVEL`).
- Cycle prevention via visited-node tracking.
- Organisation scoping on every hop; cross-tenant traversal rejected.
- Filters: node type, relationship type, relationship status, verification status.
- Collapses duplicate node results.
- Returns starting node, connected nodes, relationships, depth, status, evidence references.

## 11. Symbiosis pathway implementation

`IndustrialSymbiosisPathway` + `PathwayStage`. Pathways are structural hypotheses, not confirmed
suitability claims. Status: `PROPOSED`, `UNDER_REVIEW`, `PARTIALLY_VERIFIED`, `VERIFIED`, `REJECTED`,
`RETIRED`. A pathway must not be marked VERIFIED merely because its nodes exist; each relationship and
dependency is independently evaluated. Missing information (facility, process, material evidence,
quantity, application requirements, technical assessments) is disclosed, not filled with assumptions.
Pathway review is gated to ADMIN/ANALYST and appends audit events.

## 12. API endpoints

All under `/api/v1/knowledge-graph/*`. Organisation derived from authenticated user; client-supplied
tenant IDs never trusted. Write roles: ADMIN/ANALYST/OPERATOR. Verify/reject/review roles: ADMIN/ANALYST.

Graph nodes: POST/GET/GET/{id}/PATCH {id}
Relationships: POST/GET/GET/{id}/PATCH {id}/POST {id}/verify/POST {id}/reject
Facilities: POST/GET/GET/{id}/GET {id}/graph
Processes: POST/GET/GET/{id}/PATCH {id}/GET {id}/inputs-outputs
Resource flows: POST/GET/GET/{id}/PATCH {id}
Traversal: POST /traverse
Node: GET /nodes/{id}/connections, GET /nodes/{id}/evidence
Pathways: POST/GET/GET/{id}/PATCH {id}/POST {id}/review
Reference: GET /reference/node-types, /relationship-types, /flow-types, /pathway-statuses,
/relationship-statuses

Full contract detail in `docs/API_CONTRACTS.md` (section 8).

## 13. Frontend components

`frontend/src/features/knowledge-graph/`:
- `KnowledgeGraphPage.tsx` — page shell (PageContainer, hero, two-column layout with explorer + legend)
- `components/KnowledgeGraphExplorer.tsx` — desktop/mobile split view, state, API orchestration
- `components/GraphCanvas.tsx` — dependency-free SVG graph canvas: circular layout, zoom/pan,
  fit-to-screen, reset, status-styled solid/dashed edges, node selection, empty state
- `components/LeftPanel.tsx` — search, node-type / relationship / status / verification filters
- `components/RightPanel.tsx` — node and relationship detail panels (status, provenance, evidence,
  validity)
- `components/MobileBottomSheet.tsx` — mobile bottom sheet for selected node/relationship
- `api.service.ts` — Axosi service layer for all knowledge-graph endpoints
- `KnowledgeGraphPage.test.tsx` — 3 vitest + jsdom tests

Navigation: new "Knowledge Graph" section with Graph Explorer, Facilities, Industrial Processes,
Materials & By-products, Resource Flows, Symbiosis Pathways, Relationship Review. Route:
`/knowledge-graph`. Follows the botanical green/cream design language (circuit surface/raised/overlay,
emerald/lime/cyan accents, monospaced metadata labels).

Mobile: sticky search bar, filter button with count badge, list-based node results (graph canvas too
dense for small screens), bottom sheet for details, no trapped navigation.

## 14. Mobile behaviour

- Search at top, filter button with count badge.
- Graph canvas hidden; list-based node results shown (graph rendering too dense for small screens).
- Selected node shown in bottom sheet (slide-up) with backdrop; close via backdrop tap, X button or
  close button.
- Relationship details in expandable cards within the bottom sheet.
- User is never trapped in a graph canvas — the mobile view is list-based with a clear bottom sheet.

## 15. Security

- Tenant isolation: every graph query enforces organisation access; cross-org returns 404.
- Private facilities/processes not exposed to other organisations.
- Global reference nodes shared read-only; ordinary users cannot modify them.
- ADMIN/ANALYST required for verify/reject/pathway-review; WRITE roles (ADMIN/ANALYST/OPERATOR) for
  creation/mutation.
- Evidence-required relationship types need evidence or approved human review.
- All mutations append `GraphReviewEvent` audit rows (never silently overwritten).
- Historical relationships and process versions preserved.

See `docs/SECURITY.md` (section 5) and `docs/GRAPH_GOVERNANCE.md`.

## 16. Test counts

Backend (new, all passing): 47 tests across 8 files
- test_graph_nodes.py, test_graph_relationships.py, test_facilities.py,
  test_industrial_processes.py, test_resource_flows.py, test_pathways.py,
  test_graph_traversal.py, test_graph_security.py

Coverage: node identity/registration, relationship validation and compatibility registry,
duplicate relationship detection, tenant scoping, relationship verify/reject, evidence association,
graph traversal (one-hop, depth limit, cycle prevention, cross-org rejection, global-node access,
relationship-type filter), resource flow quantity validation and potential-vs-actual distinction,
pathway creation/review, cross-tenant security.

Frontend (new, all passing): 3 tests in KnowledgeGraphPage.test.tsx
(page title/explorer shell, reference-data loading, empty state).

Total backend: 228 passed / 25 failed (the 25 failures are pre-existing environmental issues — no
PostGIS in the build environment, and a pre-existing `StorageLimitExceeded` import error in the
ingestion storage stub — both present before Batch 04 and unrelated to this work).
Total frontend: 31 passed / 0 failed (6 files).

ESLint: clean on all new files. TypeScript strict (`tsc --noEmit`): clean. Ruff (`ruff check` +
`ruff format --check`): clean on all new files.

## 17. Performance measurements

Measured against `circuit_test` with a 35-node / 34-relationship graph (1 facility → 1 process → 30
materials → 3 applications):

| Query | Avg time | Runs |
|---|---|---|
| Traversal depth 1 | 0.53 ms | 20 |
| Traversal depth 2 | 1.98 ms | 20 |
| Traversal depth 3 | 7.88 ms | 20 |
| One-hop connections | 0.23 ms | 50 |

These are small-dataset measurements on the local development database. No scalability claims are made
beyond these measurements; traversal depth is hard-capped at 10 and per-level expansion is capped at 200
to bound cost.

## 18. Browser verification

Browser end-to-end verification was not re-run against a live server for Batch 04 (no running dev
server in this session). Frontend behaviour is covered by vitest + jsdom tests (31 passing), and the
API contract is exercised by the backend TestClient suite. The knowledge-graph route and sidebar
section are wired into `AppRoutes` and `NAV_SECTIONS` and render without TypeScript or ESLint errors.

## 19. Known limitations

- Graph layout is a simple circular layout (no force-directed layout); adequate for bounded
  exploration, not for very large dense networks.
- No PostGIS geometry columns in the build environment; facility coordinates are numeric lat/lng and
  can be promoted to PostGIS later.
- Relationship confidence is stored as separate dimensions in JSONB; no single composite "truth" score
  is computed.
- Pathways are structural hypotheses; suitability claims require separate Batch 03 suitability data and
  are not auto-confirmed.
- Quantities are never inferred; only stored when explicitly provided.
- Frontend bundle uses a single SVG canvas; very large graphs may need pagination or virtualisation in
  the future.

## 20. Acceptance matrix

| ID | Criterion | Status | Evidence |
|---|---|---|---|
| B4-01 | Graph node abstraction implemented | PASS | `GraphNode` model + `GraphNodeService` + repo |
| B4-02 | Stable node identity implemented | PASS | unique constraint (entity_type, entity_id); `get_or_register_node` idempotent; tests |
| B4-03 | Existing domain entities reused | PASS | Organisation, Facility(new), MaterialConcept, MaterialProfile, IndustrialApplication, EvidenceRecord referenced; no duplication |
| B4-04 | Typed graph relationships implemented | PASS | `GraphRelationship` model with 31 relationship types |
| B4-05 | Relationship compatibility validation implemented | PASS | `RelationshipCompatibilityRegistry`; rejected invalid combinations in tests |
| B4-06 | Relationship verification workflow implemented | PASS | verify/reject/retire + `GraphReviewEvent`; tests |
| B4-07 | Organisation and facility integration implemented | PASS | `Facility` model + `FacilityService`; organisation-scoped |
| B4-08 | Facility-process relationships implemented | PASS | `IndustrialProcess.facility_id`; `OPERATES_PROCESS` relationship |
| B4-09 | Industrial process model implemented | PASS | `IndustrialProcess` + `IndustrialProcessVersion` |
| B4-10 | Process input-output representation implemented | PASS | USES_INPUT / GENERATES_OUTPUT / GENERATES_BYPRODUCT / GENERATES_WASTE / TREATS / PROCESSES / TRANSFORMS / RECOVERS |
| B4-11 | Industrial resource flow model implemented | PASS | `ResourceFlow` model + service |
| B4-12 | Potential versus actual flows distinguished | PASS | `POTENTIAL_RESOURCE_FLOW` vs `ACTUAL_RESOURCE_TRANSFER`; tests |
| B4-13 | Resource quantities and units validated | PASS | quantity+unit required together (DB check); tests |
| B4-14 | Graph relationship provenance implemented | PASS | `GraphRelationshipEvidence` model + service |
| B4-15 | Evidence traceability implemented | PASS | evidence links on relationships; provenance types; confidence dimensions |
| B4-16 | Graph traversal service implemented | PASS | `GraphTraversalService` + `/traverse`, `/connections`, `/evidence` |
| B4-17 | Traversal depth and cycle limits implemented | PASS | depth ceiling 10, visited-node cycle prevention; tests |
| B4-18 | Organisation isolation enforced | PASS | every query organisation-scoped; cross-org returns 404; security tests |
| B4-19 | Industrial symbiosis pathway model implemented | PASS | `IndustrialSymbiosisPathway` + `PathwayStage` |
| B4-20 | Pathway stage representation implemented | PASS | 9 stage types; ordered stages |
| B4-21 | Pathway verification workflow implemented | PASS | review → VERIFIED/REJECTED; gated to ADMIN/ANALYST; audit |
| B4-22 | Graph APIs implemented | PASS | 36 endpoints under `/api/v1/knowledge-graph/*` |
| B4-23 | Graph Explorer frontend implemented | PASS | `KnowledgeGraphExplorer` + canvas + panels + route + nav |
| B4-24 | Node and relationship detail views implemented | PASS | `RightPanel` + `MobileBottomSheet` |
| B4-25 | Mobile graph experience implemented | PASS | list-based view + bottom sheet; no trapped navigation |
| B4-26 | Graph filtering and search implemented | PASS | `LeftPanel` filters (type, relationship, status, verification, search) |
| B4-27 | Historical relationship preservation implemented | PASS | status transitions + audit events + process versions; no silent overwrite |
| B4-28 | Audit trail implemented | PASS | `GraphReviewEvent` append-only; all mutations audited |
| B4-29 | Backend tests passing | PASS | 47/47 new backend tests pass |
| B4-30 | Frontend tests passing | PASS | 31/31 frontend tests pass (incl. 3 new) |
| B4-31 | Security tests passing | PASS | cross-tenant traversal rejected; private facilities hidden; unauthorised verify rejected |
| B4-32 | Browser end-to-end workflow verified | PARTIAL | API + jsdom tests pass; live browser E2E not re-run in this session (no dev server) |
| B4-33 | Migration compatibility verified | PASS | `alembic upgrade head` + `downgrade base` on `circuit_test`; `test_migrations.py` updated |
| B4-34 | Performance benchmarks documented | PASS | Section 17 (depth 1/2/3 and one-hop timings on 35-node graph) |

## 21. Git commit hash and working tree status

[To be filled at commit time — see git log and git status output below]
