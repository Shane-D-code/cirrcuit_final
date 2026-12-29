# CIRCUIT — Phase 1 Known Limitations

**Date:** 2026-12-27
**Phase:** 1 — Complete Resource Intelligence Ecosystem

## Alembic Migration Drift

`alembic check` reports drift between SQLAlchemy models and the database schema. This drift is **pre-existing** and not caused by Phase 1 changes. The drift includes:

- Index renames (e.g., `ix_app_req_assessments_*` → `ix_application_requirement_assessments_*`)
- Column type changes (JSON → JSONB, VARCHAR length changes)
- Removed/added indexes and unique constraints
- Table comments added/removed

These differences exist between the SQLAlchemy model definitions and the migrated database schema. They do not affect functionality but should be addressed in a future migration consolidation.

## Knowledge Graph

- **Cytoscape.js initialisation in test environments:** The Cytoscape.js graph canvas may fail to initialise in jsdom (test environment). This is handled with a try-catch that gracefully degrades — the graph UI still renders data without the interactive canvas.
- **Node/relationship creation UI:** The frontend shows a placeholder message for node/relationship creation. The backend API (`POST /knowledge-graph/nodes`, `POST /knowledge-graph/relationships`) is fully implemented and tested.

## Production Hardening (Not Addressed in Phase 1)

The following production hardening items are explicitly out of scope for Phase 1:

- **Rate limiting:** No rate limiting on any endpoint
- **PostgreSQL RLS:** Row-Level Security is not enabled; application-level tenant isolation is used
- **Virus scanning:** No content scanning on uploaded documents
- **CSP headers:** Content Security Policy not configured
- **Secret management:** Secrets stored in `.env` files, not a secret manager
- **TLS termination:** Not configured for local development

See `docs/SECURITY.md` for the complete production hardening checklist.

## Feature Scope

The following items from the Phase 1 specification have limited UI implementation:

- **Material aliases:** Full CRUD UI implemented at `/resources/materials/aliases`
- **Knowledge graph creation:** Backend API complete, frontend UI shows placeholder message
- **Requirement versioning UI:** Page created at `/assessments/applications/:applicationId/requirements/:requirementId/versions`

## Data Integrity Guarantees

Phase 1 maintains the following guarantees:

1. **Original extracted values are never silently replaced** — Corrections create auditable review records via observation supersession
2. **Historical assessments never change** — Assessment snapshots preserve point-in-time inputs
3. **Failed mandatory requirements are never presented as suitable** — FAIL status blocks suitability
4. **Missing evidence never silently becomes a pass** — EVIDENCE_MISSING status disclosed
5. **Potential resource flows are never represented as confirmed transactions** — POTENTIAL vs ACTUAL clearly distinguished
6. **No scientific or regulatory thresholds are invented** — All validation uses registered property definitions
7. **Tenant isolation enforced on all endpoints** — Organisation scope derived from authenticated user
8. **RBAC enforced on all write operations** — ADMIN/ANALYST/OPERATOR required for mutations
9. **Audit events recorded for all sensitive operations** — Document metadata updates, observation reviews, etc.
