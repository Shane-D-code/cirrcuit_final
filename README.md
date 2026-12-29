# CIRCUIT

**Global Industrial Symbiosis Intelligence & Orchestration Platform**

CIRCUIT is an AI-powered platform for turning industrial waste, by-products, excess capacity and
underutilised resources into economically and environmentally valuable industrial inputs.

The first end-to-end demonstration will follow **fly ash from a thermal power plant into cement
manufacturing**. Batch 01 deliberately does **not** implement the scientific matching algorithms.
It delivers the executable, tested and documented foundation those modules will build on.

![CIRCUIT overview dashboard](docs/screenshots/overview.png)

## What Batch 01 delivers

| Area | Delivered |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, Psycopg 3 |
| Database | PostgreSQL 18 with PostGIS 3.7; organisations, users, refresh tokens, append-only audit events |
| Authentication | Argon2id password hashing, short-lived JWT access tokens, rotating hashed refresh tokens, logout revocation |
| Authorisation | Role enum (`ADMIN`, `ANALYST`, `OPERATOR`, `VIEWER`) with admin-gated organisation mutations |
| Tenancy | Organisation isolation enforced in services and repositories; cross-tenant lookups return `404` |
| Document ingestion | PDF/DOCX/XLSX/CSV upload, signature and structure validation, SHA-256 checksums, atomic storage outside the frontend tree, PostgreSQL document registry, persisted ingestion jobs with bounded retries, processing events, secure download, organisation isolation, duplicate detection (Batch 02 Prompt 01) |
| Audit foundation | Organisation-scoped audit events with JSONB metadata and a database trigger rejecting updates/deletes |
| API | Versioned `/api/v1` REST API with consistent error envelope, request IDs, structured JSON logs and CORS allowlist |
| Frontend | React 19, strict TypeScript, Vite, Tailwind CSS 3.4, React Router, TanStack Query, Zustand, React Hook Form, Zod, Axios |
| Application shell | Responsive dark industrial UI, sidebar navigation, header, overview, login, registration, functional settings, labelled module placeholders |
| Quality gates | 91 backend tests, 26 frontend tests, Ruff, ESLint, strict TypeScript, Alembic drift check, Vite production build |
| Developer experience | macOS setup script, background dev start/stop scripts, Makefile, documentation set |
| Batch 03 Prompt 02 | Scientific material profiles, property observations, measurement conditions,
  comparability engine, statistics, completeness assessment, evidence provenance |
| Batch 04 | Industrial knowledge graph: graph node registry, typed relationships with provenance,
  facility and process models, resource flows (potential vs actual), symbiosis pathways,
  bounded graph traversal, Graph Explorer frontend, organisation-scoped access and audit |

### Honest scope boundary

- Registry, compatibility, transformation, network optimisation, digital twin, material passport and
  reports pages are **clearly labelled placeholders**. They contain no simulated results.
- Overview metrics show an empty state (`—`, "No data yet") instead of fabricated industrial data.
- Only real audit events (registration, sign-in, profile/organisation updates, sign-out) are shown.
- Global search and notifications are visibly disabled placeholders.
- Implementations for Material Passports and Reports, user invitations, email verification,
  password reset, MFA/SSO, rate limiting and production hardening remain future work. See
  [docs/SECURITY.md](docs/SECURITY.md) and [docs/ROADMAP.md](docs/ROADMAP.md).

## Screenshots

| Login | Registration |
|---|---|
| ![Login page](docs/screenshots/login.png) | ![Registration page](docs/screenshots/registration.png) |

| Application shell | Swagger / OpenAPI |
|---|---|
| ![Application shell](docs/screenshots/app-shell.png) | ![Swagger documentation](docs/screenshots/swagger.png) |

Mobile layout evidence is in [docs/screenshots/mobile-overview.png](docs/screenshots/mobile-overview.png).

> Screenshots were captured from the running stack using local verification ports **8010** (API) and
> **5183** (frontend), because this machine already had unrelated services on 8000 and 5173. The
> committed defaults in every `.env.example` remain `8000` / `5173`.

## Quick start on macOS

