# CIRCUIT Roadmap

This roadmap describes how later batches build on the Batch 01 foundation. The first end-to-end
demonstration is **fly ash (thermal power plant) → cement manufacturing**. Batch 01 intentionally
contains no scientific algorithms, material models, matching logic, optimisation or simulations.

## 1. Batch 01 — Foundation (delivered)

**Goal:** an executable, tested, documented, tenant-safe application foundation.

Delivered:

- Repository, monorepo layout, Makefile, macOS setup and lifecycle scripts.
- FastAPI modular monolith with Pydantic v2 contracts, consistent error envelope, request IDs,
  structured logs, CORS allowlist and security headers.
- PostgreSQL 18 + PostGIS 3.7 schema via Alembic: organisations, users, refresh tokens, append-only
  audit events.
- Argon2id passwords, JWT access tokens, rotating hashed refresh tokens, reuse detection, logout
  revocation, role-gated admin operations and organisation isolation.
- Health/readiness endpoints, Swagger/ReDoc/OpenAPI.
- React 19 application shell with dark industrial design, responsive sidebar/header, overview with
  honest empty states, login/registration, protected routing, functional settings and clearly
  labelled module placeholders.
- 32 backend tests + 14 frontend tests, Ruff, ESLint, strict TypeScript, production build, screenshots.
- Architecture, database, API, setup, security and roadmap documentation.

Explicitly not delivered: facilities/resources/facility registry tables, scientific material
intelligence, knowledge graph, ECHO-Match, PATHFINDER, SYNERGY-OPT, Digital Twin simulation,
Agentic Orchestrator, material passports, reports, invitation/user administration, email flows,
rate limiting, production deployment hardening.

## 2. Target fly ash → cement workflow

CIRCUIT's product promise is a traceable chain from an underutilised industrial resource to a
verified exchange:

```text
1. Capture resource      Fly ash stream, source facility, quantity, availability, current fate
2. Characterise          Chemical/physical properties (e.g. oxides, fineness, loss on ignition)
                         extracted from source documents with evidence references and confidence
3. Discover              Candidate applications (cement/concrete supplementary cementitious material,
                         geopolymer precursors, road stabilisation, etc.) and prospective consumers
4. Match (ECHO-Match)    Scientific compatibility between ash properties and application specs
5. Transform (PATHFINDER) Required processing/quality control pathway to meet the receiving spec
6. Optimise (SYNERGY-OPT) Transport modes/routes, allocation across consumers, cost/emissions trade-offs
7. Simulate (Digital Twin) Validate mass balance, capacity, logistics and scenario outcomes
8. Passport              Material Passport with origin, evidence, treatment, quality, custody, versions
```

Each step must remain traceable to evidence and algorithm/model versions; no step may present
unverified outputs as established fact. Human review and uncertainty display are required before any
recommendation is treated as decision-grade.

### Delivered ahead of plan — Phase 4: explainable supply-demand matching

The ECHO-Match compatibility step (workflow step 4) and commercial matching were delivered ahead of
the batch plan as Phase 4 (`backend/app/modules/matching/`, frontend `/matches/*`):

- Module A: deterministic pre-scoring eligibility (organisations, listings, concepts, permits,
  quantity, availability, mandatory suitability and evidence).
- Module B: suitability via the existing shared engine (no independent implementation).
- Module C: commercial ranking of eligible candidates with versioned documented weights
  (`phase4.default.v1`).
- Module D: delivered cost with separately stored estimated/confirmed components.
- Module E: explainable results (reasons, missing information, cost breakdown, distance,
  evidence inspector).
- Module F: append-only match history with TTL expiration, invalidation and change-triggered
  re-evaluation (never overwrites).
- Module G: matching dashboard, recommended matches, details, comparison, suitability panel, cost
  breakdown, evidence inspector and history, wired to real backend endpoints.
- Module H: PostGIS straight-line distance and geographic filtering, always labelled as
  non-freight-route distance.

See `docs/MATCHING_ENGINE.md` for the full specification, acceptance criteria and determinism
statement.

### Delivered ahead of plan — Phase 5: commercial transaction lifecycle

The commercial agreement step following ECHO-Match was delivered as Phase 5
(`backend/app/models/quotations.py`, `backend/app/services/quotation_service.py`,
`backend/app/services/order_service.py`, `backend/app/services/notification_service.py`, frontend
`/commercial/*`):

- Module A: quote requests bound to buyer/seller organisations, supply/demand listings, optional
  match references, quantity, target price, delivery terms, requirements and expiry.
- Module B: structured, append-only offer revisions with itemised price breakdown, validity,
  conditions and revision lineage.
- Module C: validated negotiation state machine (submit, accept, reject, counteroffer, withdraw,
  expire) with acting user and organisation on every action.
- Module D: accepting an eligible offer atomically and idempotently creates exactly one order,
  freezing the accepted revision, parties, listings, material profile version, assessment snapshot,
  evidence/compliance references, quantity, price breakdown and delivery terms.
