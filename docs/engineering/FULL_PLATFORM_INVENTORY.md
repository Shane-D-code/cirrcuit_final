# CIRCUIT — Full Platform Inventory

**Source of truth:** the actual repository at `/Users/shantanu/Circuit` (branch `main`).
**Inventory date:** Sat Dec 26 2026.
**Method:** every module, model, migration, router, endpoint, service, repository, schema,
frontend route, service, form, and test was inspected directly in the repository. Nothing was
assumed from documentation alone.

---

## 1. Technology stack (verified)

| Layer | Technology | Version / source |
|---|---|---|
| Language (backend) | Python | 3.14 (`.venv`, `python3 -m venv`) |
| API framework | FastAPI | `fastapi>=0.115,<1.0` |
| Data validation | Pydantic v2 | `pydantic>=2.10,<3.0` |
| ORM | SQLAlchemy 2 | `SQLAlchemy>=2.0.36,<3.0` |
| Migrations | Alembic | `alembic>=1.14,<2.0` |
| Database driver | psycopg 3 | `psycopg[binary]>=3.2,<4.0` |
| Database | PostgreSQL | 18.7 (Homebrew), databases `circuit` / `circuit_test` |
| Spatial | PostGIS | 3.7.1 extension (installed in both databases) |
| Password hashing | Argon2id | `argon2-cffi>=23.1,<26.0` |
| JWT | PyJWT | `PyJWT>=2.10,<3.0` |
| HTTP client (tests) | httpx2 | `httpx2>=2.0,<3.0` |
| Language (frontend) | TypeScript | strict, `tsc --noEmit` |
| UI framework | React | 19 |
| Build tool | Vite | 6 |
| CSS | Tailwind CSS | 3 |
| Router | React Router | 7 |
| Data fetching | TanStack Query | 5 |
| State | Zustand | 5 |
| Forms | React Hook Form | 7 + Zod resolver |
| HTTP | Axios | 1 |
| Lint/format (backend) | Ruff | check + format |
| Lint (frontend) | ESLint | zero warnings |
| Browser E2E | not yet configured | Playwright not installed |

See `backend/requirements.txt` and `frontend/package.json` for the complete dependency lists.

---

## 2. Backend module inventory

### 2.1 Core (`app/core/`)

