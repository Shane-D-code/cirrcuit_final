# CIRCUIT — RLS Runtime Verification

**Audit date:** 2026-12-28/29
**Result: FAIL** — database-level Row-Level Security does not enforce tenant isolation for the non-owner role on a migrated disposable database.

## Environment

- Database: `circuit_rls_verify` (disposable, local PostgreSQL 18.7, PostGIS 3.7.1, revision `0040_malware_scanning`).
- Runtime role under test: `circuit_app_verify` — `rolsuper=false`, `rolbypassrls=false`, `NOLOGIN`; assumed via `SET ROLE circuit_app_verify` from local admin `circuit_user` for this verification.
- Application role `circuit_user`: `rolsuper=true`, `rolbypassrls=false` — superuser bypasses RLS in normal runtime; this is itself a critical finding.
- Tenant context variable: `circuit.tenant_org_id` read by SQL function `circuit_current_tenant_org_id()`.
- Fixture data in `material_profiles`: 2 rows across 2 organisations:
  - org A: `11111111-1111-1111-1111-111111111111`
  - org B: `22222222-2222-2222-2222-222222222222`

## Commands executed

```sql
-- As circuit_user with SET ROLE circuit_app_verify:
SET ROLE circuit_app_verify;
SET circuit.tenant_org_id='11111111-1111-1111-1111-111111111111';
SELECT count(*) AS material_profiles_visible FROM material_profiles;
SELECT count(*) AS users_visible FROM users;
RESET ROLE;

SELECT count(*) AS total_tables FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
 WHERE n.nspname='public' AND c.relkind='r';
SELECT count(*) FILTER (WHERE c.relrowsecurity) AS rls_enabled,
       count(*) FILTER (WHERE c.relforcerowsecurity) AS rls_forced
  FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
 WHERE n.nspname='public' AND c.relkind='r';
SELECT count(*) AS policies FROM pg_policies WHERE schemaname='public';
```

## Results

| Check | Result |
|---|---|
| Total public tables | 135 |
| RLS-enabled tables | 62 |
| FORCE RLS tables | 0 |
| Policies | 144 |
| `material_profiles` visible under org-A context | **2** (both orgs) |
| `users` visible under org-A context | 0 |
| Cross-tenant leak demonstrated | **YES** |
| Tables without RLS | **73** |

Key tenant tables lacking RLS: `material_profiles`, `material_observations`, `graph_nodes`, `graph_relationships`, `graph_relationship_evidence`, `graph_review_events`, `loads`, `shipments`, `outbox_events`, `queued_jobs`, `standards`, `transporters`, `vehicles` (full list in `rls-runtime-evidence.json` / `rls-tables-without-rls.txt`).

On tables *with* RLS (e.g., `users`), policy expressions use `organisation_id = circuit_current_tenant_org_id()` and returned 0 in the org-A context because the test rows did not match that context/fixture; however `material_profiles` having no RLS means all rows are returned to any role with SELECT privilege.

## Why application tests still pass

`test_tenant_isolation_complete.py`, `test_material_security.py`, and `test_knowledge_graph_tenant_isolation_complete.py` verify application-query scoping as the connecting superuser. Application-layer scoping is necessary but **not sufficient**: missing DB RLS means any query path that omits a tenant filter (or a future bug/SQL injection) exposes cross-tenant rows, and superuser connection bypasses existing policies.

## Required remediation (not performed in this audit)

1. Add/enable RLS and `FORCE ROW LEVEL SECURITY` on every tenant-scoped table, with both `USING` and `WITH CHECK` policies for SELECT/INSERT/UPDATE/DELETE.
2. Denormalise `organisation_id` where absent and backfill/validate; default-deny when tenant context is missing.
3. Create a least-privilege login role (NOSUPERUSER NOBYPASSRLS, not table owner) for the application; use a separate migration/owner role.
4. Add runtime RLS integration test connecting as that role (not `SET ROLE` from superuser only) covering two tenants across every tenant table.
5. Re-run this verification on staging before any production data is loaded.

**Gate status: FAIL — blocks production.**
