# Industrial Process Model — Batch 04

**Status:** Implemented
**Module:** `app/modules/knowledge_graph/models/industrial_process.py`

## Purpose

A reusable manufacturing / treatment / recovery process model operated at a facility. Processes are
versioned: when a facility changes a process, a new version is created and historical material-generation
relationships are preserved rather than silently rewritten.

## Table: `industrial_processes`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | NO | PK |
| `process_code` | String(64) | NO | Indexed, unique per process |
| `process_name` | String(255) | NO | |
| `process_category` | String(64) | YES | Indexed. Configurable category. |
| `description` | Text | YES | |
| `industrial_sector` | String(100) | YES | Indexed |
| `facility_id` | UUID | NO | FK → `facilities.id` |
| `organisation_id` | UUID | NO | FK → `organisations.id` |
| `status` | String(32) | NO | Default ACTIVE |
| `process_version` | String(64) | NO | Default `1.0` |
| `evidence_reference` | String(255) | YES | |
| `created_at`, `updated_at` | timestamptz | NO | |

## Table: `industrial_process_versions`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | NO | PK |
| `industrial_process_id` | UUID | NO | FK → `industrial_processes.id` (CASCADE) |
| `version_number` | Integer | NO | Indexed |
| `process_code`, `process_name`, `process_category`, `description`, `industrial_sector`, `status`, `process_version`, `evidence_reference` | | | Frozen copy of the process at that version |
| `superseded_at` | timestamptz | YES | |
| `superseded_by_user_id` | UUID | YES | FK → `users.id` |
| `created_at`, `updated_at` | timestamptz | NO | |

## Process categories (configurable)

Thermal processing, Combustion, Metallurgical processing, Mineral processing, Chemical processing,
Cement manufacturing, Steel manufacturing, Food processing, Agricultural processing, Wastewater treatment,
Mechanical separation, Material recovery, Recycling, Chemical recovery, Energy recovery.

Categories are data-driven/configurable, not hard-coded behaviour.

## Process statuses

`ACTIVE`, `INACTIVE`, `PROPOSED`, `UNDER_REVIEW`, `RETIRED`.

## Process inputs and outputs

Explicit graph relationships (not inferred quantities):

- `INDUSTRIAL_PROCESS` → `USES_INPUT` → material (raw/intermediate/concept/profile)
- `INDUSTRIAL_PROCESS` → `GENERATES_OUTPUT` → material (finished/intermediate)
- `INDUSTRIAL_PROCESS` → `GENERATES_BYPRODUCT` → material (by-product/recovered resource)
- `INDUSTRIAL_PROCESS` → `GENERATES_WASTE` → material (waste stream)
- `INDUSTRIAL_PROCESS` → `TREATS` → material (waste/by-product)
- `INDUSTRIAL_PROCESS` → `PROCESSES` → material
- `INDUSTRIAL_PROCESS` → `TRANSFORMS` → material
- `INDUSTRIAL_PROCESS` → `RECOVERS` → material (recovered resource)

No exact quantities are inferred from the existence of a process. Quantities, where known, live in
`ResourceFlow` (see `RESOURCE_FLOW_MODEL.md`).

## Versioning

Creating a process records `version_number = 1` in `industrial_process_versions`. When a facility changes
a process, a new version row is created; historical material-generation relationships remain attached to
the original process/node and are never silently rewritten.

## Service

`IndustrialProcessService.create_process()` / `get_process()` / `list_processes()` / `update_process()` /
`delete_process()`. Facility linkage is enforced (a process belongs to a facility in the caller's
organisation). Organisation scoping is enforced on every lookup.
