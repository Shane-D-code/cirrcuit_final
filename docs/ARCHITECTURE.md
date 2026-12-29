# CIRCUIT Architecture

**Status:** Batch 05 (v0.4.0)
**Scope:** Industrial knowledge graph, circular resource relationship intelligence and
explainable supply-demand matching.
Batch 01 foundation (identity, organisation tenancy, audit foundations, health checks, API contracts
and the React application shell) and Batch 04 (material ontology, scientific material profiles,
material–application compatibility, knowledge graph) are extended but not replaced. Batch 05
(Phase 4, explainable matching) adds:
- Graph node registry and typed relationship model with evidence and provenance.
- Facility and industrial process models with process versioning.
- Industrial resource flow model (potential vs actual flows distinguished).
- Industrial symbiosis pathway model.
- Bounded, organisation-scoped graph traversal.
- Graph traversal, relationship governance and tenant isolation.
- Graph Explorer frontend (React + dependency-free SVG graph canvas).
- Material profiles linked to canonical MaterialConcept.
- Scientific property observations with raw/normalised value preservation.
- Structured measurement conditions (temperature, pressure, basis, etc.).
- Evidence provenance linked to observations.
- Property validation with type/unit/dimension checks.
- Evidence reliability classifications (separate from scientific uncertainty).
- Variability statistics with disclosure of sample counts and exclusions.
- Profile completeness assessment.
- Property comparability engine with deterministic outcomes.
- Historical observations with versioned audit trail.
- Multi-application evaluation workflow.

## 1. Architectural goals

CIRCUIT is designed around these constraints:

1. **Modular monolith first.** One deployable backend and one frontend, with hard internal
   boundaries between HTTP, business services, persistence and transport concerns. Domain modules
   can later be extracted without rewriting the core.
2. **API-first.** Every frontend interaction uses a documented, versioned REST endpoint under
   `/api/v1`. The frontend never reaches into a database or a private backend module.
3. **Evidence and traceability by default.** Every material, analysis or exchange will eventually
   need to reference source documents, evidence, confidence scores, model/algorithm versions and
   append-only audit events. Batch 01 establishes the audit table, UUID identifiers and versioned
   API boundary that those features will use.
4. **Local-first development.** PostgreSQL/PostGIS run natively on macOS through Homebrew. Docker
   is not required. Deployment configuration is kept out of application code so containers or cloud
   infrastructure can be added later.
5. **Security boundaries are explicit.** Browser code receives only the data it needs. Tenant
   scoping is derived from the authenticated identity, not from user-supplied identifiers.
6. **No pretend functionality.** Unimplemented modules are clearly labelled placeholders and
   metrics show honest empty states.

## 2. System context

```mermaid
flowchart LR
    U[Browser user] -->|HTTPS locally: HTTP| FE[React 19 + Vite<br/>localhost:5173]
    FE -->|Axios /api/v1<br/>Bearer access token + HttpOnly refresh cookie| API[FastAPI modular monolith<br/>localhost:8000]
    API --> SVC[Domain services]
    SVC --> REPO[Repositories]
    REPO --> DB[(PostgreSQL 18<br/>+ PostGIS 3.7)]
    API --> LOG[Structured JSON logs]
    API -. future .-> AI[Scientific material intelligence / evidence]
    API -. future .-> KG[Industrial knowledge graph]
    API -. future .-> OPT[ECHO-Match / PATHFINDER / SYNERGY-OPT]
    API -. future .-> TWIN[Digital twin]
    API -. future .-> PP[Material passports / orchestrator]
```

Batch 01 implements the solid path. Dashed components are planned domain modules that will plug into
the same API and audit framework.

## 3. Backend architecture

### 3.1 Layer map

