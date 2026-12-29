# CIRCUIT — RBAC Permission Matrix

**Source:** actual role enforcement in `backend/app/api/dependencies.py`
(`require_roles`, `CurrentUser`), `backend/app/modules/ingestion/services/ingestion_service.py`
(`UPLOAD_ROLES`, `MANAGE_ROLES`), and the material-intelligence / application-suitability /
knowledge-graph route handlers (`_WRITE_ROLES`, `_require_write_role`, `_require_review_role`).

**Roles:** `ADMIN`, `ANALYST`, `OPERATOR`, `VIEWER`.

**Write roles:** `ADMIN`, `ANALYST`, `OPERATOR` (ingestion upload/archive/delete/reprocess,
material concepts/definitions/profiles/observations/conditions, applications/requirements,
graph nodes/relationships/facilities/processes/flows/pathways).

**Review roles:** `ADMIN`, `ANALYST` only (graph relationship verify/reject, pathway review).

**Read roles:** all four (`ADMIN`, `ANALYST`, `OPERATOR`, `VIEWER`) may read their own
organisation's data; `VIEWER` may not write or review.

**Global reference data:** `GLOBAL_REFERENCE` material profiles and `GLOBAL` industrial
applications are readable by all roles but writable (create/activate/deactivate) only by
`ADMIN`. Non-ADMIN roles receive `403` on attempts to write global reference data.

---

## Permission matrix

