# CIRCUIT — API Endpoint Inventory

**Source:** registered routes of the actual FastAPI application (`backend/app/api/v1/router.py`
and all `backend/app/api/v1/endpoints/*.py`), inspected directly from the repository — not from a
hand-maintained list.

**Base URL:** `http://localhost:8000` (dev). All API routes are mounted under `API_PREFIX=/api/v1`.
**OpenAPI:** `GET /api/v1/openapi.json`; Swagger UI `GET /docs`; ReDoc `GET /redoc`.
**Root:** `GET /` (service info, excluded from schema).

Total registered API routes: **110** (109 under `/api/v1` + root `GET /`).

---

## A. Health (no version prefix on these two? — they are under `/api/v1` via api_router)

The `health.router` is included with no additional prefix, so these live under `/api/v1`.

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 1 | GET | `/api/v1/health` | No | — | No | Liveness check |
| 2 | GET | `/api/v1/health/ready` | No | — | No | Readiness check (DB + PostGIS) |

---

## B. Authentication (`/api/v1/auth`)

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 3 | POST | `/api/v1/auth/register` | No | — | No (creates org) | Register organisation + first ADMIN user (atomic) |
| 4 | POST | `/api/v1/auth/login` | No | — | No | Authenticate; issue access token + HttpOnly refresh cookie |
| 5 | POST | `/api/v1/auth/refresh` | No (cookie) | — | No | Rotate refresh token; issue new access token |
| 6 | POST | `/api/v1/auth/logout` | No (cookie) | — | No | Revoke refresh-token family; clear cookie |
| 7 | GET | `/api/v1/auth/me` | Yes (Bearer) | Any | Yes (via user) | Return the authenticated user |

---

## C. Users (`/api/v1/users`)

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 8 | GET | `/api/v1/users/me` | Yes (Bearer) | Any | Yes | Return the current user's profile |
| 9 | PATCH | `/api/v1/users/me` | Yes (Bearer) | Any | Yes | Update the current user's profile (full_name) |

---