```text
backend/app/
├── main.py                 create_app(), middleware wiring, router inclusion, lifespan
├── core/
│   ├── config.py           Settings (pydantic-settings), fail-fast validation, cached accessor
│   ├── security.py         Argon2id hashing, JWT access tokens, refresh-token helpers, slugify
│   ├── logging.py          JSON log formatter, request-id context variable, Uvicorn integration
│   ├── exceptions.py       AppError hierarchy, error envelope, exception handlers
│   └── middleware.py       RequestContextMiddleware: correlation, security headers, access log, 500 safety net
├── api/
│   ├── dependencies.py     get_db, bearer auth, get_current_user, require_roles, service factories
│   └── v1/
│       ├── router.py       aggregates feature routers
│       └── endpoints/      health.py, auth.py, users.py, organisations.py, audit_events.py, ingestion.py
├── services/               AuthService, UserService, OrganisationService, AuditService
├── repositories/           OrganisationRepository, UserRepository, RefreshTokenRepository, AuditEventRepository
├── models/                 SQLAlchemy 2 mapped classes
├── schemas/                Pydantic v2 request/response contracts
├── db/                     Base + mixins, engine, SessionLocal, get_db
├── modules/ingestion/      document ingestion domain: models, repositories, service, storage,
│                           validators, processors, workers, schemas (Batch 02 Prompt 01)
└── tests/                  pytest suite with isolated PostgreSQL test database
```

**Dependency rule:** endpoints may import schemas, dependencies and services; services may import
repositories, models, core utilities and schemas; repositories import models and SQLAlchemy; models
import only the db base. No reverse imports.

### 3.2 Request lifecycle

```mermaid
sequenceDiagram
    participant B as Browser
    participant C as CORSMiddleware
    participant R as RequestContextMiddleware
    participant E as FastAPI route / exception handlers
    participant S as Service
    participant D as PostgreSQL

    B->>C: HTTP request + Origin + optional Bearer token
    C->>R: allowed origin
    R->>R: validate/generate X-Request-ID, start timer, set contextvar
    R->>E: call_next(request)
    E->>E: Pydantic validation, auth dependency, RBAC dependency
    E->>S: call use case with validated schema + current user
    S->>D: repository query within caller's organisation_id
    D-->>S: rows
    S->>S: commit transaction + append audit event
    S-->>E: ORM object / AuthResult
    E-->>R: response model or AppError mapped to error envelope
    R->>R: add security headers, X-Request-ID, structured log
    R-->>C: response
    C-->>B: response + CORS headers
```

- **CORS is the outermost layer** so even responses produced by the request-context safety net carry
  the correct `Access-Control-Allow-Origin` headers for allowlisted origins.
- `RequestContextMiddleware` catches unexpected exceptions, logs them with traceback server-side and
  returns a sanitised `internal_error` envelope. Clients never receive stack traces.
- Every response includes `X-Request-ID` (client-supplied values are accepted only if they match
  `[A-Za-z0-9._-]{1,64}`), `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`,
  `Permissions-Policy`, and HSTS in production.
- Application logs are single-line JSON including timestamp, level, logger, message, request ID and
  request metadata (`method`, `path`, `status_code`, `duration_ms`, `client_ip`). Bodies,
  `Authorization` headers, cookies and passwords are never logged.

### 3.3 Service and repository responsibilities

| Layer | Owns | Must not do |
|---|---|---|
| Endpoint | HTTP status, response models, reading/setting cookies, dependency injection | Build SQL, contain business rules or transaction logic |
| Service | Authorisation checks, tenant boundary, uniqueness checks, password/token logic, audit events, commit/rollback | Accept `Request`/`Response` objects, leak ORM objects to the browser |
| Repository | Query construction, locking (`SELECT … FOR UPDATE`), persistence primitives | Commit transactions, enforce business policy |
| Model | Schema mapping, defaults, constraints | Hold transport or validation-only rules |

ORM objects are never returned directly from endpoints; routes validate through Pydantic response
models (`UserRead`, `OrganisationRead`, etc.). Request schemas use `extra="forbid"` so clients cannot
inject fields such as `role`, `organisation_id`, `is_active` or `password_hash`.

### 3.4 Registration and organisation semantics

Public self-service registration is an organisation-creating flow:

1. `POST /api/v1/auth/register` accepts `email`, `password`, `full_name`, `organisation_name`.
2. `AuthService.register` checks email uniqueness, creates an `Organisation` with a unique slug
   (collisions receive a short random suffix), creates an `ADMIN` user and writes `auth.registered`
   audit event in one transaction.
3. The new user is `is_verified=false`; email verification is future work.
4. `POST /api/v1/organisations` is an admin-only primitive for creating additional organisation
   records. It records the audit event under the actor's organisation and does not move the actor or
   change the caller's tenant boundary. Multi-organisation membership is intentionally out of scope
   for Batch 01; a future membership model can replace this primitive without changing existing
   endpoints.

