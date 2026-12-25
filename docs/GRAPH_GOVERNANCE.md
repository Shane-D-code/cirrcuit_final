# Graph Governance — Batch 04

**Status:** Implemented
**Module:** `app/modules/knowledge_graph/services/` (+ `models/graph_review_event.py`)

## Purpose

Role-based access control, tenant isolation and append-only audit for the industrial knowledge graph,
built on CIRCUIT's existing authentication and RBAC.

## Roles and permissions

| Role | Graph permissions |
|---|---|
| `ADMIN` | Manage organisation graph records, manage organisation relationships, access organisation pathways, verify/reject relationships and pathways (global governance restricted to authorised administrators) |
| `ANALYST` | Create and review proposed relationships, inspect graph information, create pathways, verify/reject relationships |
| `OPERATOR` | Add permitted facility/process information, submit relationships for review |
| `VIEWER` | Read permitted graph records |

Global graph governance is restricted to authorised administrators; ordinary users cannot change global
reference records.

## Tenant isolation

- Every graph query enforces organisation access derived from the authenticated user's `organisation_id`.
- Client-supplied tenant IDs are never trusted.
- An organisation cannot inspect private facility/process records belonging to another organisation
  (cross-org lookups return `404`, not `403`, to avoid disclosing existence).
- Global reference entities (`organisation_id IS NULL`) are shared read-only according to their
  permissions.

## Relationship governance

- Only authorised users (ADMIN, ANALYST) may verify or reject relationships.
- Verification appends a `GraphReviewEvent` and may link supporting evidence.
- Relationship creation requires WRITE roles (ADMIN, ANALYST, OPERATOR).
- Evidence-required relationship types (`GENERATES_BYPRODUCT`, `GENERATES_WASTE`,
  `POTENTIALLY_USED_IN`, `MEETS_CHECKED_REQUIREMENTS_FOR`, `ACTUAL_RESOURCE_TRANSFER`,
  `VERIFIED_BY`) need explicit supporting evidence or an approved human-review provenance.

## Audit

The following are recorded as append-only `GraphReviewEvent` rows (never silently overwritten):

- Node creation, node updates, node retirement
- Relationship creation, relationship updates
- Relationship verification, relationship rejection, relationship retirement
- Evidence linking to a relationship
- Resource flow creation
- Pathway creation, pathway review

Each event records `organisation_id`, `actor_user_id`, `action` (CREATED/UPDATED/VERIFIED/REJECTED/
RETIRED), `entity_type`, `entity_id` and structured `metadata`.

## Security controls

- Cross-tenant traversal is rejected (404).
- Private facilities are not exposed to other organisations.
- Relationship evidence is protected by the same organisation scoping as the relationship.
- Unauthorised verification is rejected (403 for wrong role, 404 for wrong organisation).
- Global records cannot be changed by ordinary users.
- Cyclic traversal cannot bypass access controls (each hop is organisation-checked).

## Historical preservation

- Historical relationships are never silently overwritten; status transitions create new audit events.
- Process versioning preserves historical material-generation relationships (`industrial_process_versions`).
- The `graph_nodes`/`graph_relationships` unique constraints prevent duplicate identity.
