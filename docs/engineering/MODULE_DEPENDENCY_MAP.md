# CIRCUIT — Module Dependency Map

**Direction of dependencies:** `depends on`. The architectural rule is
frontend → API service → FastAPI endpoint → service → repository → SQLAlchemy →
PostgreSQL/PostGIS. API endpoints do not contain business logic or repository queries;
services own transactions, authorisation, tenant scoping, and audit events.

---

## 1. Cross-cutting core (no domain dependencies)

| Module | Depends on | Notes |
|---|---|---|
| `app/core/config` | `pydantic-settings` | Reads `backend/.env`; validates DB URLs, JWT secret |
| `app/core/security` | `app/core/config`, `app/models/user` | Argon2id, JWT, refresh-token hashing |
| `app/core/exceptions` | `app/core.logging` | Error envelope; request ID context |
| `app/core/logging` | stdlib `logging` | Structured JSON logs |
| `app/core/middleware` | `app/core.exceptions`, `app/core.logging` | Request ID, security headers, access logging |
| `app/db/base` | SQLAlchemy | Declarative base, mixins, naming convention |
| `app/db/session` | `app/core.config` | Engine, session factory, `get_db` |
| `app/api/dependencies` | `app.core.security`, `app.db.session`, `app.services.*` | DB session, current user, role requirements, service factories |

---

## 2. Identity & access (foundational — depended on by everything)

| Module | Depends on | Notes |
|---|---|---|
| `app/models/user` | `app.db.base`, `app.models.organisation` (typing) | `UserRole` enum; `organisation_id` FK |
| `app/models/organisation` | `app.db.base` | Root tenant; `slug` format constraint |
| `app/models/refresh_token` | `app.db.base`, `app.models.user` (typing) | Hashed tokens, family rotation |
| `app/models/audit_event` | `app.db.base` | Append-only, JSONB metadata, DB triggers |
| `app/repositories/organisation_repository` | `app.models.organisation` | `add`, `get_by_id`, `slug_exists` |
| `app/repositories/user_repository` | `app.models.user` | `get_by_email`, `email_exists` |
| `app/repositories/refresh_token_repository` | `app.models.refresh_token` | `get_by_hash_for_update`, `revoke_family` |
| `app/repositories/audit_event_repository` | `app.models.audit_event` | `list_for_organisation`, `add` |
| `app/services/audit_service` | `app.repositories.audit_event_repository` | `record_audit_event` helper |
| `app/services/auth_service` | `app.repositories.{user,organisation,refresh_token}`, `app.core.security`, `app.services.audit_service` | Register/login/refresh/logout; atomic org+user |
| `app/services/user_service` | `app.services.audit_service` | Profile update |
| `app/services/organisation_service` | `app.repositories.organisation_repository`, `app.core.security`, `app.services.audit_service` | Org CRUD, admin-gated |
| `app/api/v1/endpoints/auth` | `app.api.dependencies`, `app.schemas.auth`, `app.services.auth_service` | Register/login/refresh/logout/me |
| `app/api/v1/endpoints/users` | `app.api.dependencies`, `app.schemas.user`, `app.services.user_service` | Profile |
| `app/api/v1/endpoints/organisations` | `app.api.dependencies`, `app.schemas.organisation`, `app.services.organisation_service` | Org CRUD |
| `app/api/v1/endpoints/audit_events` | `app.api.dependencies`, `app.schemas.audit`, `app.services.audit_service` | List audit events |

**Dependents of identity:** every domain module (ingestion, material intelligence, suitability, knowledge graph) depends on `get_current_user` / `CurrentUser` and the `organisation_id` tenant context.

---

## 3. Document ingestion (`app/modules/ingestion/`)

