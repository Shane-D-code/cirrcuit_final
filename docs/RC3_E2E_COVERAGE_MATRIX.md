# CIRCUIT RC3 — End-to-End Coverage Matrix

**Purpose:** Map every critical API endpoint and frontend route to a test status and evidence reference.
**Rule:** Never use PASS without evidence. Statuses: PASS, PARTIAL, FAIL, BLOCKED, NOT EVALUATED.
**Evidence convention:** Each row references the artifact that proves the status (test file, Playwright report, screenshot, restore log, etc.).

## Verified baseline (evidence already gathered)

| Area | Result | Evidence |
|---|---|---|
| Backend unit tests | 598 passed, 4 skipped, 0 failed | `backend/app/tests/` run under `circuit_app` role, `circuit_test` DB |
| RLS coverage | 134/136 tables with RLS + FORCE RLS | Direct PostgreSQL introspection (`pg_class.relrowsecurity`/`relforcerowsecurity`) |
| Alembic head | `0042_rls_policy_refinements` | `alembic current` / `alembic heads` |
| alembic check | Documented model-metadata drift (exit 0, diff reported) | `alembic check` output |
| Python runtime | 3.14.5 (venv), native execution | `backend/.venv/bin/python --version` |
| PostgreSQL + PostGIS | Running, accepting connections on localhost:5432 | `pg_isready` |
| Redis | PING → PONG | `redis-cli ping` |
| Health / readiness | Return 200 (OpenAPI registered) | `app.openapi()` introspection; to be confirmed against running server |
| Worker imports | `backend/worker.py` present | Source inspection |
| Frontend unit tests | 55 passed, 9 files | `npm run test` (vitest) |
| FastAPI health/ready routes registered | GET `/api/v1/health`, GET `/api/v1/health/ready` | OpenAPI schema introspection |

## API E2E coverage matrix

Status key: PASS = verified with evidence; PARTIAL = some scenarios pass, gaps documented; FAIL = defect confirmed; BLOCKED = cannot run without external dependency/credential; NOT EVALUATED = not yet tested.

### Authentication, sessions, MFA

| Endpoint | Method | Scenario coverage | Status | Evidence reference |
|---|---|---|---|---|
| `/api/v1/auth/register` | POST | valid registration, duplicate email, invalid payload, missing fields, rate limiting | NOT EVALUATED | — |
| `/api/v1/auth/login` | POST | valid credentials, invalid password, expired session, account inactive | NOT EVALUATED | — |
| `/api/v1/auth/logout` | POST | valid logout, revoked refresh token | NOT EVALUATED | — |
| `/api/v1/auth/refresh` | POST | valid rotation, expired/revoked refresh token | NOT EVALUATED | — |
| `/api/v1/auth/me` | GET | valid token, missing token, expired token | NOT EVALUATED | — |
| `/api/v1/sessions` | GET | list sessions, revoke all, revoke single | NOT EVALUATED | — |
| `/api/v1/mfa/*` | POST/GET | enrol start/confirm, status, verify, disable, break-glass disable | NOT EVALUATED | — |
| CSRF token | GET | issue token, cookie handling | NOT EVALUATED | — |

### Organisations, memberships, invitations, verification, permits, users

| Endpoint | Method | Scenario coverage | Status | Evidence reference |
|---|---|---|---|---|
| `/api/v1/organisations/*` | GET/POST/PATCH | create (admin), read own, cross-tenant 404, insufficient role | NOT EVALUATED | — |
| `/api/v1/memberships/*` | GET/POST/PATCH | list, create, switch context, revoke, cross-tenant | NOT EVALUATED | — |
| `/api/v1/invitations/*` | GET/POST | create, accept, pending, revoke, duplicate | NOT EVALUATED | — |
| `/api/v1/verification/*` | GET/POST | submit, queue, start-review, review approve/reject | NOT EVALUATED | — |
| `/api/v1/permits/*` | GET/POST/PATCH | create, list, review, expired/expiring, operator-only | NOT EVALUATED | — |
| `/api/v1/users/me` | GET/PATCH | read/update own profile | NOT EVALUATED | — |

### Document ingestion (upload → malware scan → parse → OCR → extract → review)

