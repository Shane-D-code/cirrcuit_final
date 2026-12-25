# Industrial Symbiosis Pathways — Batch 04

**Status:** Implemented
**Module:** `app/modules/knowledge_graph/models/symbiosis_pathway.py`

## Purpose

A pathway describes a structured sequence of industrial relationships from resource generation to a
potential receiving application. Pathways are structural hypotheses, not confirmed suitability claims.

Example pathway:

```
Steel manufacturing process
  → Generates steel slag (GENERATES_BYPRODUCT)
  → Material recovery process (OPERATES_PROCESS / PROCESSES)
  → Recovered slag fraction (GENERATES_OUTPUT)
  → Material profile
  → Potential construction application (POTENTIALLY_USED_IN)
  → Application requirement assessment (EVALUATED_FOR)
```

## Table: `industrial_symbiosis_pathways`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | NO | PK |
| `pathway_name` | String(255) | NO | |
| `description` | Text | YES | |
| `starting_node_id` | UUID | NO | Indexed |
| `ending_node_id` | UUID | NO | Indexed |
| `pathway_status` | String(32) | NO | Default PROPOSED |
| `pathway_version` | String(64) | NO | Default `1.0` |
| `organisation_id` | UUID | NO | FK → `organisations.id` |
| `evidence_references` | Text | YES | |
| `reviewed_by_user_id` | UUID | YES | FK → `users.id` |
| `reviewed_at` | timestamptz | YES | |
| `review_notes` | Text | YES | |
| `created_at`, `updated_at` | timestamptz | NO | |

## Table: `pathway_stages`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | NO | PK |
| `pathway_id` | UUID | NO | FK → `industrial_symbiosis_pathways.id` (CASCADE) |
| `stage_order` | Integer | NO | Indexed; unique per `(pathway_id, stage_order)` |
| `stage_type` | String(64) | NO | Constrained to stage-type enum |
| `node_id` | UUID | YES | Indexed |
| `relationship_id` | UUID | YES | Indexed |
| `description` | Text | YES | |
| `evidence_reference` | String(255) | YES | |
| `status` | String(32) | NO | Default PROPOSED |
| `created_at`, `updated_at` | timestamptz | NO | |

## Pathway statuses

`PROPOSED`, `UNDER_REVIEW`, `PARTIALLY_VERIFIED`, `VERIFIED`, `REJECTED`, `RETIRED`.

## Pathway stage types

`MATERIAL_GENERATION`, `COLLECTION`, `STORAGE`, `TREATMENT`, `PROCESSING`, `RECOVERY`,
`TRANSFORMATION`, `QUALITY_ASSESSMENT`, `POTENTIAL_RECEIVING_APPLICATION`.

## Pathway verification rules

- A pathway must **not** be marked VERIFIED merely because its nodes exist.
- Each important relationship and technical dependency must be independently evaluated.
- Missing information is disclosed, not filled with assumptions:
  - Missing facility data
  - Missing process information
  - Missing material evidence
  - Missing quantity data
  - Missing application requirements
  - Missing technical assessments
- Pathway review (PROPOSED → UNDER_REVIEW → ... → VERIFIED/REJECTED) is gated to ADMIN/ANALYST and
  appends a `GraphReviewEvent`.
- Pathway status transitions are recorded in `graph_review_events`.

## Service

`SymbiosisPathwayService.create_pathway()` (with ordered stages) / `get_pathway()` / `list_pathways()` /
`update_pathway()` / `review_pathway()` / `delete_pathway()`. Organisation scoping enforced; cross-org
access returns 404.