| Module | Depends on | Notes |
|---|---|---|
| `models/document` | `app.db.base` | `IndustrialDocument` (organisation_id FK) |
| `models/event` | `app.db.base`, `models/document` | `DocumentProcessingEvent` |
| `models/job` | `app.db.base`, `models/document` | `IngestionJob` |
| `models/extraction` | `app.db.base`, `models/document` | Extraction result/version/stage/quality finding |
| `repositories/document_repository` | `models.document` | Tenant-scoped document queries + partial unique index on checksum |
| `repositories/event_repository` | `models.event` | Processing-event queries |
| `repositories/extraction_repository` | `models.extraction` | Extraction queries |
| `repositories/job_repository` | `models.job` | `get_for_organisation`, `list_for_organisation`, `claim` |
| `storage/base` | — | `StoredObject`, `StorageObjectNotFound`, `DocumentStorage` base |
| `storage/local` | `app.core.config`, `storage/base` | Local filesystem storage (atomic write, SHA-256, path-traversal protection) |
| `validators/file_validator` | `app.core.config` | File signature/MIME/size validation |
| `extractors/*` | `storage` (via injected fake or real), `validators` | PDF/DOCX/XLSX/CSV/OCR extraction |
| `processors/*` | `extractors`, `extraction/*` | Document processing |
| `workers/runner` | `repositories.job`, `storage`, `services.ingestion` | Job execution |
| `workers/scheduler` | `workers.runner` | Background scheduling + `recover_and_dispatch_jobs` (called in `main.py` lifespan) |
| `services/ingestion_service` | `repositories.*`, `storage`, `validators`, `app.services.audit_service` | Upload/archive/delete/download/read; tenant-scoped |
| `services/extraction_service` | `repositories.*`, `extractors`, `extraction/*` | Extraction orchestration |
| `services/orchestrator` | `repositories.job`, `services.extraction_service` | Job stages, retry, cancel, reprocess |
| `schemas/*` | pydantic | Ingestion request/response schemas |
| `app/api/v1/endpoints/ingestion` | `app.api.dependencies`, `app.modules.ingestion.services`, `app.modules.ingestion.workers.scheduler` | All ingestion HTTP routes |

**Depended on by:** material intelligence (evidence records, extraction versions), suitability (evidence references), knowledge graph (evidence linkage).

---

## 4. Material intelligence (`app/modules/material_intelligence/`)

| Module | Depends on | Notes |
|---|---|---|
| `models/material_concept` | `app.db.base` | `material_concepts` (global reference) |
| `models/material_profile` | `app.db.base`, `models.material_concept`, `app.models.organisation` | `organisation_id` nullable (GLOBAL_REFERENCE) |
| `models/material_property_observation` | `app.db.base`, `models.material_profile`, `models.material_concept`, `models.property_definition`, `app.models.organisation` | `organisation_id` FK |
| `models.measurement_condition` | `app.db.base`, `models.material_property_observation` | One per observation |
| `models.observation_version` | `app.db.base`, `models.material_property_observation`, `app.models.user` | Audit versions |
| `models.property_definition` | `app.db.base` | `material_property_definitions` (global reference) |
| `repositories/material_profile_repository` | `models.material_profile` | Profile queries |
| `repositories/material_property_observation_repository` | `models.material_property_observation` | Observation queries |
| `repositories/observation_version_repository` | `models.observation_version` | Version queries |
| `services/material_intelligence_service` | `repositories.*` | Profile/observation CRUD, comparability, statistics |
| `services/application_service` | `app.models.industrial_application` | Application/requirement CRUD |
| `services/suitability_service` | `app.models.*`, `services.material_intelligence_service`, `services.property_comparability` | Suitability evaluation |
| `services/property_comparability` | — | Unit conversion, dimension compatibility |
| `services/property_validation` | — | Observation validation against property definitions |
| `app/api/v1/endpoints/material_intelligence` | `app.api.dependencies`, `app.models.*`, `app.modules.material_intelligence.services.*`, `app.schemas.*` | Concepts, definitions, profiles, observations, compare, validate, review, supersede, conditions, statistics, completeness |

**Depended on by:** suitability (profiles, observations, evidence), knowledge graph (evidence linkage via material profiles).

---

## 5. Industrial applications & suitability (`app/models/industrial_application.py`, endpoints in `material_intelligence.py`)

| Module | Depends on | Notes |
|---|---|---|
| `models/industrial_application` | `app.db.base`, `app.models.material_profile`, `app.models.material_property_observation`, `app.models.property_definition`, `app.models.user` | Applications, requirements, suitability, requirement assessments |
| `app/services/application_service` | `app.models.industrial_application` | Application/requirement CRUD |
| `app/services/suitability_service` | `app.models.industrial_application`, `app.modules.material_intelligence.services.*` | Suitability evaluation engine |
| `app/api/v1/endpoints/application_suitability` | `app.api.dependencies`, `app.models.*`, `app.modules.material_intelligence.services.application_service`, `app.modules.material_intelligence.services.suitability_service`, `app.schemas.application_suitability` | Applications, requirements, suitability |