| Endpoint | Method | Scenario coverage | Status | Evidence reference |
|---|---|---|---|---|
| `/api/v1/ingestion/documents` | POST | valid upload, oversized, unsupported format, corrupted PDF, password-protected PDF, malware file, duplicate | NOT EVALUATED | — |
| `/api/v1/ingestion/documents` | GET | list, pagination, cross-tenant isolation | NOT EVALUATED | — |
| `/api/v1/ingestion/documents/{id}` | GET/PATCH/DELETE | read, update metadata, soft-delete, invalid ID | NOT EVALUATED | — |
| `/api/v1/ingestion/documents/{id}/download` | GET | download original, hash verification, missing file | NOT EVALUATED | — |
| `/api/v1/ingestion/documents/{id}/extract` | POST | start extraction, retry, missing document | NOT EVALUATED | — |
| `/api/v1/ingestion/documents/{id}/extraction` | GET | latest result, version history, compare | NOT EVALUATED | — |
| `/api/v1/ingestion/jobs/*` | GET/POST | list jobs, cancel, retry, stages, worker failure | NOT EVALUATED | — |
| Malware scan records | — | scan result (CLEAN/INFECTED/ERROR), quarantine key | NOT EVALUATED | — |

### Material intelligence (profiles, observations, concepts, aliases, applications, requirements, suitability)

| Endpoint group | Status | Evidence reference |
|---|---|---|
| Profiles (CRUD, completeness, statistics) | NOT EVALUATED | — |
| Observations (create, validate, review, supersede, versions, conditions, compare) | NOT EVALUATED | — |
| Property definitions / material concepts | NOT EVALUATED | — |
| Aliases (CRUD) | NOT EVALUATED | — |
| Applications + requirements (+ versions) | NOT EVALUATED | — |
| Suitability (evaluate, compare-multi, list, status) | NOT EVALUATED | — |

### Materials ML (quality, anomalies, property prediction)

| Endpoint group | Status | Evidence reference |
|---|---|---|
| predict-properties / train | NOT EVALUATED | — |
| predictions list, quality profile, history, consistency | NOT EVALUATED | — |
| detect-anomalies, anomalies list, review anomaly | NOT EVALUATED | — |
| prediction record review | NOT EVALUATED | — |

### ML intelligence (datasets, features, models, forecasts, drift, anomaly, matching, predictive exchange, recommendations, predictions)

| Endpoint group | Status | Evidence reference |
|---|---|---|
| datasets / features extract+validate | NOT EVALUATED | — |
| models register/list | NOT EVALUATED | — |
| forecasts (generate, backtest, supply-demand, gap, mark-stale) | NOT EVALUATED | — |
| drift detect / records | NOT EVALUATED | — |
| anomalies (univariate, multivariate, grouped) | NOT EVALUATED | — |
| matching rank, supply-demand-opportunities | NOT EVALUATED | — |
| predictive exchange (matches/rank, opportunities, risks, cost-estimate, alerts, conversions) | NOT EVALUATED | — |
| recommendations (material-to-application, opportunities, processing requirements) | NOT EVALUATED | — |
| predictions (classify, property predict/train, prediction records) | NOT EVALUATED | — |

### Listings (supply and demand)

| Endpoint group | Status | Evidence reference |
|---|---|---|
| Supply listings (CRUD, submit, publish, reject, resubmit, pause, resume, close, public) | NOT EVALUATED | — |
| Demand listings (CRUD, submit, publish, reject, resubmit, pause, resume, close, public) | NOT EVALUATED | — |
| Cross-tenant listing modification (403/404) | NOT EVALUATED | — |

### Matches (deterministic engine)

| Endpoint group | Status | Evidence reference |
|---|---|---|
| run, runs, invalidate, recommended, results, decisions | NOT EVALUATED | — |
| compare, nearby-supply, delivery-locations, scoring-configs, cost-assumption-profiles | NOT EVALUATED | — |
| re-evaluate / re-evaluation-check | NOT EVALUATED | — |

### Quotations and orders

| Endpoint group | Status | Evidence reference |
|---|---|---|
| Quotes (request, inbox, submit, cancel, offers, accept→order, counteroffer, reject, withdraw) | NOT EVALUATED | — |
| Orders (list, get, history, transition) | NOT EVALUATED | — |

### Fulfilment (shipments, loads, custody, disputes, transporters)