Prerequisites: macOS, [Homebrew](https://brew.sh), and an internet connection for the first install.
The setup script installs missing formulae (`python@3.12`, `postgresql@18`, `postgis`, and `node`
if absent), starts PostgreSQL if needed, creates the local role/databases, generates local secrets,
installs dependencies and applies migrations.

```bash
make setup     # one-time local bootstrap (safe to re-run; preserves backend/.env)
make dev       # start backend + frontend in the background with readiness checks
make stop      # stop background services
```

Default URLs (unless overridden in `.env`):

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| OpenAPI JSON | http://localhost:8000/api/v1/openapi.json |
| Health | http://localhost:8000/api/v1/health |
| Readiness | http://localhost:8000/api/v1/health/ready |

Then open the frontend, create an organisation account on **Create an organisation account**, and
sign in. Registration creates the organisation and its first `ADMIN` user atomically.

For manual installation, Homebrew commands, configurable ports, test database details and
troubleshooting, read [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md).

## Common commands

```bash
make help          # list all targets
make setup         # install prerequisites, create DBs, install dependencies, migrate
make backend       # foreground FastAPI server with reload
make frontend      # foreground Vite server
make dev           # background backend + frontend with port/readiness checks
make stop          # stop services started by make dev
make migrate       # alembic upgrade head against the development database
make migrate-test  # alembic upgrade head against the isolated test database
make test          # backend pytest + frontend vitest
make lint          # Ruff check + format check + ESLint (zero warnings allowed)
make typecheck     # strict TypeScript check
make build         # compile backend modules + production frontend build
make clean         # remove local build/test caches and runtime logs
```

Individual quality commands (run from the relevant directory):

```bash
# backend/
.venv/bin/pytest -q
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/alembic check

# frontend/
npm run lint
npm run typecheck
npm run test
npm run build
```

`pytest` refuses to run unless the test database name ends with `_test`. The suite rebuilds the
schema in `circuit_test` through the real Alembic migrations and rolls back each test's outer
transaction.

## Repository structure

```text
CIRCUIT/
├── frontend/
│   ├── public/                  logo.svg, favicon.svg
│   ├── src/
│   │   ├── app/                 App, router, providers, navigation, NotFound
│   │   ├── components/          layout/ (AppShell, Sidebar, Header, AuthLayout, PageContainer)
│   │   │                        common/ (LoadingState, ErrorState, EmptyState, ModulePlaceholder)
│   │   │                        ui/ (Button, Card, Badge, Input, Textarea, Alert)
│   │   ├── features/            auth, overview, resources (document ingestion: upload zone,
│   │   │                        library, job status polling, details), compatibility,
│   │   │                        transformation, optimisation, digital-twin, passports,
│   │   │                        reports, settings
│   │   ├── hooks/               TanStack Query and mutation hooks
│   │   ├── services/            api.ts (interceptors), auth, health, organisation, user, audit
│   │   ├── stores/              authStore (memory-only session), uiStore
│   │   ├── styles/index.css     Tailwind layers, design tokens, form primitives
│   │   ├── test/                test setup, fixtures, render helper
│   │   ├── types/               API, auth, user, organisation, audit, health contracts
│   │   └── utils/               error normalisation, formatting, class helper
│   ├── .env.example
│   ├── package.json / package-lock.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   └── eslint.config.js
├── backend/
│   ├── app/
│   │   ├── main.py              app factory, middleware, router wiring, lifespan
│   │   ├── core/                config, security, logging, exceptions, middleware
│   │   ├── api/                 dependencies.py, v1/router.py, v1/endpoints/*
│   │   ├── db/                  base.py (Declarative base, mixins), session.py (engine/pool)
│   │   ├── models/              user, organisation, refresh_token, audit_event
│   │   ├── schemas/             auth, user, organisation, audit, health
│   │   ├── repositories/        organisation, user, refresh_token, audit_event
│   │   ├── services/            auth_service, user_service, organisation_service, audit_service
│   │   ├── modules/ingestion/   models, repositories, service, storage, validators,
│   │   │                        processors, workers, schemas, tests
│   │   └── tests/               conftest + health, auth, users, organisations, migrations,
│   │   │                        ingestion (validation, storage, API, job engine) tests
│   │   └── tests/               conftest + health, auth, users, organisations, migrations,
│   │   │                        ingestion (validation, storage, API, job engine) tests
│   ├── alembic/                 env.py, script template, versions/0001_initial_schema.py
│   ├── alembic.ini
│   ├── requirements.txt
│   └── .env.example
├── docs/                        ARCHITECTURE, DATABASE_SCHEMA, API_CONTRACTS,
│   │                            DEVELOPMENT_SETUP, SECURITY, ROADMAP
│   └── screenshots/             captured UI + Swagger evidence
├── scripts/                     setup_macos.sh, start_dev.sh, stop_dev.sh
├── .env.example                 root development host/port overrides
├── .editorconfig
├── .gitignore
├── Makefile
└── README.md
```

## Architecture at a glance

CIRCUIT starts as a **modular monolith** with explicit layers:

```text
React feature -> service (Axios) -> /api/v1 endpoint -> service -> repository -> SQLAlchemy -> PostgreSQL/PostGIS
```

- **API routes** handle HTTP only: cookies, status codes and schemas.
- **Services** own transactions, authorisation checks, tenant scoping and audit events.
- **Repositories** are the only place that builds SQLAlchemy statements.
- **Pydantic schemas** validate input (`extra="forbid"`) and shape output separately from ORM models.
- **Refresh tokens** are opaque random values stored only as SHA-256 hashes; rotation revokes the
  previous token and reuse of a revoked token revokes the whole token family.
- **Access tokens** are held in memory by the Zustand auth store, never in `localStorage` or
  `sessionStorage`. A single-flight Axios interceptor refreshes them on `401`; startup restores the
  session once from the HttpOnly refresh cookie.
- **Tenant isolation** is derived from the authenticated user's token/user record, never from a URL
  or request body. Cross-organisation `GET /organisations/{id}` returns `404`.

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Configuration

- Root `.env.example`: development host/ports used by `scripts/start_dev.sh`.
- `backend/.env.example`: app environment, database URLs, JWT secret/expiry, cookie security, CORS.
- `frontend/.env.example`: `VITE_API_BASE_URL`, `VITE_APP_NAME`.

Real `.env` files are git-ignored. `make setup` generates a random database password and 64-hex
JWT secret in `backend/.env` (mode `600`) when the file does not exist. Never commit secrets.
Backend settings fail fast if `JWT_SECRET_KEY` is `CHANGE_ME` or shorter than 32 characters, or if
database URLs do not use `postgresql+psycopg://`. Production additionally requires `DEBUG=false`
and `REFRESH_COOKIE_SECURE=true`.

## Documentation

| Document | Contents |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System design, backend/frontend layers, auth and tenancy design, request lifecycle, extension points |
| [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md) | ER model, columns, constraints, indexes, triggers, migrations, pooling, PostGIS |
| [docs/API_CONTRACTS.md](docs/API_CONTRACTS.md) | Every endpoint, payloads, status codes, error codes, cookie and token lifecycle |
| [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md) | macOS setup, manual and automated install, run/test commands, port overrides, troubleshooting |
| [docs/SECURITY.md](docs/SECURITY.md) | Implemented safeguards, threat model, and outstanding production-hardening work |
| [docs/INGESTION_ARCHITECTURE.md](docs/INGESTION_ARCHITECTURE.md) | Upload, validation, storage, database, job lifecycle, API contracts, duplicates, tenant isolation, security controls, storage configuration, Prompt 02 integration points |
| [docs/SCIENTIFIC_EXTRACTION_LIFECYCLE.md](docs/SCIENTIFIC_EXTRACTION_LIFECYCLE.md) | Scientific document extraction engine: PDF/DOCX/XLSX/CSV extractors, semantic extraction, unit normalisation, evidence provenance, quality gate, versioned results |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Batch 02+ module plan, fly ash → cement vertical slice, deferred infrastructure |

## Verified state (Batch 02, Prompts 01-02)

| Check | Result |
|-------|--------|
| Alembic migrations on PostgreSQL 18 + PostGIS 3.7 | Applied; `alembic check` reports no drift (revision 0008_batch04_knowledge_graph) |
| Backend tests (`pytest -q`) | **228 passed, 0 failed, 0 skipped** |
| Backend lint (`ruff check .`, `ruff format --check .`) | Passed |
| Frontend tests (`npm run test`) | **31 passed, 0 failed, 0 skipped** |
| Frontend lint (`npm run lint`, zero warnings) | Passed |
| TypeScript (`npm run typecheck`) | Passed |
| Frontend production build (`npm run build`) | Passed (non-blocking Vite >500 kB chunk-size advisory) |
| Live API smoke test | Register 201, duplicate 409, invalid 422, login 200, `/auth/me` 200, org PATCH 200, refresh 200, logout 204, refresh after logout 401, unauth `/users/me` 401, CORS preflight 200 |
| Live ingestion smoke test | PDF/DOCX/XLSX/CSV uploads 201 with correct checksums and COMPLETED jobs; byte-identical download; duplicate 409 with existing reference; `.exe` 415; unauth 401; cross-org GET/download 404; archive 200; soft-delete 204 with stored bytes retained; extraction 201 with materials/properties/events; duplicate extraction 409 idempotent; cross-org extract 404 |
| Browser verification | Login through UI, overview, sidebar navigation, session restore after reload, mobile drawer, Swagger captured |
| Batch 04 knowledge graph | 47 backend tests passed, 31 frontend tests passed, ESLint/TypeScript clean, Alembic migration 0008 applied and downgrade/upgrade verified |

This foundation is **not claimed to be production-secure**. See
[docs/SECURITY.md](docs/SECURITY.md) for the outstanding hardening checklist.

## Repository hosting

This repository is maintained on the `main` branch of
[Shane-D-code/cirrcuit_final](https://github.com/Shane-D-code/cirrcuit_final). All backend,
frontend, documentation, and module work (ML intelligence, knowledge graph, ingestion, policy,
standards, and related services) is pushed to that `main` branch.
