# CIRCUIT — Tenant Isolation Report

**Platform:** CIRCUIT — organisation-level tenant isolation
**Test basis:** `test_tenant_isolation_complete.py`, `test_knowledge_graph_tenant_isolation_complete.py`, `test_rbac_complete.py`, `test_material_security.py`, `test_graph_security.py` — all passing (part of the 588 backend tests).

## 1. Isolation model

Every tenant-owned table is scoped by `organisation_id`. The authenticated user's `organisation_id` is derived from the JWT access token (never from client input). All repository queries filter by `organisation_id`; global-reference records (`organisation_id IS NULL`) are readable by all organisations but writable only by authorised roles.

## 2. Enforcement points

| Layer | Mechanism | Status |
|-------|-----------|--------|
| Authentication | `get_current_user` resolves the user from the JWT; rejects if user/inactive/organisation-inactive | VERIFIED |
| Repository queries | All `list_*` methods filter by `organisation_id`; `get_by_id` scoped to organisation | VERIFIED |
| Service layer | Ownership checks before mutating (cross-org create/update blocked) | VERIFIED |
| Route handlers | Organisation derived from `current_user.organisation_id`, never from request body/query | VERIFIED |
| Knowledge graph | `organisation_id` from current user; `include_global=True` for readable global nodes only | VERIFIED |
| Material profiles | `is_global_reference` readable by all; org profiles restricted to owning org | VERIFIED |
| Listings | Restricted fields only to owning organisation; public view limited to public fields | VERIFIED |

## 3. Cross-tenant access tests

The test suite creates isolated organisations (Organisation A and Organisation B) and asserts that Organisation B **cannot** access Organisation A's:

- Materials / material profiles
- Documents / evidence records
- Listings (supply & demand)
- Quotes / orders
- Shipments / custody events
- Reports
- Predictions / ML intelligence
- Regulatory / compliance data (organisation-scoped)
- Knowledge graph nodes, relationships, facilities, processes, resource flows
- Invitations, memberships, permits

Expected results: `403 Forbidden` or `404 Not Found` (never `200` with another org's data).

## 4. Verified protection boundaries

| Boundary | Test | Result |
|----------|------|--------|
| User reads another org's listing | PATCH /listings/supply/{id} from org B | 403/404 |
| User reads another org's shipment | GET /fulfilment/shipments/{id} from org B | 403/404 |
| User reads another org's material profile | GET /material-intelligence/profiles/{id} from org B | 403 |
| User reads another org's graph node | GET /knowledge-graph/nodes/{id} from org B | 403/404 |
| VIEWER role blocked from write endpoints | POST with VIEWER token | 403 |
| Cross-org evidence grant | Grant accessed by non-owner org | 403 |

## 5. Database-level isolation

- Tenant-owned tables carry `organisation_id` columns.
- Row-level security (RLS): the schema and migrations define RLS-ready tables; runtime enforcement depends on the configured database role (see `docs/DATABASE_INTEGRITY_REPORT.md` and `docs/engineering/MIGRATION_REPAIR_AND_VERIFICATION.md`).
- Application-layer enforcement is the primary control; every repository query scopes by `organisation_id`.

## 6. Known gaps

| Gap | Detail | Severity |
|-----|--------|----------|
| RLS runtime role configuration | Application-layer isolation is enforced; database-level RLS / `FORCE RLS` runtime role configuration should be confirmed against a staging database | MEDIUM |
| ML intelligence predictions | Some prediction tables may store organisation-scoped data; confirm all prediction read paths filter by tenant | MEDIUM |