- Module E: authorised, audited order lifecycle (`DRAFT` → `OFFERED` → `ACCEPTED` → `SCHEDULED` →
  `IN_TRANSIT` → `DELIVERED` → `RECEIVED` → `CLOSED`, plus `CANCELLED` and `DISPUTED`).
- Modules F–H: frontend Quote Request Inbox, Sent Quote Requests, Offer Composer, Negotiation
  History, Offer Comparison, Order Dashboard, Order Details, Commercial Terms, Order Activity
  Timeline and Notifications; durable retry-safe notification events; tamper protection and full
  transition audit. No payment gateway introduced.

See `docs/PHASE5_COMMERCIAL_TRANSACTION.md` for the full specification and verification commands.
The remaining Batch 05 plan (digital twin, material passports) follows below.

## 3. Planned batches and modules

Ordering may be refined after user research, but dependencies below are deliberate.

### Batch 02 — Scientific Material Intelligence & Resource Registry

- Facility model with PostGIS `geography(Point, 4326)` / GiST index and organisation scoping.
- Industrial Resource registry: category, quantity/unit, availability window, owner, facility, status,
  provenance, source/fate, quality metadata.
- Source documents and evidence references (object storage integration; checksums; page/section
  anchors; extraction metadata).
- Material property observations with units, method, conditions, confidence score, model version and
  algorithm version.
- Ingestion/extraction pipeline interfaces; seeds only for clearly labelled synthetic/test fixtures,
  never silently inserted into production data.
- Replace **Resource Discovery** placeholder; Overview resource/facility metrics become real counts.
- Evidence API and audit actions for resource creation, modification and document linkage.

### Batch 03 — Industrial Knowledge Graph & ECHO-Match

- Graph projection of resources, materials, properties, facilities, applications and treatment
  pathways. Introduce Neo4j (or equivalent) only when query needs justify it; keep PostgreSQL as the
  source of truth and record sync/versioning.
- ECHO-Match compatibility engine: rules/models, required-treatment constraints, property windows,
  uncertainty and evidence links.
- Material application catalogue for fly ash → cement as the first curated vertical.
- Compatibility assessment records with inputs, evidence IDs, algorithm/model versions, confidence
  and reviewer notes.
- Replace **Compatibility** placeholder; Overview "Potential matches" can show real assessment counts.
- Evaluation harness with expert-reviewed benchmark cases and reproducibility metadata.

### Batch 04 — PATHFINDER & SYNERGY-OPT

- PATHFINDER treatment pathway design and quality-control steps with evidence and versioned
  algorithms.
- SYNERGY-OPT transport/allocation optimisation: distance/time/cost/emission assumptions, facility
  capacity constraints, multi-objective outputs with explainability and sensitivity.
- Background job execution for longer optimisation runs; result persistence and audit.
- Replace **Transformation** and **Network Optimisation** placeholders.

### Batch 05 — Industrial Digital Twin & Material Passports

- Digital twin scenario model, simulation runs, assumptions, mass balance and scenario comparison;
  MapLibre GL JS front-end views using PostGIS network data.
- Material Passport issuance, versions, chain-of-custody events, revocation/supersession, export.
- Replace **Digital Twin** and **Material Passports** placeholders.
- Reporting service and exports; replace **Reports** placeholder.
- Optional verification/hashing anchor for passports (no blockchain assumption unless justified).

### Batch 06+ — Agentic Intelligence Orchestrator & Enterprise Readiness

- Orchestrator coordinating evidence extraction, matching, pathway design, optimisation and
  simulation with explicit tool boundaries, human-in-the-loop checkpoints, run audit, cost/token
  accounting and evaluation. No autonomous irreversible actions.
- Organisation administration: invitations, membership/multi-organisation access, role management,
  email verification, password reset, MFA/SSO.
- Production hardening from [SECURITY.md](SECURITY.md): TLS, secret manager, rate limiting, CSRF
  tokens, CSP, least-privilege DB roles, RLS, observability, backups, CI/CD security gates.
- Deployment manifests (containers/cloud) added separately; local-first development remains supported.

## 4. Deferred infrastructure decisions

The following are intentionally absent from Batch 01 and should be introduced only when the module
that needs them is implemented:

| Component | When to introduce | Notes |
|---|---|---|
| Neo4j / graph DB | Knowledge graph batch | PostgreSQL remains system of record; document projection and re-sync |
| Redis | Rate limiting, distributed locks, caching, job queues if needed | Do not add for auth refresh in a single-node setup; refresh state is already durable in PostgreSQL |
| Vector database | Semantic evidence/document retrieval | Requires an embedding model, evaluation and data-governance plan |
| Object storage (local/S3-compatible) | Source documents and passport artifacts | Content-addressed checksums, signed URLs, retention |
| Background workers | Long optimisation/simulation/extraction tasks | API returns job IDs; audit lifecycle events |
| Container/cloud deployment | After production hardening | Keep env-based config; do not make Docker mandatory for development |
| Feature flags / experimentation | When multiple scientific algorithms must be compared | Version results explicitly rather than mutating history |

## 5. Batch 02 readiness: what can be built safely on Batch 01

Batch 02 can rely on the following stable interfaces and patterns:

