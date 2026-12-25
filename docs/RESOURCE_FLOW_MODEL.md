# Resource Flow Model — Batch 04

**Status:** Implemented
**Module:** `app/modules/knowledge_graph/models/resource_flow.py`

## Purpose

`ResourceFlow` represents material moving between a source process and a destination process (or
application). The `flow_type` strictly distinguishes a possible reuse opportunity from a transfer that
actually occurred.

## Table: `resource_flows`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | NO | PK |
| `source_facility_id` | UUID | YES | FK → `facilities.id` (SET NULL) |
| `source_process_id` | UUID | YES | FK → `industrial_processes.id` (SET NULL) |
| `source_material_id` | UUID | YES | Polymorphic material reference |
| `destination_facility_id` | UUID | YES | FK → `facilities.id` (SET NULL) |
| `destination_process_id` | UUID | YES | FK → `industrial_processes.id` (SET NULL) |
| `destination_application_id` | UUID | YES | FK → `industrial_applications.id` (SET NULL) |
| `material_profile_id` | UUID | YES | FK → `material_profiles.id` (SET NULL) |
| `batch_reference` | String(128) | YES | |
| `flow_type` | String(64) | NO | Indexed |
| `quantity` | Float | YES | Only when provided |
| `quantity_unit` | String(64) | YES | Required if quantity present |
| `reporting_period` | String(64) | YES | |
| `flow_status` | String(32) | NO | Default PROPOSED |
| `evidence_reference` | String(255) | YES | |
| `verification_status` | String(32) | NO | Default UNVERIFIED |
| `organisation_id` | UUID | NO | FK → `organisations.id` |
| `created_at`, `updated_at` | timestamptz | NO | |

## Flow types

- `MATERIAL_INPUT`
- `PRODUCT_OUTPUT`
- `WASTE_OUTPUT`
- `BYPRODUCT_OUTPUT`
- `RECOVERED_RESOURCE`
- `POTENTIAL_RESOURCE_FLOW` — a possible reuse opportunity identified by CIRCUIT
- `ACTUAL_RESOURCE_TRANSFER` — a transfer that actually occurred, with supporting records

## Potential vs actual (mandatory distinction)

- A `POTENTIAL_RESOURCE_FLOW` is a possibility, not an actual exchange. It may exist without complete
  evidence but remains PROPOSED / UNDER_REVIEW.
- An `ACTUAL_RESOURCE_TRANSFER` is a transfer that actually occurred and requires supporting evidence.
- A potential reuse opportunity is never represented as an actual transfer.

## Quantities

Stored only when the source provides them:
- `quantity` + `quantity_unit` must be provided together (DB check constraint).
- `reporting_period` records the measurement period.
- Quantities are never invented.
- Quantities are never aggregated across incompatible units or time periods.
- A single laboratory sample is never assumed to represent annual production.

## Flow statuses

`PROPOSED`, `UNDER_REVIEW`, `VERIFIED`, `REJECTED`, `EXPIRED`, `RETIRED`.

## Service

`ResourceFlowService.create_flow()` / `get_flow()` / `list_flows()` / `update_flow()` / `delete_flow()`.
`ACTUAL_RESOURCE_TRANSFER` flows are set to UNDER_REVIEW unless otherwise specified. Organisation
scoping enforced on every lookup; cross-organisation access returns 404.