### 3.5 Tenant isolation

Every tenant-owned row carries `organisation_id`. The current organisation is always
`current_user.organisation_id` loaded from the database in `get_current_user`; it is never read from
a request parameter or body.

- `GET /organisations/me` and `PATCH /organisations/me` always operate on the caller's organisation.
- `GET /organisations/{organisation_id}` requires `ADMIN` and first compares the path UUID to the
  caller's organisation. A mismatch raises the same `404 organisation_not_found` as a missing row, so
  cross-tenant existence is not disclosed.
- `GET /audit-events` filters on `current_user.organisation_id`.
- `OrganisationRepository` receives an explicit `organisation_id`; future repositories must follow
  the same pattern (`get_for_organisation(organisation_id, entity_id)`), never an unscoped
  `get_by_id_for_request`.

### 3.6 Authentication architecture

| Concern | Design |
|---|---|
| Password storage | Argon2id via `argon2-cffi` (`time_cost=3`, `memory_cost=65536 KiB`, `parallelism=4`, 32-byte hash, 16-byte salt). Password policy: 12–128 chars, lowercase + uppercase + digit. |
| Access token | JWT, HS256, 15 minutes by default. Claims: `sub`, `org`, `role`, `type="access"`, `jti`, `iat`, `exp`, `iss="circuit"`, `aud="circuit-api"`. Validated for signature, expiry, issuer, audience, required claims and token type. |
| Refresh token | Opaque `secrets.token_urlsafe(48)` value (384 bits of entropy). Only its SHA-256 hex digest is stored. Delivered as an HttpOnly cookie, `SameSite=Lax`, `Path=/api/v1/auth`, `Secure` in production, max-age 7 days. |
| Rotation | Each refresh locks the token row (`FOR UPDATE`), marks it revoked with `revoked_at` and `replaced_by_id`, inserts a new hashed token in the same `family_id`, commits, and sets a new cookie. |
| Reuse detection | Presenting an already-revoked token revokes every unrevoked token in the family, writes `auth.refresh_token_reuse_detected`, commits and returns `401 refresh_token_reused`. |
| Logout | Cookie-based; revokes the token's whole family, writes `auth.logout` if the token was active, clears the cookie and returns `204`. Idempotent for missing/unknown tokens. |
| Access-token revocation | Access tokens are stateless and expire quickly. User deactivation or organisation deactivation is checked on every authenticated request, so disabled principals lose access immediately even before token expiry. |

Token validation failures return `401` with `WWW-Authenticate: Bearer`; disabled users and
organisations are rejected as `invalid_token`.

**Access-token handling strategy in the browser:** the access token lives only in the in-memory
Zustand store, not in Web Storage, so an XSS payload cannot read a persisted token from
`localStorage`. On a full page reload, `AuthBootstrap` performs one cookie-based refresh to restore
the session. Axios injects the Bearer header from the store; a `401` on a normal API call triggers a
single-flight refresh and retries the original request once. Concurrent `401`s share the same
refresh promise, preventing duplicate rotation of one refresh token. If refresh fails, local auth
state is cleared and protected routes redirect to `/login`. Logout uses a bare client without
interceptors so an expired access token cannot block revocation of the refresh cookie.

### 3.7 Configuration and startup

`Settings` in `app/core/config.py` loads `backend/.env` regardless of the current working directory
and allows environment variables to override it. Validation runs before the app is created:

- `JWT_SECRET_KEY` must not be `CHANGE_ME` and must be at least 32 characters.
- Database URLs must use `postgresql+psycopg://`.
- `API_PREFIX` must start with `/` and not end with `/`.
- In production, `DEBUG` must be false and `REFRESH_COOKIE_SECURE` must be true.

The application never calls `Base.metadata.create_all()`. Schema changes are applied only through
Alembic (`make migrate`). Startup does not require a database connection; the readiness endpoint
reports database and PostGIS availability.

### 3.8 Database sessions and pooling

`app/db/session.py` creates a synchronous SQLAlchemy engine using Psycopg 3 with:

- `pool_pre_ping=True` to discard dead connections,
- `pool_size=5`, `max_overflow=10`, `pool_timeout=10`, `pool_recycle=1800`.