**Depends on:** material intelligence (profiles, observations, property definitions), identity (organisation scoping).

---

## 6. Knowledge graph (`app/modules/knowledge_graph/`) — Batch 04

| Module | Depends on | Notes |
|---|---|---|
| `models/enums` | — | `GraphNodeType`, `GraphRelationshipType`, `GraphRelationshipStatus`, `ResourceFlowType`, `PathwayStatus` |
| `models/graph_node` | `app.db.base` | `graph_nodes` (organisation_id, optional global) |
| `models/graph_relationship` | `app.db.base`, `models.graph_node` | Typed relationships with evidence |
| `models/graph_relationship_evidence` | `app.db.base` | Evidence-backed relationships |
| `models/graph_review_event` | `app.db.base` | Review history |
| `models/facility` | `app.db.base`, `app.models.organisation` | `facilities` (PostGIS Point optional) |
| `models.industrial_process` | `app.db.base`, `models.facility` | `industrial_processes` |
| `models.resource_flow` | `app.db.base` | `resource_flows` (potential vs actual) |
| `models.symbiosis_pathway` | `app.db.base` | `industrial_symbiosis_pathways`, `pathway_stages` |
| `repositories/*` | respective models | Tenant-scoped graph queries |
| `services/graph_traversal_service` | `repositories.graph_node`, `repositories.graph_relationship` | Bounded traversal (max depth), cycle handling |
| `services/*_service` | respective repositories + `app.services.audit_service` | Node/relationship/facility/process/flow/pathway CRUD |
| `services/compatibility_registry` | — | Relationship type compatibility rules |
| `app/api/v1/endpoints/knowledge_graph` | `app.api.dependencies`, `app.modules.knowledge_graph.services.*`, `app.modules.knowledge_graph.schemas.*` | All graph HTTP routes |

**Depends on:** identity (organisation scoping). No dependency on ingestion/material-intelligence at the model level (evidence linkage is by ID reference).

---

## 7. Frontend (`frontend/src/`)

| Module | Depends on (backend) | Notes |
|---|---|---|
| `services/api.ts` | `VITE_API_BASE_URL` → `/api/v1` | Axios instance; auth header from `authStore`; single-flight refresh on 401 |
| `services/auth` | `POST /api/v1/auth/{login,register,refresh,logout}`, `GET /auth/me` | Token in memory (Zustand), refresh cookie HttpOnly |
| `services/health` | `GET /api/v1/health`, `GET /api/v1/health/ready` | — |
| `services/organisation` | `GET/POST/PATCH /api/v1/organisations/{me}` | — |
| `services/user` | `GET/PATCH /api/v1/users/me` | — |
| `services/audit` | `GET /api/v1/audit-events/` | — |
| `stores/authStore` | cookie (HttpOnly), `services/auth` | Access token in memory only; session restored once from cookie |
| `features/auth` | `services/auth` | Login/register screens |
| `features/resources` | `services.*` ingestion | Upload, library, job polling, details |
| `features/material-intelligence` | `services.*` material-intelligence | Profile explorer, observations, comparability (partial — some placeholder) |
| `features/settings` | `services/user`, `services/organisation` | Functional settings |
| Placeholder features (compatibility, transformation, optimisation, digital-twin, passports, reports) | none (no real backend calls) | Labelled placeholders; no simulated results |

---

## 8. Dependency layers (summary)

```
Layer 0 (infra):     PostgreSQL 18 + PostGIS 3.7, filesystem storage
Layer 1 (core):      config, security, logging, exceptions, middleware, db/session, db/base
Layer 2 (identity):  models (user, organisation, refresh_token, audit_event), repositories, services (auth, user, organisation, audit)
Layer 3 (ingestion): models, repositories, storage, validators, extractors, workers, services (ingestion, extraction, orchestrator)
Layer 4 (material):  models (concept, profile, observation, condition, version, property_definition), repositories, services (intelligence, application, suitability, comparability, validation)
Layer 5 (graph):     models (node, relationship, facility, process, flow, pathway), repositories, services (graph + traversal)
Layer 6 (API):       FastAPI routers/endpoints (auth, users, organisations, audit, ingestion, material_intelligence, application_suitability, knowledge_graph, health)
Layer 7 (frontend):  React services/stores/features → Axios → /api/v1
```

No module depends on a layer above it. No Neo4j/Redis/Kafka/Kubernetes/vector DB/distributed workers are introduced.