## D. Organisations (`/api/v1/organisations`)

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 10 | POST | `/api/v1/organisations/` | Yes (Bearer) | ADMIN | Yes (actor's) | Create an organisation record |
| 11 | GET | `/api/v1/organisations/me` | Yes (Bearer) | Any | Yes | Return the caller's organisation |
| 12 | PATCH | `/api/v1/organisations/me` | Yes (Bearer) | ADMIN | Yes | Update the caller's organisation |
| 13 | GET | `/api/v1/organisations/{organisation_id}` | Yes (Bearer) | ADMIN | Yes | Return an organisation by ID within isolation boundary (cross-org → 404) |

---

## E. Audit events (`/api/v1/audit-events`)

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 14 | GET | `/api/v1/audit-events/` | Yes (Bearer) | Any | Yes | List recent audit events for the caller's organisation (limit 1–100) |

---

## F. Ingestion (`/api/v1/ingestion`)

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 15 | POST | `/api/v1/ingestion/documents` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Upload document (PDF/DOCX/XLSX/CSV); create ingestion job |
| 16 | GET | `/api/v1/ingestion/documents` | Yes | Any | Yes | List documents (pagination, search, format/status filters, sorting) |
| 17 | GET | `/api/v1/ingestion/documents/{document_id}` | Yes | Any | Yes | Document metadata + processing status |
| 18 | GET | `/api/v1/ingestion/documents/{document_id}/download` | Yes | Any | Yes | Download original document (streaming) |
| 19 | POST | `/api/v1/ingestion/documents/{document_id}/archive` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Archive document (retains stored bytes) |
| 20 | DELETE | `/api/v1/ingestion/documents/{document_id}` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Soft-delete document (stored bytes retained) |
| 21 | GET | `/api/v1/ingestion/documents/{document_id}/jobs` | Yes | Any | Yes | List ingestion jobs for a document |
| 22 | GET | `/api/v1/ingestion/documents/{document_id}/events` | Yes | Any | Yes | Processing events for a document |
| 23 | GET | `/api/v1/ingestion/jobs` | Yes | Any | Yes | List ingestion jobs for the organisation |
| 24 | GET | `/api/v1/ingestion/jobs/{job_id}` | Yes | Any | Yes | Return a single ingestion job |
| 25 | POST | `/api/v1/ingestion/documents/{document_id}/extract` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Start scientific extraction |
| 26 | GET | `/api/v1/ingestion/documents/{document_id}/extraction` | Yes | Any | Yes | Latest extraction result |
| 27 | GET | `/api/v1/ingestion/documents/{document_id}/extraction/history` | Yes | Any | Yes | Versioned extraction history (paginated) |
| 28 | GET | `/api/v1/ingestion/documents/{document_id}/materials` | Yes | Any | Yes | Extracted material candidates |
| 29 | GET | `/api/v1/ingestion/documents/{document_id}/properties` | Yes | Any | Yes | Extracted properties / measurements |
| 30 | GET | `/api/v1/ingestion/documents/{document_id}/evidence/{evidence_id}` | Yes | Any | Yes | Specific evidence record |
| 31 | GET | `/api/v1/ingestion/documents/{document_id}/stages` | Yes | Any | Yes | Processing stages for latest job |
| 32 | GET | `/api/v1/ingestion/jobs/{job_id}/stages` | Yes | Any | Yes | Processing stages for a job |
| 33 | POST | `/api/v1/ingestion/jobs/{job_id}/retry` | Yes | Any | Yes | Retry a failed/partial job |
| 34 | POST | `/api/v1/ingestion/jobs/{job_id}/cancel` | Yes | Any | Yes | Cancel a running/queued job |
| 35 | POST | `/api/v1/ingestion/documents/{document_id}/reprocess` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Reprocess a document |
| 36 | GET | `/api/v1/ingestion/documents/{document_id}/extraction/compare` | Yes | Any | Yes | Compare two extraction versions |
| 37 | GET | `/api/v1/ingestion/documents/{document_id}/quality-findings` | Yes | Any | Yes | Quality findings for latest extraction |

---

## G. Material intelligence (`/api/v1/material-intelligence`)

### Reference ontology

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 38 | GET | `/api/v1/material-intelligence/material-concepts` | Yes | Any | No (global) | List canonical material concepts |
| 39 | POST | `/api/v1/material-intelligence/material-concepts` | Yes | ADMIN/ANALYST/OPERATOR | No | Create a canonical material concept |
| 40 | GET | `/api/v1/material-intelligence/property-definitions` | Yes | Any | No (global) | List material property definitions |
| 41 | POST | `/api/v1/material-intelligence/property-definitions` | Yes | ADMIN/ANALYST/OPERATOR | No | Create a material property definition |

### Material profiles

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 42 | POST | `/api/v1/material-intelligence/profiles` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Create a material profile |
| 43 | GET | `/api/v1/material-intelligence/profiles` | Yes | Any | Yes | List material profiles (pagination + filters) |
| 44 | GET | `/api/v1/material-intelligence/profiles/{profile_id}` | Yes | Any | Yes | Get a material profile by ID |
| 45 | PATCH | `/api/v1/material-intelligence/profiles/{profile_id}` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Update a material profile |
| 46 | GET | `/api/v1/material-intelligence/profiles/{profile_id}/statistics` | Yes | Any | Yes | Variability statistics |
| 47 | GET | `/api/v1/material-intelligence/profiles/{profile_id}/completeness` | Yes | Any | Yes | Profile completeness assessment |

### Property observations

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 48 | POST | `/api/v1/material-intelligence/profiles/{profile_id}/observations` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Create a property observation |
| 49 | GET | `/api/v1/material-intelligence/profiles/{profile_id}/observations` | Yes | Any | Yes | List observations for a profile |
| 50 | POST | `/api/v1/material-intelligence/observations/compare` | Yes | Any | Yes | Compare two observations (comparability) |
| 51 | GET | `/api/v1/material-intelligence/observations/{observation_id}` | Yes | Any | Yes | Get an observation by ID |
| 52 | POST | `/api/v1/material-intelligence/observations/{observation_id}/validate` | Yes | Any | Yes | Validate observation against property definition |
| 53 | POST | `/api/v1/material-intelligence/observations/{observation_id}/review` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Review an observation (POST) |
| 54 | PATCH | `/api/v1/material-intelligence/observations/{observation_id}/review` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Review an observation (PATCH) |
| 55 | POST | `/api/v1/material-intelligence/observations/{observation_id}/supersede` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Supersede an observation |
| 56 | GET | `/api/v1/material-intelligence/observations/{observation_id}/versions` | Yes | Any | Yes | List observation audit versions |
| 57 | POST | `/api/v1/material-intelligence/observations/{observation_id}/conditions` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Create measurement conditions |
| 58 | GET | `/api/v1/material-intelligence/observations/{observation_id}/conditions` | Yes | Any | Yes | Get measurement conditions |

---

## H. Industrial applications & suitability (`/api/v1/material-intelligence`)

### Applications

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 59 | GET | `/api/v1/material-intelligence/applications` | Yes | Any | Yes | List applications (global + org-scoped) |
| 60 | POST | `/api/v1/material-intelligence/applications` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Create an industrial application |
| 61 | GET | `/api/v1/material-intelligence/applications/{application_id}` | Yes | Any | Yes | Get an application by ID |
| 62 | PATCH | `/api/v1/material-intelligence/applications/{application_id}` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Update an application |
| 63 | DELETE | `/api/v1/material-intelligence/applications/{application_id}` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Deactivate (soft-delete) an application |

### Requirements

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 64 | GET | `/api/v1/material-intelligence/applications/{application_id}/requirements` | Yes | Any | Yes | List requirements for an application |
| 65 | POST | `/api/v1/material-intelligence/applications/{application_id}/requirements` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Add a technical requirement |
| 66 | GET | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}` | Yes | Any | Yes | Get a requirement by ID |
| 67 | PATCH | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Update a requirement |
| 68 | DELETE | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Delete a requirement |

### Suitability assessments

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 69 | POST | `/api/v1/material-intelligence/suitability/evaluate` | Yes | Any | Yes | Evaluate material profile against an application |
| 70 | GET | `/api/v1/material-intelligence/suitability` | Yes | Any | Yes | List suitability assessments |
| 71 | GET | `/api/v1/material-intelligence/suitability/{assessment_id}` | Yes | Any | Yes | Get a suitability assessment by ID |
| 72 | PATCH | `/api/v1/material-intelligence/suitability/{assessment_id}/status` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Update assessment status |
| 73 | GET | `/api/v1/material-intelligence/suitability/{assessment_id}/requirements` | Yes | Any | Yes | Per-requirement assessments |

---

## I. Knowledge graph (`/api/v1/knowledge-graph`) — Batch 04

### Nodes

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 74 | POST | `/api/v1/knowledge-graph/nodes` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Register a graph node |
| 75 | GET | `/api/v1/knowledge-graph/nodes` | Yes | Any | Yes | List nodes (pagination + filters) |
| 76 | GET | `/api/v1/knowledge-graph/nodes/{node_id}` | Yes | Any | Yes | Get a node by ID |
| 77 | PATCH | `/api/v1/knowledge-graph/nodes/{node_id}` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Update a node |

### Relationships

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 78 | POST | `/api/v1/knowledge-graph/relationships` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Create a typed relationship |
| 79 | GET | `/api/v1/knowledge-graph/relationships` | Yes | Any | Yes | List relationships (pagination + filters) |
| 80 | GET | `/api/v1/knowledge-graph/relationships/{relationship_id}` | Yes | Any | Yes | Get a relationship by ID |
| 81 | PATCH | `/api/v1/knowledge-graph/relationships/{relationship_id}` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Update a relationship |
| 82 | POST | `/api/v1/knowledge-graph/relationships/{relationship_id}/verify` | Yes | ADMIN/ANALYST | Yes | Verify a relationship |
| 83 | POST | `/api/v1/knowledge-graph/relationships/{relationship_id}/reject` | Yes | ADMIN/ANALYST | Yes | Reject a relationship |

### Facilities

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 84 | POST | `/api/v1/knowledge-graph/facilities` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Create a facility |
| 85 | GET | `/api/v1/knowledge-graph/facilities` | Yes | Any | Yes | List facilities |
| 86 | GET | `/api/v1/knowledge-graph/facilities/{facility_id}` | Yes | Any | Yes | Get a facility by ID |
| 87 | GET | `/api/v1/knowledge-graph/facilities/{facility_id}/graph` | Yes | Any | Yes | Graph neighborhood around a facility |

### Industrial processes

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 88 | POST | `/api/v1/knowledge-graph/processes` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Create a process |
| 89 | GET | `/api/v1/knowledge-graph/processes` | Yes | Any | Yes | List processes |
| 90 | GET | `/api/v1/knowledge-graph/processes/{process_id}` | Yes | Any | Yes | Get a process by ID |
| 91 | PATCH | `/api/v1/knowledge-graph/processes/{process_id}` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Update a process |
| 92 | GET | `/api/v1/knowledge-graph/processes/{process_id}/inputs-outputs` | Yes | Any | Yes | Process input/output relationships |

### Resource flows

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 93 | POST | `/api/v1/knowledge-graph/resource-flows` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Create a resource flow |
| 94 | GET | `/api/v1/knowledge-graph/resource-flows` | Yes | Any | Yes | List resource flows |
| 95 | GET | `/api/v1/knowledge-graph/resource-flows/{flow_id}` | Yes | Any | Yes | Get a resource flow by ID |
| 96 | PATCH | `/api/v1/knowledge-graph/resource-flows/{flow_id}` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Update a resource flow |

### Traversal

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 97 | POST | `/api/v1/knowledge-graph/traverse` | Yes | Any | Yes | Bounded graph traversal |
| 98 | GET | `/api/v1/knowledge-graph/nodes/{node_id}/connections` | Yes | Any | Yes | One-hop connections |
| 99 | GET | `/api/v1/knowledge-graph/nodes/{node_id}/evidence` | Yes | Any | Yes | Evidence supporting a node |

### Pathways

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 100 | POST | `/api/v1/knowledge-graph/pathways` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Create a symbiosis pathway |
| 101 | GET | `/api/v1/knowledge-graph/pathways` | Yes | Any | Yes | List pathways |
| 102 | GET | `/api/v1/knowledge-graph/pathways/{pathway_id}` | Yes | Any | Yes | Get a pathway by ID (+ stages) |
| 103 | PATCH | `/api/v1/knowledge-graph/pathways/{pathway_id}` | Yes | ADMIN/ANALYST/OPERATOR | Yes | Update a pathway |
| 104 | POST | `/api/v1/knowledge-graph/pathways/{pathway_id}/review` | Yes | ADMIN/ANALYST | Yes | Review a pathway |

### Reference metadata

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 105 | GET | `/api/v1/knowledge-graph/reference/node-types` | No | — | No | Supported graph node types |
| 106 | GET | `/api/v1/knowledge-graph/reference/relationship-types` | No | — | No | Supported relationship types |
| 107 | GET | `/api/v1/knowledge-graph/reference/flow-types` | No | — | No | Supported resource flow types |
| 108 | GET | `/api/v1/knowledge-graph/reference/pathway-statuses` | No | — | No | Supported pathway statuses |
| 109 | GET | `/api/v1/knowledge-graph/reference/relationship-statuses` | No | — | No | Supported relationship statuses |

---

## J. Root

| # | Method | Path | Auth | Roles | Tenant-scoped | Summary |
|---|---|---|---|---|---|---|
| 110 | GET | `/` | No | — | No | Service info (excluded from OpenAPI schema) |

---

## Notes on route registration

- All routes (except root) are mounted under `/api/v1` by `create_app()` in `backend/app/main.py`.
- Two routers share the `/material-intelligence` prefix: `material_intelligence` and `application_suitability`. FastAPI matches them in registration order; paths are distinct (concepts/profiles/observations vs applications/suitability) so there is no collision.
- `knowledge_graph` reference endpoints (105–109) are intentionally unauthenticated (static metadata). All other knowledge-graph endpoints require authentication and are organisation-scoped.
- No duplicate paths or methods were found during inspection.
- Endpoint handler functions perform HTTP concerns only (cookies, status codes, schemas); business logic, transactions, authorisation, and tenant scoping live in the service/repository layers.