`get_db` yields one session per request and always closes it; exceptions trigger a rollback before
the error is propagated. Session maker uses `autoflush=False`, `expire_on_commit=False`. Tests
override `get_db` with one session per test bound to an outer transaction using
`join_transaction_mode="create_savepoint"`, so service-level `commit()` releases a savepoint and the
outer transaction is rolled back after the test.

### 3.9 Health and readiness

- `GET /api/v1/health` is a pure liveness check; it does not touch the database.
- `GET /api/v1/health/ready` runs `SELECT 1` and reads `pg_extension.extversion` for `postgis`.
  It returns `200` only when both database connectivity and PostGIS are present; otherwise it
  returns a structured `503` readiness response. Database errors are logged, not echoed.

## 4. Frontend architecture

### 4.1 Layer map

```text
frontend/src/
├── main.tsx                 React 19 createRoot + StrictMode
├── app/
│   ├── App.tsx              Providers + AuthBootstrap + AppRouter
│   ├── providers.tsx        TanStack QueryClient with conservative defaults
│   ├── router.tsx           Public auth routes + protected AppShell routes
│   ├── navigation.ts        Single source of truth for sidebar/header metadata
│   └── NotFoundPage.tsx
├── components/
│   ├── layout/              AppShell, Sidebar, Header, AuthLayout, PageContainer
│   ├── common/              LoadingState, ErrorState, EmptyState, ModulePlaceholder
│   └── ui/                  Button, Card, Badge, Input, Textarea, Alert
├── features/
│   ├── auth/                AuthBootstrap, ProtectedRoute, LoginPage, RegisterPage
│   ├── overview/            OverviewPage + metric/status/workflow/activity/actions components
│   ├── resources/           labelled placeholder
│   ├── compatibility/       labelled placeholder
│   ├── transformation/      labelled placeholder
│   ├── optimisation/        labelled placeholder
│   ├── digital-twin/        labelled placeholder
│   ├── passports/           labelled placeholder
│   ├── reports/             labelled placeholder
│   └── settings/            functional profile, organisation and session management
├── hooks/                   usePlatformHealth, useAuditEvents, useOrganisation, useUpdateProfile, useLogout, useAuth
├── services/                api.ts, auth, health, organisation, user, audit
├── stores/                  authStore (in-memory session), uiStore (sidebar)
├── types/                   API contract types
├── utils/                   apiError normalisation, formatters, cn
├── styles/index.css         Tailwind layers + design primitives
└── test/                    setup, fixtures, renderWithProviders
```

### 4.2 State ownership

| State | Owner | Reason |
|---|---|---|
| Session user, access token, auth status | Zustand `authStore` (memory only) | Needed by Axios interceptors outside React and by route guards |
| Sidebar drawer | Zustand `uiStore` | Small cross-component UI state |
| Server data (health, organisation, audit activity, mutations) | TanStack Query | Caching, invalidation, loading/error states, retry policy |
| Form values and validation | React Hook Form + Zod | Local form lifecycle, accessible field errors |
| Page-local UI (account menu, API messages) | `useState` | No cross-page sharing needed |

### 4.3 Routing and guards

- `/login`, `/register` are public. An already authenticated visitor is redirected away.
- All application routes are children of `ProtectedRoute` and `AppShell`.
- While `authStore.status === "loading"`, `ProtectedRoute` shows a full-page "Checking your session…"
  state, never a flash of protected content.
- Unauthenticated navigation to a protected URL redirects to `/login` with the original location in
  router state; a successful sign-in returns the user there.
- Unknown paths inside the shell render a clear 404 page.

### 4.4 Application shell and design system

- **Visual language:** near-black and deep-green surfaces, emerald/lime accents, restrained cyan
  highlights, fine borders, monospaced metadata labels, controlled radial gradients, subtle grid
  texture and short fade transitions. No neon borders or fabricated analytics.
- **Sidebar:** logo, nine navigation entries grouped as Intelligence and Workspace, each with a
  Lucide icon, hover state, active highlight and `aria-current` via `NavLink`. On screens below
  `lg`, it becomes an overlay drawer opened from the header and closed on navigation, overlay click
  or the close button. The separate account menu closes on outside click, Escape or navigation.
- **Header:** breadcrumb + page title from `navigation.ts`, global search placeholder (visibly
  disabled, marked Soon), notifications placeholder (disabled, marked coming soon), account menu
  with user identity, Settings link and Sign out. No dead operational-looking controls.
