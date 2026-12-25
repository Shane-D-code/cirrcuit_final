# Graph Node Model — Batch 04

**Status:** Implemented
**Module:** `app/modules/knowledge_graph/models/graph_node.py`

## Purpose

`GraphNode` is a lightweight registry entry that points at an underlying domain entity. It never copies
the domain record's attributes; it only stabilises node identity so heterogeneous entities can be related
through typed relationships.

## Table: `graph_nodes`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | NO | PK, `gen_random_uuid()` |
| `entity_type` | String(64) | NO | Indexed. Constrained to the node-type enum. |
| `entity_id` | UUID | NO | Indexed. References the underlying domain row. |
| `organisation_id` | UUID | YES | FK → `organisations.id`. NULL = global reference. |
| `display_name` | String(255) | NO | |
| `canonical_identifier` | String(255) | YES | Indexed (e.g. process code, canonical code). |
| `node_status` | String(32) | NO | Default ACTIVE. Constrained: ACTIVE, INACTIVE, PROPOSED, UNDER_REVIEW, RETIRED. |
| `source_type` | String(64) | YES | Indexed. How the node was introduced. |
| `description` | Text | YES | |
| `created_at`, `updated_at` | timestamptz | NO | `now()` defaults. |

## Indexes

- `ix_graph_nodes_entity` — UNIQUE on `(entity_type, entity_id)` — prevents duplicate nodes for the same entity.
- `ix_graph_nodes_org_status` — `(organisation_id, node_status)`
- `ix_graph_nodes_type_status` — `(entity_type, node_status)`
- `ix_graph_nodes_canonical_id` — `(canonical_identifier)`

## Node identity rules

- One graph node per `(entity_type, entity_id)` pair (unique constraint).
- `entity_id` is a plain UUID (polymorphic reference); existence of the underlying domain row is validated
  by the service layer, not by a single foreign key.
- `organisation_id` scopes organisation-owned nodes. `NULL` marks a global reference entity (e.g. a
  canonical `MaterialConcept`) shared across organisations.
- Global reference nodes are distinguishable from organisation-owned nodes (`is_global_reference`).

## Node statuses

`ACTIVE`, `INACTIVE`, `PROPOSED`, `UNDER_REVIEW`, `RETIRED`.

## Source types

`USER_ENTERED`, `DOCUMENT_EXTRACTED`, `SYSTEM_DERIVED`, `GLOBAL_REFERENCE`, `INDEPENDENTLY_VERIFIED`,
`INFERRED`.

## Supported entity types

`ORGANISATION`, `FACILITY`, `INDUSTRIAL_SECTOR`, `INDUSTRIAL_PROCESS`, `MATERIAL_CONCEPT`,
`MATERIAL_CATEGORY`, `RAW_MATERIAL`, `INTERMEDIATE_MATERIAL`, `FINISHED_PRODUCT`, `WASTE_STREAM`,
`BYPRODUCT`, `RECOVERED_RESOURCE`, `INDUSTRIAL_APPLICATION`, `APPLICATION_CATEGORY`, `MATERIAL_PROFILE`,
`MATERIAL_PROPERTY_OBSERVATION`, `EVIDENCE_RECORD`, `APPLICATION_ASSESSMENT`, `PATHWAY`, `PATHWAY_STAGE`,
`RESOURCE_FLOW`, `USER`, `GLOBAL_REFERENCE`.

## Reuse of existing entities

Graph nodes reference — they do not duplicate — existing domain records:
`Organisation`, `Facility`, `IndustrialProcess`, `MaterialConcept`, `MaterialProfile`,
`IndustrialApplication`, `EvidenceRecord`, `MaterialPropertyObservation`.

## Service

`GraphNodeService.register_node()` / `get_or_register_node()` / `get_node()` / `update_node()` /
`retire_node()`. Registration is idempotent by `(entity_type, entity_id)`; duplicates raise
`ConflictError`. Organisation scoping and global-reference rules are enforced on read/update.