| Endpoint group | Status | Evidence reference |
|---|---|---|
| Orders (create draft, accept) | NOT EVALUATED | — |
| Shipments (create, schedule, dispatch, cancel, loads) | NOT EVALUATED | — |
| Loads (dispatch, deliver, weight constraints) | NOT EVALUATED | — |
| Custody events (append, list, hash-chained) | NOT EVALUATED | — |
| Buyer receipts (confirm/partial/reject) | NOT EVALUATED | — |
| Disputes (create, list, resolve admin) | NOT EVALUATED | — |
| Transporters (register, verify, permits, rate-cards, service-areas, vehicles) | NOT EVALUATED | — |
| Environmental impacts | NOT EVALUATED | — |

### Reports

| Endpoint group | Status | Evidence reference |
|---|---|---|
| Generate report PDF, list, get, download, snapshots | NOT EVALUATED | — |

### Standards

| Endpoint group | Status | Evidence reference |
|---|---|---|
| CRUD standard, editions, clauses, governance lifecycle | NOT EVALUATED | — |

### Policy (sources, authorities, documents, clauses, obligations, applicability rules, compliance assessments, profiles, extractions, ML, change intelligence, exchange integration)

| Endpoint group | Status | Evidence reference |
|---|---|---|
| All policy endpoints | NOT EVALUATED | — |

### Evidence access grants, audit events, notifications, knowledge graph

| Endpoint group | Status | Evidence reference |
|---|---|---|
| Evidence access grants (grant, list, active, revoke) | NOT EVALUATED | — |
| Audit events (list) | NOT EVALUATED | — |
| Notifications (list, deliver) | NOT EVALUATED | — |
| Knowledge graph (facilities, nodes, relationships, resource-flows, pathways, traverse, reference) | NOT EVALUATED | — |

### Cross-cutting API scenarios (applied across groups)

| Scenario | Status | Evidence reference |
|---|---|---|
| Unauthenticated access (401) | NOT EVALUATED | — |
| Insufficient role (403) | NOT EVALUATED | — |
| Cross-tenant access (403/404) | NOT EVALUATED | — |
| Expired session / revoked access | NOT EVALUATED | — |
| Rate limiting | NOT EVALUATED | — |
| Pagination | NOT EVALUATED | — |
| Search and filtering | NOT EVALUATED | — |
| Concurrent updates | NOT EVALUATED | — |
| Transaction rollback | NOT EVALUATED | — |
| Database failure | NOT EVALUATED | — |
| Worker failure | NOT EVALUATED | — |
| Missing external dependency | NOT EVALUATED | — |
| Error envelope (no sensitive disclosure) | NOT EVALUATED | — |
| Boundary and malformed input | NOT EVALUATED | — |

## Frontend E2E coverage matrix (Playwright)

| Route / workflow | Critical scenarios | Status | Evidence reference |
|---|---|---|---|
| `/login` | render, valid login, invalid credentials, loading, error | NOT EVALUATED | — |
| `/register` | org registration, validation, success | NOT EVALUATED | — |
| `/overview` | render, empty state, refresh | NOT EVALUATED | — |
| `/account` | profile update, permission-denied | NOT EVALUATED | — |
| `/materials/*` | library, explorer, detail, aliases, properties, evidence | NOT EVALUATED | — |
| `/materials/documents` + `/review` | upload, loading, empty, error, review | NOT EVALUATED | — |
| `/materials/assessments/*` | new assessment, history, reports, applications, snapshots | NOT EVALUATED | — |
| `/compliance/*` | standards library, obligations, applicability rules, profiles, assessments, search, assistant | NOT EVALUATED | — |
| `/intelligence/*` | quality, forecasting, recovery, predictive, governance | NOT EVALUATED | — |
| `/network/*` | facilities, processes, flows, graph | NOT EVALUATED | — |
| `/exchange/*` | listings, demand, opportunities, review-queue | NOT EVALUATED | — |
| `/matches/*` | dashboard, recommended, run, results, comparison | NOT EVALUATED | — |
| `/transactions/*` | quotes, orders, shipments, custody, delivery, disputes | NOT EVALUATED | — |
| `/commercial/*` | quotes, offers, orders, notifications | NOT EVALUATED | — |
| `/fulfilment/*` | shipments, custody timeline, delivery confirmation, disputes, map | NOT EVALUATED | — |
| `/administration/*` | users/roles, audit, health, memberships, invitations, verification, permits, evidence-access | NOT EVALUATED | — |

### Cross-cutting frontend scenarios