- **Overview:** welcome panel, four honest empty-state metrics, a target workflow explanation with
  explicit "not active in Batch 01" messaging, live platform status from the health endpoints,
  real organisation-scoped audit activity, and working quick links.
- **Settings:** functional profile update (`PATCH /users/me`), organisation update
  (`PATCH /organisations/me`, admin-only controls with read-only presentation for other roles) and
  session sign-out.
- **Placeholders:** every unbuilt module displays a "Planned module / Not implemented in Batch 01"
  header, planned capabilities, and a current-boundary statement. No mock data, no simulated
  optimisations and no fake buttons.

### 4.5 API error normalisation

`utils/apiError.ts` converts Axios errors, network failures and application errors into an
`ApiRequestError` with `status`, `code`, `message`, `details` and `requestId`. Backend validation
details are mapped to form fields. Raw stack traces and backend internals are never rendered.
Network failures produce a plain-language message explaining that the CIRCUIT API cannot be reached.

### 4.6 Maps and charts foundation

`maplibre-gl` and `recharts` are installed as the approved stack foundations for the Digital Twin
and later reporting modules. Batch 01 does not render a map or chart because there is no real
geospatial or time-series data yet; rendering placeholder charts would conflict with the honest
empty-state principle. This is documented as a deliberate non-use, not hidden functionality.

## 5. Testing architecture

### Backend

- `app/tests/conftest.py` loads `backend/.env`, chooses `TEST_DATABASE_URL`, refuses any database
  name not ending `_test`, and forces `APP_ENV=test`, `DEBUG=false`, `DATABASE_URL=<test url>` before
  importing the application.
- Session fixture disposes the pool, runs `alembic downgrade base` then `alembic upgrade head` on the
  test database, proving migrations execute from scratch. Each test gets a savepoint-backed session
  and an overridden `get_db`, then rolls back.
- Tests cover health, readiness/PostGIS, OpenAPI availability, error envelopes, CORS, schema
  creation, UTC/UUID defaults, append-only trigger, Argon2 hashing, duplicate/invalid registration,
  login, access-token validation (missing, malformed, tampered, expired, wrong type), refresh
  rotation, reuse detection, logout revocation, profile updates, RBAC, admin organisation creation,
  tenant isolation and audit-leak prevention.

### Frontend

- Vitest + jsdom + React Testing Library + user-event, with a fresh QueryClient and `MemoryRouter`
  per test in `test/render.tsx`.
- Auth pages are tested for rendering, client-side validation without API calls, valid submission
  payload and session storage, understood API error messages, registration conflict handling and
  redirect after registration.
- Application tests render the real `App` / `AppRoutes` with service modules mocked: shell/dashboard
  rendering with honest empty states, unauthenticated redirect, loading session state, sidebar
  navigation to a labelled placeholder, and logout clearing auth state and returning to login.
- `vite.config.ts` sets `testTimeout: 15000` to accommodate slower jsdom form typing; this does not
  weaken assertions.

## 6. Deployment and local-first separation

- Local development uses native processes and Homebrew PostgreSQL/PostGIS; no Docker requirement.
- Configuration is entirely environment-driven (`APP_ENV`, `DATABASE_URL`, `CORS_ORIGINS`, etc.).
- Scripts keep runtime PIDs/logs in git-ignored `.run/`; local secrets live only in git-ignored
  `.env` files.
- A future deployment can package the same FastAPI app behind an HTTPS reverse proxy and serve the
  Vite `dist/` bundle from a static host/CDN. Required production changes (TLS termination, secure
  cookies, secret manager, migrations job, restricted CORS, CSP, rate limiting) are listed in
  [SECURITY.md](SECURITY.md). No deployment manifests are claimed to exist in Batch 01.

## 7. Extension pattern for future domain modules

A new CIRCUIT domain module should follow this path:

1. Add models and an Alembic migration; include `organisation_id` on every tenant-owned table and
   choose UTC timezone-aware timestamps and UUID PKs.
2. Add Pydantic request/response schemas; forbid unknown fields on writes.
3. Add a repository that filters by `organisation_id`; never expose an unscoped lookup to endpoints.
4. Add a service that takes `current_user`, enforces roles, commits atomically and appends audit
   events (`action`, `entity_type`, `entity_id`, structured metadata including model/algorithm
   versions where relevant).