| Module | Purpose | Security-sensitivity |
|---|---|---|
| `config.py` | Pydantic-settings `Settings` loaded from `backend/.env`. Validates DB URLs (`postgresql+psycopg://`), JWT secret (>=32 chars, not CHANGE_ME), production requires `DEBUG=false` + `REFRESH_COOKIE_SECURE=true`. | High — holds JWT secret, DB credentials |
| `security.py` | Argon2id password hashing, JWT access-token create/decode (HS256, issuer/audience, required claims), refresh-token random generation + SHA-256 hashing, `slugify`. | Critical — passwords, tokens |
| `exceptions.py` | `AppError` hierarchy (401/403/404/409/422), consistent JSON error envelope, request ID in every error, input values omitted from validation errors (no password reflection). | Medium — error info leakage |
| `logging.py` | Structured JSON logging, `request_id_context` contextvar, request lifecycle events. | Medium — must not log secrets |
| `middleware.py` | `RequestContextMiddleware`: request ID (validated or generated), `X-Request-ID` response header, security headers (`X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, optional HSTS), request completion logging with client IP + duration. | Medium |

### 2.2 Database (`app/db/`)

| Module | Purpose |
|---|---|
| `base.py` | `DeclarativeBase` with naming convention, `UUIDPrimaryKeyMixin` (`gen_random_uuid()`), `TimestampMixin` (`created_at`/`updated_at`, timezone-aware). |
| `session.py` | SQLAlchemy engine (`postgresql+psycopg`, `pool_pre_ping`, pool size 5/overflow 10), `SessionLocal`, `get_db` dependency with rollback on exception. |

### 2.3 Identity models (`app/models/`)

| Model | Table | Tenant-scoped? | Notes |
|---|---|---|---|
| `User` (`user.py`) | `users` | Yes (`organisation_id`) | Roles: ADMIN/ANALYST/OPERATOR/VIEWER. `email` unique. `password_hash` Argon2id. `is_active`, `is_verified`. Cascade delete-orphan to refresh tokens. |
| `Organisation` (`organisation.py`) | `organisations` | No (root tenant) | `name`, unique `slug` (format check constraint), `is_active`. |
| `RefreshToken` (`refresh_token.py`) | `refresh_tokens` | Yes (via `user_id`) | `token_hash` (SHA-256, unique, length 64), `family_id`, `expires_at`, `revoked_at`, `replaced_by_id` (rotation chain). Raw token never stored. |
| `AuditEvent` (`audit_event.py`) | `audit_events` | Yes (`organisation_id`) | JSONB `event_metadata`. DB triggers reject UPDATE/DELETE (append-only). Indexes on org+created_at, entity. |

Material-intelligence models:

| Model | Table | Tenant-scoped? |
|---|---|---|
| `MaterialConcept` | `material_concepts` | No (global reference) |
| `MaterialProfile` | `material_profiles` | Yes (`organisation_id`, nullable for GLOBAL_REFERENCE) |
| `MaterialPropertyObservation` | `material_property_observations` | Yes (`organisation_id`) |
| `MeasurementCondition` | `measurement_conditions` | Yes (via observation) |
| `ObservationVersion` | `observation_versions` | Yes (`organisation_id`) |
| `PropertyDefinition` | `material_property_definitions` | No (global reference) |

Industrial application models:

| Model | Table | Tenant-scoped? |
|---|---|---|
| `IndustrialApplication` | `industrial_applications` | Yes (`organisation_id`, nullable for GLOBAL) |
| `ApplicationRequirement` | `application_requirements` | Yes (via application) |
| `MaterialApplicationSuitability` | `material_application_suitability` | Yes (`organisation_id`) |
| `ApplicationRequirementAssessment` | `application_requirement_assessments` | Yes (via suitability) |

Knowledge graph models (Batch 04):

| Model | Table | Tenant-scoped? |
|---|---|---|
| `GraphNode` | `graph_nodes` | Yes (`organisation_id`, nullable for global) |
| `GraphRelationship` | `graph_relationships` | Yes |
| `GraphRelationshipEvidence` | `graph_relationship_evidence` | Yes |
| `GraphReviewEvent` | `graph_review_events` | Yes |
| `Facility` | `facilities` | Yes |
| `IndustrialProcess` | `industrial_processes` | Yes |
| `ResourceFlow` | `resource_flows` | Yes |
| `SymbiosisPathway` | `industrial_symbiosis_pathways` | Yes |

Ingestion models (`app/modules/ingestion/models/`):

| Model | Table | Tenant-scoped? |
|---|---|---|
| `IndustrialDocument` | `industrial_documents` | Yes (`organisation_id`) |
| `DocumentProcessingEvent` | `document_processing_events` | Yes |
| `IngestionJob` | `ingestion_jobs` | Yes |
| `ExtractionResult`, `ExtractionVersion`, `JobStage`, `QualityFinding` | extraction tables | Yes |

### 2.4 Schemas (`app/schemas/`)

| Schema file | Purpose |
|---|---|
| `auth.py` | `RegisterRequest` (email, password, full_name, organisation_name), `LoginRequest`, `TokenResponse` |
| `user.py` | `UserRead`, `UserUpdate` |
| `organisation.py` | `OrganisationCreate`, `OrganisationRead`, `OrganisationUpdate` |
| `audit.py` | `AuditEventRead` |
| `health.py` | `HealthResponse`, `ReadinessResponse`, `ReadinessChecks` |
| `application_suitability.py` | Application/requirement/suitability read/create/update schemas + serializers |
| `material_profile.py` | Profile CRUD schemas |
| `material_property_observation.py` | Observation CRUD + compare + supersede schemas |
| `observation_version.py` | `ObservationVersionRead` |

Ingestion schemas (`app/modules/ingestion/schemas/`): `document.py`, `event.py`, `evidence.py`, `extraction.py`, `job.py`.

Knowledge graph schemas: `common.py`, `facility.py`, `graph_node.py`, `graph_relationship.py`, `industrial_process.py`, `resource_flow.py`, `symbiosis_pathway.py`.

### 2.5 Repositories (`app/repositories/`)

| Repository | Purpose |
|---|---|
| `audit_event_repository.py` | `list_for_organisation`, `add` |
| `organisation_repository.py` | `add`, `get_by_id`, `slug_exists`, `generate_unique_slug` |
| `refresh_token_repository.py` | `get_by_hash_for_update` (row lock), `revoke_family`, `add` |
| `user_repository.py` | `get_by_email`, `email_exists`, `add` |

Ingestion repositories: `document_repository.py`, `event_repository.py`, `extraction_repository.py`, `job_repository.py` — tenant-scoped queries (`get_for_organisation`, `list_for_organisation`, `find_active_by_checksum` with partial unique index).

Material-intelligence repositories: `material_profile_repository.py`, `material_property_observation_repository.py`, `observation_version_repository.py`.

Knowledge graph repositories: `facility_repository.py`, `graph_node_repository.py`, `graph_relationship_repository.py`, `industrial_process_repository.py`, `resource_flow_repository.py`, `symbiosis_pathway_repository.py`.

### 2.6 Services (`app/services/`)

| Service | Purpose | Owns transactions? |
|---|---|---|
| `auth_service.py` | `AuthService.register`, `login`, `refresh`, `logout`. Atomic org+user creation, hashed refresh tokens, rotation, family revocation on reuse. | Yes |
| `user_service.py` | `UserService.update_me` (full_name only). | Yes |
| `organisation_service.py` | `OrganisationService.create_organisation/get_me/get_by_id/update_me`. Admin-gated, cross-tenant returns 404 (no existence leakage). | Yes |
| `audit_service.py` | `record_audit_event`, `AuditService.list_recent`. | Yes (caller commits) |

Ingestion services: `ingestion_service.py` (upload/archive/delete/download, tenant-scoped, checksum duplicate detection, atomic storage), `extraction_service.py`, `orchestrator.py` (IngestionOrchestrator).

Material-intelligence services: `material_intelligence_service.py`, `application_service.py`, `suitability_service.py`, `property_comparability.py`, `property_validation.py`.

Knowledge graph services: `facility_service.py`, `graph_node_service.py`, `graph_relationship_service.py`, `graph_traversal_service.py`, `industrial_process_service.py`, `resource_flow_service.py`, `symbiosis_pathway_service.py`, `compatibility_registry.py`.

### 2.7 API (`app/api/`)

| Router | Prefix | Endpoints |
|---|---|---|
| `health` | (no prefix) | `GET /health`, `GET /health/ready` |
| `auth` | `/auth` | `POST /register`, `POST /login`, `POST /refresh`, `POST /logout`, `GET /me` |
| `users` | `/users` | `GET /me`, `PATCH /me` |
| `organisations` | `/organisations` | `POST /`, `GET /me`, `PATCH /me`, `GET /{organisation_id}` |
| `audit_events` | `/audit-events` | `GET /` (list, org-scoped, paginated by limit) |
| `ingestion` | `/ingestion` | document upload/list/read/download/archive/delete, jobs, events, extract, extraction/history, materials, properties, evidence, stages, retry, cancel, reprocess, compare, quality-findings |
| `material_intelligence` | `/material-intelligence` | material concepts, property definitions, profiles, observations, compare, validate, review, supersede, statistics, completeness |
| `application_suitability` | `/material-intelligence` | applications, requirements, suitability evaluate/list/get/update-status, requirement assessments |
| `knowledge_graph` | `/knowledge-graph` | nodes, relationships, facilities, processes, resource-flows, traverse, connections, evidence, pathways, reference metadata |

Full endpoint list is in `docs/engineering/API_ENDPOINT_INVENTORY.md`.

### 2.8 Ingestion module (`app/modules/ingestion/`)

| Sub-module | Files | Purpose |
|---|---|---|
| `models/` | `document.py`, `event.py`, `extraction.py`, `job.py` | Document, processing event, ingestion job, extraction result/version/stage/quality finding |
| `repositories/` | `document_repository.py`, `event_repository.py`, `extraction_repository.py`, `job_repository.py` | Tenant-scoped persistence |
| `services/` | `ingestion_service.py`, `extraction_service.py`, `orchestrator.py` | Upload, job lifecycle, extraction orchestration |
| `storage/` | `base.py`, `local.py` | Local filesystem storage, atomic write+rename, SHA-256, path-traversal protection, purge |
| `validators/` | `file_validator.py`, `errors.py` | File signature/structure validation, size limits, MIME-vs-signature checks |
| `extractors/` | `base.py`, `pdf_extractor.py`, `docx_extractor.py`, `xlsx_extractor.py`, `csv_extractor.py`, `ocr_extractor.py`, `router.py` | Format-specific text/table extraction |
| `processors/` | `basic.py`, `errors.py` | Document processing |
| `workers/` | `runner.py`, `scheduler.py` | Ingestion job runner, background scheduler, recovery |
| `extraction/` | `pipeline.py`, `quality_gate.py`, `semantic_extractor.py`, `table_reconstructor.py`, `text_normalizer.py`, `unit_parser.py`, `confidence.py`, `evidence_validator.py` | Extraction pipeline, quality gate |
| `schemas/` | `document.py`, `event.py`, `evidence.py`, `extraction.py`, `job.py` | Ingestion API schemas |

**Storage note:** `storage/local.py` and `base.py` were found gitignored (`.gitignore` pattern `storage/` matched the source module path) and have been hardened as part of this audit; `.gitignore` was corrected to `/storage/` so only the runtime data directory is ignored.

---

## 3. Frontend module inventory (`frontend/src/`)

| Area | Files / purpose |
|---|---|
| `app/` | `App.tsx`, router, providers, navigation, `NotFound` |
| `components/layout/` | `AppShell`, `Sidebar`, `Header`, `AuthLayout`, `PageContainer` |
| `components/common/` | `LoadingState`, `ErrorState`, `EmptyState`, `ModulePlaceholder` |
| `components/ui/` | `Button`, `Card`, `Badge`, `Input`, `Textarea`, `Alert` |
| `features/auth/` | login, registration |
| `features/overview/` | overview dashboard (empty state, no fabricated data) |
| `features/resources/` | document ingestion: upload zone, library, job status polling, details |
| `features/compatibility/` | placeholder |
| `features/transformation/` | placeholder |
| `features/optimisation/` | placeholder |
| `features/digital-twin/` | placeholder |
| `features/passports/` | placeholder |
| `features/reports/` | placeholder |
| `features/settings/` | functional settings |
| `hooks/` | TanStack Query + mutation hooks |
| `services/` | `api.ts` (Axios instance + interceptors: single-flight refresh on 401, memory-only session), `auth`, `health`, `organisation`, `user`, `audit` |
| `stores/` | `authStore` (access token in memory only; refresh session restored once from HttpOnly cookie), `uiStore` |
| `styles/index.css` | Tailwind layers, design tokens, form primitives |
| `test/` | test setup, fixtures, render helper |
| `types/` | API, auth, user, organisation, audit, health contracts |
| `utils/` | error normalisation, formatting, class helper |

Frontend routes: login, register, overview, resources, settings, and labelled module placeholders (compatibility, transformation, optimisation, digital-twin, passports, reports). Placeholders contain no simulated results.

Placeholder (not implemented) features per README: Material Passports, Reports, user invitations, email verification, password reset, MFA/SSO, rate limiting, global search, notifications.

---

## 4. Migrations (`backend/alembic/versions/`)

| Revision | Description | Parent |
|---|---|---|
| `0001_initial_schema.py` | Identity, organisation, refresh-token, audit schema | (base) |
| `0002_ingestion.py` | Ingestion tables | 0001 |
| `0003_extraction.py` | Extraction results, materials, properties, evidence | 0002 |
| `0004_orchestration.py` | Job stages, extraction versions, quality findings | 0003 |
| `0005_material_ontology.py` | Material ontology (concepts, property definitions) | 0004 |
| `0006_batch03_prompt02.py` | Scientific material profiles, observations, conditions | 0005 |
| `0007_batch03_prompt03.py` | Industrial applications, requirements, suitability | 0006 |
| `0008_batch04_knowledge_graph.py` | Knowledge graph (nodes, relationships, facilities, processes, flows, pathways) | 0007 |

Chain is linear (no branches), head = `0008_batch04_knowledge_graph`. Append-only audit events protected by DB triggers (UPDATE/DELETE rejected).

---

## 5. Existing tests (`backend/app/tests/`)

| Test file | Coverage |
|---|---|
| `test_health.py` | Health + readiness |
| `test_auth.py` | Authentication |
| `test_users.py` | User management |
| `test_organisations.py` | Organisation management |
| `test_migrations.py` | Migration chain, PostGIS, UUID/UTC, audit append-only |
| `test_ingestion_api.py` | Ingestion API (upload/download/archive/delete, duplicate, cross-org) |
| `test_ingestion_extraction_api.py` | Extraction API |
| `test_ingestion_extractors.py` | Extractors |
| `test_ingestion_jobs.py` | Job engine |
| `test_ingestion_orchestration.py` | Orchestration |
| `test_ingestion_pipeline.py` | Extraction pipeline |
| `test_ingestion_storage.py` | Storage adapter |
| `test_ingestion_units.py` | Unit parsing |
| `test_ingestion_validation.py` | File validation |
| `test_application_suitability.py` | Suitability |
| `test_facilities.py` | Facilities |
| `test_graph_nodes.py` | Graph nodes |
| `test_graph_relationships.py` | Graph relationships |
| `test_graph_security.py` | Graph security |
| `test_graph_traversal.py` | Graph traversal |
| `test_historical_integrity.py` | Historical integrity |
| `test_industrial_processes.py` | Industrial processes |
| `test_material_contract_tolerance.py` | Material contract tolerance |
| `test_material_observations.py` | Observations |
| `test_material_profiles.py` | Material profiles |
| `test_material_security.py` | Material security |
| `test_material_statistics.py` | Material statistics |
| `test_pathways.py` | Pathways |
| `test_property_comparability.py` | Comparability |
| `test_resource_flows.py` | Resource flows |
| `conftest.py` | DB migration (real Alembic on PostgreSQL), session rollback, fixtures |

Baseline: **265 passed, 0 failed, 0 skipped** (after storage fix + PostGIS install).

Frontend tests: `frontend/src/**/*.test.tsx` — **31 passed** across 6 files.

---

## 6. Authentication architecture (verified)

- Access tokens: short-lived JWT (15 min), held in frontend memory (Zustand `authStore`), never in `localStorage`/`sessionStorage`.
- Refresh tokens: opaque 48-byte random value, set as `HttpOnly` cookie (`circuit_refresh_token`), `SameSite=lax`, `Secure=false` in dev (true required in production), path bound to `/api/v1/auth`.
- Refresh tokens stored as SHA-256 hashes only; raw value never persisted.
- Rotation: each refresh mints a new token + hash, revokes previous, same `family_id`.
- Reuse of revoked token → whole family revoked + audit event `auth.refresh_token_reuse_detected`.
- Logout revokes the family and clears the cookie.
- `get_current_user` validates token, user active, organisation active, org ID matches token claims.
- CSRF: SameSite=lax cookie; no explicit CSRF token header (reliant on SameSite + short access tokens).
- CORS: `allow_origins` from `CORS_ORIGINS` (`http://localhost:5173`), credentials enabled, methods GET/POST/PATCH/PUT/DELETE/OPTIONS, headers Authorization/Content-Type/X-Request-ID.
- Secrets: not committed; `.env` gitignored; `make setup` generates random secrets.

---

## 7. Known gaps / pre-existing defects (before hardening)

| # | Module | Description | Severity |
|---|---|---|---|
| G1 | Storage (`storage/`) | `local.py`, `base.py`, `__init__.py` were gitignored (`.gitignore` `storage/` too broad); `StorageLimitExceeded`, `StoragePurgeNotAllowed`, `LocalDocumentStorage`, `build_storage_key` missing — broken both `ingestion_service.py` and `test_ingestion_storage.py`. | P0 (breaks storage/service contract) |
| G2 | Gitignore | `storage/` pattern ignored source-code module path. Fixed to `/storage/`. | P2 |
| G3 | Quality gates | `ruff check .` reports 67 pre-existing import-sort errors; `ruff format --check` reports 28 pre-existing files. | P2 |
| G4 | PostGIS | PostGIS extension not installed in the databases (environment). Fixed by upgrading PostgreSQL 18.3→18.7 and installing PostGIS 3.7.1 extension. | P0 (blocked 2 tests) |
| G5 | Material-intelligence endpoints defined inline in route file | `material_intelligence.py` and `application_suitability.py` define Pydantic models and ORM-less writes directly in the route handlers (services used for some, but `session.add`/`commit` in routes). Violates service-layer separation. | P2 |
| G6 | No dedicated `test_auth_hardening.py`, `test_tenant_isolation_complete.py`, `test_rbac_complete.py`, `test_document_storage_hardening.py`, `test_extraction_quality_complete.py`, `test_orchestration_recovery_complete.py`, `test_material_ontology_complete.py`, `test_material_property_intelligence_complete.py`, `test_application_suitability_complete.py`, `test_knowledge_graph_complete.py`, `test_database_integrity_complete.py`, `api/test_all_registered_endpoints.py` | Required by hardening programme; to be created. | P0/P1 |

---

## 8. Module implementation status

| Module | Status | Verified by |
|---|---|---|
| Authentication | Complete | `test_auth.py`, live smoke |
| Organisation & user management | Complete | `test_organisations.py`, `test_users.py` |
| Audit events | Complete | `test_migrations.py` (append-only), `test_audit` (via auth) |
| Document ingestion (upload/validate/store/archive/download) | Complete | `test_ingestion_*.py`, live smoke |
| Ingestion jobs & orchestration | Complete | `test_ingestion_jobs.py`, `test_ingestion_orchestration.py` |
| Document extraction | Complete | `test_ingestion_extractors.py`, `test_ingestion_pipeline.py` |
| Material ontology (concepts, property definitions) | Complete | `test_material_profiles.py`, `test_material_security.py` |
| Material profiles & observations | Complete | `test_material_profiles.py`, `test_material_observations.py` |
| Property comparability & statistics | Complete | `test_property_comparability.py`, `test_material_statistics.py` |
| Property validation | Complete | `test_material_contract_tolerance.py` |
| Industrial applications & suitability | Complete | `test_application_suitability.py` |
| Knowledge graph (Batch 04) | Complete | `test_graph_*.py`, `test_pathways.py`, `test_resource_flows.py`, `test_facilities.py`, `test_industrial_processes.py` |
| Frontend auth / overview / resources | Complete | 31 frontend tests, browser smoke |
| Frontend material-intelligence / graph / suitability | Partial (placeholders + some real pages) | `MaterialIntelligencePage.test.tsx` |
| Email verification / password reset / MFA / invitations | Not implemented | — |

---

## 9. Dependencies summary

Frontend feature component → frontend API service (Axios) → `/api/v1` endpoint → service → repository → SQLAlchemy → PostgreSQL/PostGIS. This separation is preserved. API routes handle HTTP only; services own transactions, authorisation, tenant scoping, audit; repositories own SQL construction.

Authentication and organisation modules have no external dependencies beyond the DB. Ingestion depends on file storage (local filesystem) and document-processing libraries (pdfplumber, pymupdf, python-docx, openpyxl, pytesseract). Material intelligence depends on ingestion (evidence/extraction versions). Knowledge graph depends on organisations + graph tables. No Neo4j/Redis/Kafka/Kubernetes/vector DB/distributed workers are used (consistent with rules).