| Action | Module | ADMIN | ANALYST | OPERATOR | VIEWER | Enforcement point |
|---|---|---|---|---|---|---|
| Authenticate (login/refresh/logout/me) | Auth | ✅ | ✅ | ✅ | ✅ | `CurrentUser` (bearer) / cookie |
| Register organisation + first ADMIN user | Auth | — | — | — | — | No auth (open endpoint) |
| Read own user profile | Users | ✅ | ✅ | ✅ | ✅ | `CurrentUser` |
| Update own user profile | Users | ✅ | ✅ | ✅ | ✅ | `CurrentUser` |
| Read own organisation | Organisations | ✅ | ✅ | ✅ | ✅ | `CurrentUser` |
| Create an organisation | Organisations | ✅ | ❌ | ❌ | ❌ | `AdminUser` |
| Update own organisation | Organisations | ✅ | ❌ | ❌ | ❌ | `AdminUser` |
| Read another organisation (by ID) | Organisations | ✅ (own only) | ❌ | ❌ | ❌ | `AdminUser` + org match (cross-org → 404) |
| List audit events | Audit | ✅ | ✅ | ✅ | ✅ | Org-scoped (`current_user.organisation_id`) |
| Upload document | Ingestion | ✅ | ✅ | ✅ | ❌ | `UPLOAD_ROLES` |
| Read document / download / events | Ingestion | ✅ | ✅ | ✅ | ✅ | `CurrentUser` + org-scoped |
| Archive document | Ingestion | ✅ | ✅ | ✅ | ❌ | `MANAGE_ROLES` |
| Soft-delete document | Ingestion | ✅ | ✅ | ✅ | ❌ | `MANAGE_ROLES` |
| List/read jobs | Ingestion | ✅ | ✅ | ✅ | ✅ | Org-scoped |
| Extract document | Ingestion | ✅ | ✅ | ✅ | ❌ | `UPLOAD_ROLES` |
| Retry / cancel job | Ingestion | ✅ | ✅ | ✅ | ✅ | `CurrentUser` + org-scoped |
| Reprocess document | Ingestion | ✅ | ✅ | ✅ | ❌ | `UPLOAD_ROLES` |
| Read material concepts / property definitions | Ontology | ✅ | ✅ | ✅ | ✅ | `CurrentUser` (global read) |
| Create material concept / property definition | Ontology | ✅ | ✅ | ✅ | ❌ | `_require_write_role` |
| Read material profile | Profiles | ✅ | ✅ | ✅ | ✅ | Org-scoped; global readable |
| Create material profile | Profiles | ✅ | ✅ | ✅ | ❌ | `_require_write_role` |
| Update / archive profile | Profiles | ✅ | ✅ | ✅ | ❌ | `_require_profile_write_access` |
| Create / read property observation | Observations | ✅ | ✅ | ✅ | ✅ (read) / ❌ (create) | `_require_profile_write_access` for create |
| Validate / compare observation | Observations | ✅ | ✅ | ✅ | ✅ | Read access + org-scoped |
| Review observation (pending/verify/reject) | Observations | ✅ | ✅ | ✅ | ❌ | Write access on profile |
| Supersede observation | Observations | ✅ | ✅ | ✅ | ❌ | Write access on profile |
| Create measurement conditions | Observations | ✅ | ✅ | ✅ | ❌ | Write access on profile |
| Read observation versions / conditions | Observations | ✅ | ✅ | ✅ | ✅ | Read access |
| Profile statistics / completeness | Profiles | ✅ | ✅ | ✅ | ✅ | Read access |
| Read industrial applications | Applications | ✅ | ✅ | ✅ | ✅ | Org-scoped + global |
| Create application | Applications | ✅ | ✅ | ✅ | ❌ | `_require_write_role` |
| Update / deactivate application | Applications | ✅ | ✅ | ✅ | ❌ | `_require_write_role` + org-scoped |
| Create global application | Applications | ✅ | ❌ | ❌ | ❌ | `ensure_application_read_access`/scope check |
| Read / create application requirements | Requirements | ✅ / ✅ | ✅ / ✅ | ✅ / ✅ | ✅ / ❌ | Read any; write `_require_write_role` |
| Evaluate suitability | Suitability | ✅ | ✅ | ✅ | ✅ | Profile read access |
| Read suitability assessments | Suitability | ✅ | ✅ | ✅ | ✅ | Org-scoped |
| Update suitability assessment status | Suitability | ✅ | ✅ | ✅ | ❌ | Org-scoped + `_require_write_role` |
| Read graph nodes / relationships / facilities / processes / flows / pathways | Graph | ✅ | ✅ | ✅ | ✅ | Org-scoped (+ global readable) |
| Create / update graph node | Graph | ✅ | ✅ | ✅ | ❌ | `_require_write_role` |
| Create / update graph relationship | Graph | ✅ | ✅ | ✅ | ❌ | `_require_write_role` |
| Verify / reject graph relationship | Graph | ✅ | ✅ | ❌ | ❌ | `_require_review_role` |
| Create / update facility / process / resource flow | Graph | ✅ | ✅ | ✅ | ❌ | `_require_write_role` |
| Create / update / review pathway | Graph | ✅ | ✅ | ✅ | ❌ (review: ✅/✅/❌/❌) | Write: `_require_write_role`; review: `_require_review_role` |
| Graph bounded traversal / connections / evidence | Graph | ✅ | ✅ | ✅ | ✅ | Org-scoped |
| Reference metadata (node/relationship/flow/pathway statuses) | Graph | — | — | — | — | No auth (static metadata) |

**Key:** ✅ allowed, ❌ forbidden (403), — not applicable (no auth / open).

---

## Cross-tenant rules (all modules)

- Tenant identity is derived **only** from the authenticated user's `organisation_id`
  (token + user record), never from URL, request body, or query parameters.
- Any cross-tenant lookup (`GET /organisations/{id}` for another org, document/job/profile
  from another org) returns `404` — no existence leakage.
- `VIEWER` can read own-org data and global reference data but cannot create/update/delete/
  archive/review anything.
- `OPERATOR` and `ANALYST` can write own-org data but cannot manage organisations or write
  global reference data.
- `ADMIN` can manage organisations and global reference data.

---

## Privilege-escalation checks performed

- Role changes via `PATCH /users/me` only allow `full_name` — `role`, `organisation_id`,
  `email` are not updatable through the API.
- Organisation ID is never accepted from the request body for cross-org assignment;
  `create_profile`/`create_observation` reject `organisation_id` ≠ caller's org with `403`.
- Nested resource IDs (document→job, observation→profile, requirement→application) are
  verified to belong to the caller's organisation.
- Mass assignment is mitigated by Pydantic `extra="forbid"` on create schemas and explicit
  field allow-lists in service updates.