5. Add thin endpoints under `/api/v1/<module>` and include their router in `api/v1/router.py`.
6. Add API tests for happy paths, validation, authorization, tenant isolation, persistence and audit.
7. Add a feature folder in `frontend/src/features/<module>` with service functions, TanStack Query
   hooks and components. Replace the corresponding placeholder page.
8. Update `docs/API_CONTRACTS.md`, `docs/DATABASE_SCHEMA.md` and the roadmap.

The ingestion module (`app/modules/ingestion`, Batch 02 Prompt 01) is the first domain module
built on this pattern: tenant-scoped repositories, a service layer behind thin endpoints, UUID +
organisation-scoped storage, persisted ingestion jobs with bounded retries, and processing events.
Prompt 02 will plug scientific extraction into the processor interface and the verified document
registry it establishes.

Existing interfaces (`CurrentUser`, `AdminUser`, service factories, error envelope, audit helper,
frontend query client, route guard, layout) are stable extension points and should remain
backward-compatible within `/api/v1`.

## 8. Industrial knowledge graph (Batch 04)

Batch 04 adds a domain-level knowledge graph on the existing PostgreSQL + SQLAlchemy foundation (no
Neo4j, no marketplace, no automatic buyer-seller matching). It follows the same layered pattern:
endpoints handle HTTP, services own transactions/authorisation/tenant-scoping/audit, repositories build
SQLAlchemy statements, and Pydantic v2 schemas validate input and output.

### 8.1 Models

`GraphNode` (registry entry pointing at a domain entity, never duplicating it), `GraphRelationship`
(typed, directed relationship with status, verification, confidence metadata, validity period and
provenance), `GraphRelationshipEvidence`, `Facility`, `IndustrialProcess` (+ version history),
`ResourceFlow` (potential vs actual flows strictly distinguished), `IndustrialSymbiosisPathway`
(+ stages) and `GraphReviewEvent` (append-only audit of relationship/pathway review actions).

### 8.2 Tenant isolation and security

Every graph query enforces organisation access derived from the authenticated user. Client-supplied
tenant IDs are never trusted. Cross-tenant traversal returns `404`. Relationship verification/rejection
and pathway review are gated to ADMIN/ANALYST. All mutations write append-only audit rows.

### 8.3 Traversal

Bounded, organisation-scoped traversal (default depth 2, hard ceiling 10) with node/relationship/status
filters, cycle prevention and no cross-tenant or unbounded recursive queries.

### 8.4 Frontend

`KnowledgeGraphExplorer` at `/knowledge-graph` with left search/filters, a centre dependency-free SVG
graph canvas (zoom, pan, fit-to-screen, status-styled nodes/edges), right node/relationship detail
panel, and a mobile bottom-sheet + list fallback, following the botanical green/cream design language.

## 9. Known architectural limitations

- Synchronous service/database calls inside `def` endpoints rely on FastAPI's thread pool. This is
  appropriate for Batch 01; long-running scientific computations should become background jobs.
- Access tokens cannot be revoked individually before expiry; short lifetimes and per-request
  active-user/organisation checks mitigate this.
- Audit entries are append-only at the database trigger level, but a database owner can still drop
  the trigger. Production separation of migration and runtime roles is required.
- No outbox/event bus exists yet; audit events are written in the same transaction as the change.
- Frontend bundle is a single chunk (~543 kB minified, ~167 kB gzip) with a Vite size advisory;
  route-level code splitting is a sensible later optimisation once placeholder pages gain weight.
- Search, notifications and geospatial rendering are foundations/placeholders only.
- Row-Level Security (RLS) is enabled as defence in depth on tenant-owned tables, using a
  transaction-scoped `circuit.tenant_org_id` setting derived from the authenticated membership.
  FORCE RLS is intentionally not applied yet; a separate non-owner runtime role is required before
  FORCE RLS can be enabled safely.
- Ingestion jobs run in-process (FastAPI background threads, replaceable worker interface); this is
  appropriate for the local prototype but not a distributed production worker.

## 10. Phase 4 — Explainable supply-demand matching

Batch 05 adds an end-to-end explainable matching engine (`backend/app/modules/matching/`):

