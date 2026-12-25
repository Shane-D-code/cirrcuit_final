# Industrial Knowledge Graph — Batch 04

**Status:** Batch 04 implemented (v0.3.0)
**Scope:** A trustworthy, extensible industrial knowledge network connecting material generation,
resource recovery, transformation and potential industrial utilisation, built on the existing
PostgreSQL + SQLAlchemy foundation. No Neo4j, no marketplace, no automatic buyer-seller matching.

## 1. Objective

Build a domain-level knowledge graph using existing CIRCUIT infrastructure so users can understand how
industrial resources are generated, transformed, recovered and potentially reused through a connected,
evidence-backed industrial intelligence network.

The graph must represent what CIRCUIT actually knows — verified relationships traced to evidence, and
proposed relationships clearly distinguished from verified ones — not what it guesses.

## 2. What is not in this batch

- Marketplace, buyer/seller transactions, payments.
- Automatic supplier matching or economic optimisation.
- Transport routing, ECHO-Match, PATHFINDER, SYNERGY-OPT.
- Blockchain, chatbot, digital twin, AI-generated unverified relationships.
- Unbounded graph traversal (depth and cycle limits are enforced).
- PostGIS geometry columns (PostGIS is not available in the build environment; coordinates are stored as
  numeric latitude/longitude and can be promoted to PostGIS later).

## 3. Architecture

The graph follows the existing CIRCUIT layered pattern:

```
React feature → service (Axios) → /api/v1 endpoint → domain service → repository → SQLAlchemy → PostgreSQL
```

- **Endpoints** handle HTTP only (status codes, cookies, schemas).
- **Services** own transactions, authorisation, tenant scoping, compatibility validation and audit events.
- **Repositories** are the only place that builds SQLAlchemy statements.
- **Pydantic v2 schemas** validate input (`extra="forbid"`) and shape output separately from ORM models.
- **Tenant isolation** is derived from the authenticated user's organisation, never from client input.

New module: `app/modules/knowledge_graph/` with `models/`, `repositories/`, `services/`, `schemas/`.

## 4. Domain models

| Model | Table | Purpose |
|---|---|---|
| `GraphNode` | `graph_nodes` | Lightweight registry entry pointing at a domain entity (organisation, facility, process, material concept, profile, application, evidence record, pathway, resource flow). Never duplicates domain attributes. |
| `GraphRelationship` | `graph_relationships` | Typed, directed relationship between two graph nodes with status, verification, confidence metadata, validity period and provenance. |
| `GraphRelationshipEvidence` | `graph_relationship_evidence` | Provenance record linking a relationship to an evidence record (document extract, lab result, technical review, …). |
| `Facility` | `facilities` | Industrial site operated by an organisation, with explicit data quality (user-entered / document-extracted / independently verified / inferred). |
| `IndustrialProcess` | `industrial_processes` | Manufacturing / treatment / recovery process operated at a facility. Versioned via `industrial_process_versions`. |
| `ResourceFlow` | `resource_flows` | Material flow between source and destination entities; `POTENTIAL_RESOURCE_FLOW` vs `ACTUAL_RESOURCE_TRANSFER` strictly distinguished. |
| `IndustrialSymbiosisPathway` | `industrial_symbiosis_pathways` | Ordered sequence of industrial relationships from generation to a potential receiving application. Staged via `pathway_stages`. |
| `GraphReviewEvent` | `graph_review_events` | Append-only audit of relationship and pathway review actions (created, updated, verified, rejected, retired). |

Migration: `0008_batch04_knowledge_graph` (revises `0007_batch03_prompt03`).

See `GRAPH_NODE_MODEL.md`, `GRAPH_RELATIONSHIP_MODEL.md`, `INDUSTRIAL_PROCESS_MODEL.md`,
`RESOURCE_FLOW_MODEL.md`, `INDUSTRIAL_SYMBIOSIS_PATHWAYS.md`, `GRAPH_TRAVERSAL.md`,
`GRAPH_GOVERNANCE.md` for model-level detail.

## 5. Node identity and status

- One graph node per `(entity_type, entity_id)` pair, enforced by a unique constraint.
- `organisation_id` scopes organisation-owned rows; `NULL` marks a global reference entity (e.g. a canonical
  MaterialConcept) shared across organisations.
- `source_type` records how the node was introduced (user-entered, document-extracted, system-derived,
  global reference, independently verified, inferred).
- `node_status`: ACTIVE, INACTIVE, PROPOSED, UNDER_REVIEW, RETIRED.

## 6. Relationship types

Grouped by domain (full list with valid combinations in `GRAPH_RELATIONSHIP_MODEL.md`):

- Organisation & facility: OWNS, OPERATES, LOCATED_AT, PART_OF, MANAGES
- Industrial processes: OPERATES_PROCESS, USES_INPUT, GENERATES_OUTPUT, GENERATES_BYPRODUCT,
  GENERATES_WASTE, TREATS, PROCESSES, TRANSFORMS, RECOVERS
