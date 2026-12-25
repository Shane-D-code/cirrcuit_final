# Graph Relationship Model — Batch 04

**Status:** Implemented
**Module:** `app/modules/knowledge_graph/models/graph_relationship.py`
**Compatibility registry:** `app/modules/knowledge_graph/services/compatibility_registry.py`

## Purpose

`GraphRelationship` is the heart of the knowledge graph: a typed, directed relationship between two graph
nodes, carrying status, verification, confidence metadata, an optional validity period, provenance and
evidence links.

## Table: `graph_relationships`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | NO | PK, `gen_random_uuid()` |
| `source_node_id` | UUID | NO | FK → `graph_nodes.id` (CASCADE) |
| `target_node_id` | UUID | NO | FK → `graph_nodes.id` (CASCADE) |
| `relationship_type` | String(64) | NO | Indexed |
| `relationship_description` | Text | YES | |
| `relationship_status` | String(32) | NO | Default PROPOSED |
| `organisation_id` | UUID | NO | FK → `organisations.id` |
| `source_reference` | String(255) | YES | |
| `evidence_reference` | UUID | YES | Indexed (evidence record id) |
| `verification_status` | String(32) | NO | Default UNVERIFIED |
| `confidence_metadata` | JSONB | NO | Default `{}` — separate confidence dimensions |
| `valid_from`, `valid_until` | timestamptz | YES | `valid_until >= valid_from` when both set |
| `created_at`, `updated_at` | timestamptz | NO | `now()` defaults |

## Relationship statuses

`PROPOSED`, `UNDER_REVIEW`, `VERIFIED`, `REJECTED`, `EXPIRED`, `RETIRED`.

## Verification statuses

`UNVERIFIED`, `PENDING`, `VERIFIED`, `REJECTED`, `EXTERNALLY_VERIFIED`.

## Relationship types (grouped)

**Organisation & facility:** OWNS, OPERATES, LOCATED_AT, PART_OF, MANAGES

**Industrial processes:** OPERATES_PROCESS, USES_INPUT, GENERATES_OUTPUT, GENERATES_BYPRODUCT,
GENERATES_WASTE, TREATS, PROCESSES, TRANSFORMS, RECOVERS

**Material:** DERIVED_FROM, CONTAINS, PRODUCES, REPLACES, RECOVERED_FROM, CLASSIFIED_AS

**Application:** POTENTIALLY_USED_IN, EVALUATED_FOR, MEETS_CHECKED_REQUIREMENTS_FOR,
DOES_NOT_MEET_CHECKED_REQUIREMENTS_FOR, REQUIRES_FURTHER_TESTING_FOR

**Evidence:** SUPPORTED_BY, VERIFIED_BY, ASSESSED_USING

**Resource exchange:** POTENTIAL_RESOURCE_SOURCE_FOR, POTENTIAL_RESOURCE_RECEIVER_FOR, TRANSFERRED_TO,
TRANSFORMED_FOR

## Important distinctions

- `POTENTIAL_*` relationships are possibilities identified by CIRCUIT, not actual exchanges.
- `TRANSFERRED_TO` is created only for a recorded, verified actual transfer.
- `POTENTIAL_RESOURCE_FLOW` (a possibility) is never conflated with `ACTUAL_RESOURCE_TRANSFER`
  (a transfer that occurred with supporting records).

## Compatibility registry (`RelationshipCompatibilityRegistry`)

A data-driven set of permitted `(source_entity_type, relationship_type, target_entity_type)` combinations.
Examples of permitted combinations:

- `FACILITY` → `OPERATES_PROCESS` → `INDUSTRIAL_PROCESS`
- `INDUSTRIAL_PROCESS` → `GENERATES_BYPRODUCT` → `BYPRODUCT` / `RECOVERED_RESOURCE`
- `INDUSTRIAL_PROCESS` → `GENERATES_WASTE` → `WASTE_STREAM`
- `MATERIAL_PROFILE` → `POTENTIALLY_USED_IN` → `INDUSTRIAL_APPLICATION`
- `MATERIAL_PROPERTY_OBSERVATION` → `SUPPORTED_BY` → `EVIDENCE_RECORD`
- `MATERIAL_PROFILE` → `MEETS_CHECKED_REQUIREMENTS_FOR` → `INDUSTRIAL_APPLICATION`

Semantically invalid combinations are rejected with a 422 listing the permitted targets for the source
type.

## Evidence-required relationship types

The following must carry explicit supporting evidence or an approved human-review provenance before they
can leave PROPOSED/UNDER_REVIEW:

- `GENERATES_BYPRODUCT`
- `GENERATES_WASTE`
- `POTENTIALLY_USED_IN`
- `MEETS_CHECKED_REQUIREMENTS_FOR`
- `ACTUAL_RESOURCE_TRANSFER`
- `VERIFIED_BY`

## Relationship validation order (per create)

1. Source node exists.
2. Target node exists.
3. No self-relationships.
4. Both nodes visible to the caller's organisation.
5. Relationship type permitted between the entity types (compatibility registry).
6. No duplicate relationship of the same type between the two nodes.
7. Provenance rule for evidence-required types.
8. Persist.

## Relationship status transitions

- `PROPOSED` → `VERIFIED` (via verify, ADMIN/ANALYST). Re-verifying raises `ConflictError`.
- `PROPOSED` / `UNDER_REVIEW` → `REJECTED` (via reject, ADMIN/ANALYST).
- `VERIFIED` / `REJECTED` → `RETIRED` (retire).
- Verification appends a `GraphReviewEvent` and may link evidence.

## Confidence metadata (`confidence_metadata` JSONB)

Kept as separate dimensions, never a single generic "truth" score: extraction confidence, source
reliability, human review, relationship verification, scientific uncertainty.

## Indexes

- `ix_graph_relationships_source`, `ix_graph_relationships_target`
- `ix_graph_relationships_type`, `ix_graph_relationships_status`, `ix_graph_relationships_org`
- `ix_graph_relationships_source_type` — `(source_node_id, relationship_type)`
- `ix_graph_relationships_org_status` — `(organisation_id, relationship_status)`