- **Module A — eligibility**: deterministic pre-scoring filters (verified organisations, listing
  validity, concept/profile compatibility, facility verification, mandatory permits, quantity,
  availability, identified application, geographic filter). Failures exclude candidates from
  ranking; missing technical information yields review-required, never an automatic pass.
- **Module B — suitability reuse**: `SuitabilityService.assess_for_match` reuses the existing
  suitability engine (`_evaluate_requirement`, `_compute_overall`) on transient objects; nothing
  is written to historical assessments. Adds standards/edition governance inspection and
  mandatory-evidence accessibility checks.
- **Module C — ranking**: eligible candidates only, with documented versioned weights
  (`match_scoring_configs`, seeded `phase4.default.v1`), min-max normalisation and weight
  renormalisation for unavailable components.
- **Module D — delivered cost**: material + freight + handling + taxes − supplier contribution,
  each component stored separately, estimated vs confirmed distinguished, no invented rates.
- **Module E — explainable results**: snapshots, suitability summary, eligibility checks,
  ranking components, positive/negative/missing reasons, cost breakdown, distance estimate,
  evidence inspector, generated timestamp.
- **Module F — history**: append-only runs/results; runs expire (TTL from scoring config) and are
  invalidated with reasons; change detection via stored input fingerprints triggers
  re-evaluation that creates linked runs (`supersedes_run_id`) and never overwrites.
- **Module G — UI**: dashboard, recommended matches, run details, side-by-side comparison,
  suitability panel, cost breakdown, evidence inspector, history; quote/save/dismiss/compare
  actions wired to real backend endpoints.
- **Module H — geospatial**: PostGIS straight-line distance (`ST_Distance`/`ST_DWithin`) on
  generated geography columns, explicitly labelled as not a freight route; road distance and
  travel time remain null unless real data exists; seller responses never expose buyer coordinates.

API contracts live under `/api/v1/matches/*` (see `docs/API_CONTRACTS.md`); the full engine
specification, acceptance criteria and determinism statement live in `docs/MATCHING_ENGINE.md`.

## 11. Phase 8 — Policy Intelligence & Policy-Grounded AI (Milestone 8A delivered)

Phase 8 adds an evidence-backed regulatory intelligence subsystem on the
existing Batch 01–07 foundation, reusing ingestion, knowledge graph, assessment
snapshots, audit, notification and worker infrastructure without duplicating
any of them.

**Scope (Milestone 8A — Regulatory Foundation):**
- Regulatory source registry (`regulatory_authorities`, `regulatory_sources`,
  `policy_documents`, `policy_document_versions`, `policy_amendments`,
  `policy_ingestion_history`) — publication date tracked separately from
  effective date; amendment/supersession recorded explicitly, never inferred
  from chronology or title.
- Policy document versioning and immutable version snapshots.
- Integration with existing ingestion pipeline (validation, MIME/signature,
  storage, sha256, duplicate detection, `IngestionOrchestrator`).
- Candidate clause extraction with full source provenance
  (`policy_clauses`, `policy_clause_versions`).
- Human extraction review workspace (`policy_extractions`,
  `extraction_reviews`): pending → completed → review_required / approved /
  rejected / superseded / withdrawn. AI-extracted clauses are candidates only;
  only an approved extraction becomes a verified clause.
- Organisation-scoped RLS; review/publish gated to ADMIN/ANALYST; all changes
  audited.

**Endpoints:** `/api/v1/policy/*` (authorities, sources, documents, clauses,
extractions). Frontend: `frontend/src/features/policy/` with a "Policy
Intelligence" navigation section and routes under `/policy/*`.

**Guiding principles (Phase 8):**
- Verified regulatory knowledge base is authoritative; LLM/OCR/classifier
  output is never authoritative.
- Deterministic, versioned rules make final applicability/compliance decisions
  (deferred to 8B); AI only suggests, extracts, classifies, retrieves,
  explains.
- Newly ingested regulatory information enters a review workflow; unverified
  extraction never silently becomes an active obligation.
- Historical assessments are never rewritten; immutable snapshots.
- Tenant isolation and authorisation enforced; no cross-org exposure.

Full specification: `docs/POLICY_INTELLIGENCE_ARCHITECTURE.md`,
`docs/POLICY_DATA_MODEL.md` (to be created in 8B),
`docs/POLICY_INTELLIGENCE_8A_END_OF_MILESTONE_REPORT.md`.