- Material: DERIVED_FROM, CONTAINS, PRODUCES, REPLACES, RECOVERED_FROM, CLASSIFIED_AS
- Application: POTENTIALLY_USED_IN, EVALUATED_FOR, MEETS_CHECKED_REQUIREMENTS_FOR,
  DOES_NOT_MEET_CHECKED_REQUIREMENTS_FOR, REQUIRES_FURTHER_TESTING_FOR
- Evidence: SUPPORTED_BY, VERIFIED_BY, ASSESSED_USING
- Resource exchange: POTENTIAL_RESOURCE_SOURCE_FOR, POTENTIAL_RESOURCE_RECEIVER_FOR, TRANSFERRED_TO,
  TRANSFORMED_FOR

`POTENTIAL_*` relationships are possibilities, not actual exchanges. `TRANSFERRED_TO` is only created for
recorded, verified transfers.

## 7. Relationship validation

Before a relationship is persisted the service validates, in order:

1. Source and target nodes exist.
2. Relationship type is permitted between those entity types (compatibility registry).
3. Organisation access — both nodes are visible to the caller's organisation.
4. No duplicate relationship of the same type between the two nodes.
5. Provenance — evidence-required relationship types need an evidence record or an approved human-review
   provenance (GENERATES_BYPRODUCT, GENERATES_WASTE, POTENTIALLY_USED_IN,
   MEETS_CHECKED_REQUIREMENTS_FOR, ACTUAL_RESOURCE_TRANSFER, VERIFIED_BY).

A proposed relationship may exist without complete evidence but must be marked PROPOSED or UNDER_REVIEW.

## 8. Relationship status and verification

- PROPOSED, UNDER_REVIEW, VERIFIED, REJECTED, EXPIRED, RETIRED.
- Only authorised roles (ADMIN, ANALYST) may verify or reject relationships.
- Verification appends a `GraphReviewEvent` and links supporting evidence.

## 9. Evidence and provenance

Every important relationship carries provenance via `GraphRelationshipEvidence`, recording provenance type
(document-extracted, user-declared, laboratory-confirmed, technically-reviewed, officially-published,
system-derived, externally-verified, unknown), source document, page/table location, contributor and
verification state.

Separate confidence dimensions are kept (extraction confidence, source reliability, human review,
relationship verification, scientific uncertainty) — no single generic "truth" score.

## 10. Tenant isolation and security

- Every graph query enforces organisation access; cross-tenant traversal returns 404.
- Private facilities/processes are not exposed to other organisations.
- Global reference rows are shared read-only according to their permissions; ordinary users cannot modify
  them.
- Relationship verification/rejection and pathway review are gated to ADMIN/ANALYST.
- All mutations write append-only `GraphReviewEvent` audit rows.

See `GRAPH_GOVERNANCE.md` and `SECURITY.md`.

## 11. Traversal

Bounded, organisation-scoped traversal (see `GRAPH_TRAVERSAL.md`):

- One-hop and bounded multi-hop (default depth 2, hard ceiling 10).
- Node-type, relationship-type, status and verification filters.
- Cycle prevention via visited-node tracking; no unbounded recursive queries.
- No cross-tenant traversal; duplicate node results are collapsed.

## 12. Industrial symbiosis pathways

A pathway is a structural hypothesis, not a confirmed suitability claim. It must not be marked VERIFIED
merely because its nodes exist. Each relationship and dependency is independently evaluated. Pathway
status: PROPOSED, UNDER_REVIEW, PARTIALLY_VERIFIED, VERIFIED, REJECTED, RETIRED. Stages cover material
generation, collection, storage, treatment, processing, recovery, transformation, quality assessment and
potential receiving application.

## 13. Resource flows and quantities

Quantities are stored only when provided (quantity + unit + reporting period). Quantities are never
invented, never aggregated across incompatible units/periods, and a potential reuse opportunity is never
represented as an actual transfer.

## 14. API

All endpoints under `/api/v1/knowledge-graph/*`. Organisation is derived from the authenticated user;
client-supplied tenant IDs are never trusted. See `docs/API_CONTRACTS.md`.

Endpoints: nodes, relationships (create/list/get/update/verify/reject), facilities, processes,
resource-flows, traverse, node connections, node evidence, pathways (create/list/get/update/review), plus
reference metadata (node types, relationship types, flow types, pathway/relationship statuses).

## 15. Frontend

`KnowledgeGraphExplorer` at `/knowledge-graph` with left search/filters, a centre dependency-free SVG
graph canvas (zoom, pan, fit-to-screen, node/edge status styling), right node/relationship detail panel,
and a mobile bottom-sheet + list fallback. Navigation section "Knowledge Graph" with Graph Explorer,
Facilities, Industrial Processes, Materials & By-products, Resource Flows, Symbiosis Pathways,
Relationship Review. Follows the botanical green/cream design language.

## 16. Testing

Backend unit + integration + security tests (47 new tests) cover node identity, relationship validation
and compatibility, duplicate detection, tenant scoping, verification, evidence association, traversal
bounds and cycles, resource flows, pathways and cross-tenant rejection. Frontend vitest + jsdom tests
cover the Graph Explorer page, reference-data loading and empty state. Security tests verify cross-tenant
traversal rejection, private-facility non-disclosure and unauthorised verification rejection.

## 17. Acceptance

See the final engineering report for acceptance criteria B4-01 through B4-34.