| Scenario | Status | Evidence reference |
|---|---|---|
| Authentication and logout | NOT EVALUATED | — |
| Organisation registration and verification | NOT EVALUATED | — |
| Membership and invitations | NOT EVALUATED | — |
| Material creation and editing | NOT EVALUATED | — |
| Document uploads | NOT EVALUATED | — |
| Document extraction and review | NOT EVALUATED | — |
| Material intelligence | NOT EVALUATED | — |
| Standards intelligence | NOT EVALUATED | — |
| Regulatory compliance | NOT EVALUATED | — |
| Listings | NOT EVALUATED | — |
| Buyer and supplier workflows | NOT EVALUATED | — |
| Matching | NOT EVALUATED | — |
| Quotations | NOT EVALUATED | — |
| Orders | NOT EVALUATED | — |
| Logistics and fulfilment | NOT EVALUATED | — |
| Notifications | NOT EVALUATED | — |
| Reporting | NOT EVALUATED | — |
| ML dashboards | NOT EVALUATED | — |
| Administrative workspaces | NOT EVALUATED | — |

### Defect detection (to be confirmed via Playwright)

| Check | Status | Evidence reference |
|---|---|---|
| Blank pages | NOT EVALUATED | — |
| Unhandled JavaScript exceptions | NOT EVALUATED | — |
| Broken routes | NOT EVALUATED | — |
| Failed API requests | NOT EVALUATED | — |
| Missing assets | NOT EVALUATED | — |
| Infinite loading | NOT EVALUATED | — |
| Broken dialogs | NOT EVALUATED | — |
| Non-functional buttons | NOT EVALUATED | — |
| Misleading success notifications | NOT EVALUATED | — |
| Accessibility problems | NOT EVALUATED | — |
| Mobile and desktop layouts | NOT EVALUATED | — |

## Full industrial workflow E2E coverage (Workstream A4)

| Step | Description | Status | Evidence reference |
|---|---|---|---|
| 1 | Create supplier organisation | NOT EVALUATED | — |
| 2 | Create buyer organisation | NOT EVALUATED | — |
| 3 | Verify both organisations | NOT EVALUATED | — |
| 4 | Upload industrial documents | NOT EVALUATED | — |
| 5 | Run malware scanning | NOT EVALUATED | — |
| 6 | Extract document content | NOT EVALUATED | — |
| 7 | Review and approve extracted evidence | NOT EVALUATED | — |
| 8 | Build material quality profiles | NOT EVALUATED | — |
| 9 | Evaluate material suitability | NOT EVALUATED | — |
| 10 | Evaluate regulatory applicability | NOT EVALUATED | — |
| 11 | Create supplier listing | NOT EVALUATED | — |
| 12 | Create buyer demand | NOT EVALUATED | — |
| 13 | Generate candidate matches | NOT EVALUATED | — |
| 14 | Evaluate commercial compatibility | NOT EVALUATED | — |
| 15 | Generate quotation | NOT EVALUATED | — |
| 16 | Create order | NOT EVALUATED | — |
| 17 | Arrange logistics | NOT EVALUATED | — |
| 18 | Record dispatch | NOT EVALUATED | — |
| 19 | Record custody and transport events | NOT EVALUATED | — |
| 20 | Confirm delivery | NOT EVALUATED | — |
| 21 | Record inspection and acceptance | NOT EVALUATED | — |
| 22 | Generate transaction and audit reports | NOT EVALUATED | — |

### Multi-tenant E2E

| Condition | Status | Evidence reference |
|---|---|---|
| Workflow with tenant 1 | NOT EVALUATED | — |
| Workflow with tenant 2 | NOT EVALUATED | — |
| Workflow with tenant 3 | NOT EVALUATED | — |
| Multiple roles (ADMIN, ANALYST, OPERATOR, VIEWER) | NOT EVALUATED | — |
| No cross-tenant access | NOT EVALUATED | — |

## Acceptance summary (as of this report)

- Every critical workflow: NOT EVALUATED (Playwright E2E not yet executed)
- Cross-tenant access: NOT EVALUATED
- All critical frontend routes render: NOT EVALUATED
- All major buttons and forms work: NOT EVALUATED
- No critical browser-console errors: NOT EVALUATED
- All failures documented: N/A (no E2E failures recorded yet)

> The matrix above is the tracking instrument. Rows move from NOT EVALUATED → PASS/PARTIAL/FAIL only as tests are executed and evidence is recorded in `data/rc3/evidence/`. Backend unit tests (598 passed) and frontend unit tests (55 passed) are the only executed suites so far; they cover logic but not full HTTP E2E or browser E2E.