1. **Identity context:** `CurrentUser`, `AdminUser` and `require_roles(...)` in
   `backend/app/api/dependencies.py`. Every new service method should accept `current_user` and read
   `current_user.organisation_id`.
2. **Service/repository layering:** follow `AuthService`, `OrganisationService`,
   `UserService` and the repository pattern. Commits belong in services; repositories take explicit
   `organisation_id` filters.
3. **Schemas:** use Pydantic v2 with explicit fields, `extra="forbid"` on writes, and response models
   separate from ORM models. Add new modules under `backend/app/schemas/<domain>.py`.
4. **Migrations:** add a new Alembic revision based on `0001_initial`; never edit the applied initial
   migration. Run `alembic check` and migration tests. Use UUIDs, `TIMESTAMPTZ`, FKs, checks and
   tenant indexes.
5. **Audit events:** call `record_audit_event(...)` in the same transaction as the domain change.
   Choose dot-namespaced actions (`resource.created`, `evidence.linked`, `match.evaluated`, etc.) and
   put model/algorithm versions, confidence reasons or changed-field lists in JSONB `metadata`.
   Remember audit rows are append-only; never design flows that update or delete them.
6. **Evidence/version fields:** scientific result tables should persist input references, evidence
   IDs, model name/version, algorithm version, confidence/uncertainty and reviewer status rather than
   recomputing silently without provenance.
7. **Errors:** raise `AppError` subclasses (`NotFoundError`, `ConflictError`, `ForbiddenError`, or a
   new typed subclass) so responses keep the standard envelope and request ID.
8. **API routing:** add an endpoint module under `app/api/v1/endpoints/`, include it in
   `app/api/v1/router.py`, document it in `API_CONTRACTS.md`, and test status codes/validation/RBAC/
   tenant isolation/audit.
9. **Database safety:** keep tenant data scoped and test cross-tenant access in every new router.
   Use PostGIS types and GiST indexes for geospatial fields; verify with readiness and migrations.
10. **Frontend feature pattern:** create `frontend/src/features/<module>` with service functions in
    `services/`, TanStack Query hooks in `hooks/` or the feature, and typed Zod/RHF forms. Replace the
    existing placeholder page registered in `app/router.tsx`; keep navigation metadata in
    `app/navigation.ts`. Use `ApiRequestError` normalisation and existing UI primitives.
11. **Honest states:** every new dashboard metric or placeholder must reflect real API data. Do not
    add fabricated sample values, synthetic metrics shown as real, or active-looking dead buttons.
12. **Tests:** backend tests run against `circuit_test` with real migrations and per-test rollback;
    add model/service/endpoint coverage. Frontend tests mock service modules and use `renderWithProviders`.
13. **Quality gates:** `make test`, `make lint`, `make typecheck`, `make build`, `alembic check` must
    remain green after each module. Update docs alongside code.

### What Batch 02 should not assume

- No membership/invitation model exists; one user belongs to one organisation.
- No file storage, job queue, graph DB, vector DB, Redis or deployment manifests exist.
- No scientific schema or algorithm version tables exist yet; Batch 02 defines them.
- Existing access tokens have no per-token revocation list; keep sessions short-lived and check
  `is_active` as today.
- Search and notifications are placeholders only.
- The local `.env` files may contain machine-specific port overrides (8010/5183 on the verification
  machine); committed `.env.example` defaults remain 8000/5173.

## 6. Quality bar for every future batch

- Every feature has clear ownership, types, validation, error handling, tests and documentation.
- No integration is claimed to work without execution evidence.
- Scientific outputs are explainable, uncertainty-aware and traceable to evidence and versioned
  algorithms.
- Tenant isolation, append-only audit and least-privilege access remain non-negotiable.
- Production claims require the corresponding hardening controls, not just passing local tests.

## 7. Phase 8 — Policy Intelligence & Policy-Grounded AI

Phase 8 is a new regulatory intelligence phase, delivered in four milestones
(8A–8D). It answers five questions: what regulations exist; which apply to a
material/organisation/facility/activity/transaction; what evidence is required;
whether the evidence supports an assessment; and what has changed.

**Milestone 8A — Regulatory Foundation: DELIVERED.**
- Regulatory source registry, document versioning, amendment/supersession
  relationships.
- Integration with existing ingestion, OCR, extraction and durable-job
  infrastructure (no duplication).
- Candidate clause extraction with full source provenance.
- Human extraction review workspace (pending → approved / rejected / …).
- Initial verified Indian fly ash regulatory corpus path (controlled manual
  ingestion, official sources only, reviewer-verified).
- Endpoints under `/api/v1/policy/*`; frontend `Policy Intelligence`
  navigation section.

**Milestones 8B–8D: planned (not started).**
- 8B: Structured policy KB, knowledge graph, deterministic applicability
  engine, organisation/facility compliance profiles, compliance assessments.
- 8C: Policy RAG, grounded assistant, model training/evaluation pipeline,
  model registry.
- 8D: Regulatory change intelligence, reassessment workflows, notifications,
  exchange integration (listings/matching/quotes/fulfilment).

Migration head after 8A: `0025_policy_clauses_review`.
