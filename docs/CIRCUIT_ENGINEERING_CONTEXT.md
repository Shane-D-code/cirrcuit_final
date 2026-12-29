# CIRCUIT — Engineering Context

**Canonical reference for future agents.** Concise summary of the platform
baseline, key patterns, and current state. Prefer this document before
rediscovering the repository.

## 1. Repository state

- Working tree: `main`, audit baseline HEAD `687bd4b31d1cdeac8ee292212d26dc9c21a5094c`
  with 713 dirty paths (pre-existing staged/uncommitted work), 2 commits ahead of
  `origin/main`; recovery checkpoint outside repo at
  `/private/var/folders/d9/2l__tx31251fjff54rhrt1bc0000gn/T/opencode/circuit-checkpoint/`.
  No commits/pushes were made during the production-readiness audit.
- Migration head: **`0042_rls_policy_refinements`** (RLS policy refinements +
  `circuit_has_active_evidence_grant()` / `circuit_current_actor_role()` /
  marketplace-visibility helpers on top of `0041_complete_rls_and_roles` and
  Phase 9E `0039_9e_updated_at`). Phase 8E is `0032_exchange_policy`.
  Caveat: `alembic upgrade head`/`downgrade base` PASS cleanly to head;
  `alembic check` still emits cosmetic ORM/migration metadata drift
  (index/default/comment mismatches across ~50 tables — no missing tables or
  broken RLS policies). Reconcile via autogenerate review before production.
- Production audit verdict (2026-12-28/29): **NOT PRODUCTION READY / FAIL**.
  Primary remaining blockers: residual Pillow CVE-2026-137940 (no fix version;
  13.0.0 is latest), no staging/pentest/legal/pilot (all external, BLOCKED),
  ML blocked by absence of real operational data. **Database RLS and
  least-privilege roles are now RESOLVED / PASS.** See
  `docs/PRODUCTION_READINESS_FINAL_REPORT.md` and
  `docs/PRODUCTION_RISK_REGISTER.md`.
- Verified baseline after audit fixes: backend **598 passed / 4 skipped** (full
  suite runs under non-superuser `circuit_app` role with RLS/FORCE RLS
  enforced, ClamAV 1.5.5 real EICAR), ruff check/format clean; frontend
  typecheck/lint clean, 9 files / 55 tests pass, build passes,
  `npm audit --omit=dev` 0; local backup/restore roundtrip matches 136 tables /
  8,503 rows; async upload→queue→worker→outbox E2E tests pass; `pip-audit`
  fails on Pillow 13.0.0 CVE-2026-137940 (no fix).
- Production features added during audit: ClamAV malware scanning/quarantine
  with fail-closed production config (`app/core/malware_scan.py`, migration
  `0040_malware_scanning`), async queue/worker/outbox fixes, repaired
  `scripts/backup_db.sh` + `scripts/restore_verify.sh`, strict CI security
  gates (no `|| true`) and removal of fake-success deployment jobs.
  - `0024_policy_source_registry` — regulatory source registry.
  - `0025_policy_clauses_review` — policy clauses, extraction candidates,
    review workspace.
  - `0026_policy_obligations` — policy obligations, versions, reviews.
  - `0027_applicability_rules` — applicability rules, conditions, versions.
  - `0028_compliance_profiles` — compliance profiles and assessments.
  - `0029_ml_registry` — model registry, dataset versions, evaluation results,
    policy embeddings, retrieval queries.
  - `0030_ml_timestamps` — updated_at on evaluation_results and retrieval_queries.
  - `0031_change_intelligence` — policy change events.
  - `0032_exchange_policy` — exchange and industrial workflow policy integration
    columns on listings, match_results, quote_requests, orders, shipments.
- Migrations are additive only; never edit applied migrations. New migrations
  are authored on top of the current head.
- Test database: `circuit_test` (name must end in `_test`), rebuilt from
  migrations by the test session fixture (`downgrade base` → `upgrade head`).

## 2. Tech stack

- Backend: FastAPI modular monolith, SQLAlchemy 2.x, Alembic, Pydantic v2,
  PostgreSQL 18 + PostGIS 3.7, psycopg 3 (sync), Argon2id, JWT access +
  rotating refresh tokens.
- Frontend: React 19, Vite, TanStack Query, React Hook Form + Zod, Lucide
  icons, Tailwind, Vitest + jsdom + React Testing Library.
- Tests: backend `pytest` against isolated PostgreSQL; frontend `vitest run`.

## 3. Key architectural patterns (follow for all new code)

- **Layering:** endpoints → services → repositories → models. Endpoints handle
  HTTP only; services own transactions, authorisation, tenant scoping and
  audit; repositories build queries; models map schema.
- **Tenant isolation:** `organisation_id` always derived from
  `current_user.organisation_id` (loaded from DB in `get_current_user`), never
  from client input. Cross-tenant lookups return `404` (no existence
  disclosure). **DB-level tenant isolation is now ENFORCED:** Row-Level Security
  (`circuit.tenant_org_id`) is enabled with `FORCE RLS` on 134/136 public tables
  (518 `rc2_*` policies); only `alembic_version` and `spatial_ref_sys` exempt
  (no tenant data). Runtime roles `circuit_app`/`circuit_worker`/
  `circuit_readonly` are non-superuser/non-BYPASSRLS/non-owner; the application
  connects as `circuit_app`. A transaction-local `circuit.actor_role` GUC is set
  server-side from the authenticated user's DB role (never client input) so
  platform operators (`ADMIN`) can resolve cross-tenant disputes. Full backend
  suite (598 passed / 4 skipped) runs under `circuit_app` with 0 failures.
  Application-layer scoping remains the primary guard; DB RLS is defense-in-depth.
- **Authorisation:** `CurrentUser` / `AdminUser` / `require_roles(...)` in
  `app/api/dependencies.py`. Write roles: `ADMIN`, `ANALYST`, `OPERATOR`.
  Review/publish roles: `ADMIN`, `ANALYST`.
- **Audit:** `record_audit_event(...)` in the same transaction as the domain
  change; dot-namespaced actions; JSONB `metadata`; append-only.
- **Errors:** `AppError` subclasses (`NotFoundError`, `ConflictError`,
  `ForbiddenError`, `ValidationError`, `UnauthorizedError`) → standard error
  envelope with `request_id`.
- **Schemas:** Pydantic v2, `extra="forbid"` on writes, separate read/write
  models, `OrganizationId` never accepted from client.
- **Migrations:** UUID PKs, `TIMESTAMPTZ`, `naming_convention`, constraints +
  indexes, `server_default` for timestamps.
- **No duplicates:** do not re-implement ingestion, evidence, audit,
  notifications, workers, organisations or facilities. Reuse
  `app/modules/ingestion`, `app/modules/knowledge_graph`, `app/models/permit`,
  `app/models/report` (assessment snapshots), `app/models/standard` (governance
  pattern), `app/services/audit_service`, `app/services/notification_service`.

## 4. Phase 8 — Policy Intelligence

### Milestone 8A — Regulatory Foundation — delivered (previously)

**New module:** `backend/app/modules/policy/` with models, repositories,
schemas and services.

**Database tables:**
- `regulatory_authorities`, `regulatory_sources`, `policy_documents`,
  `policy_document_versions`, `policy_amendments`, `policy_ingestion_history`
- `material_categories`, `industrial_activities`, `regulatory_entity_types`,
  `jurisdictions`, `required_evidence_types`
- `policy_clauses`, `policy_clause_versions`, `policy_extractions`,
  `extraction_reviews`

**Endpoints** (`/api/v1/policy/*`):
- `authorities`, `sources`, `documents`, `clauses`, `extractions`

**Frontend:** `frontend/src/features/policy/` — `PolicyWorkspace`,
`RegulatorySourceExplorerPage`, `PolicyDocumentsPage`,
`DocumentReviewWorkspacePage`; navigation section "Policy Intelligence"
(ADMIN/ANALYST/OPERATOR); routes under `/policy/*`.

**Tests:** `app/tests/test_policy_registry.py` (17 tests) — CRUD, permissions,
versioning, amendments, extraction/review lifecycle, cross-tenant isolation,
audit preservation.

### Milestone 8B — Deterministic Policy Intelligence Engine — delivered

**New backend tables (migrations 0026–0028):**
- `policy_obligations`, `policy_obligation_versions`, `policy_obligation_reviews`
- `applicability_rules`, `applicability_conditions`,
  `applicability_rule_versions`, `applicability_rule_reviews`
- `organisation_compliance_profiles`, `facility_compliance_profiles`,
  `compliance_assessments`, `compliance_findings`, `compliance_evidence`,
  `compliance_reviews`

**New backend modules:**
- `app/modules/policy/models/` — PolicyObligation, PolicyObligationVersion,
  PolicyObligationReview, ApplicabilityRule, ApplicabilityCondition,
  ApplicabilityRuleVersion, ApplicabilityRuleReview,
  OrganisationComplianceProfile, FacilityComplianceProfile,
  ComplianceAssessment, ComplianceFinding, ComplianceEvidence,
  ComplianceReview
- `app/modules/policy/applicability_engine/` — deterministic three-valued
  logic applicability engine (no LLM)
- `app/modules/policy/services/` — PolicyObligationService (lifecycle state
  machine), ApplicabilityRuleService, ComplianceProfileService,
  ComplianceAssessmentService (immutable assessment engine)
- `app/modules/policy/repositories/` — repositories for all new models
- `app/modules/policy/schemas/` — Pydantic v2 schemas for all new models
- `app/api/v1/endpoints/policy/` — obligations, applicability_rules,
  compliance_profiles, compliance_assessments

**New frontend pages:**
- `ObligationExplorerPage`, `ObligationDetailPage`,
- `ApplicabilityRulesPage`, `ComplianceAssessmentPage`,
- `ComplianceProfilesPage`

**Obligation lifecycle:** DRAFT → EXTRACTION_PENDING → UNDER_REVIEW →
APPROVED → ACTIVE → SUPERSEDED / WITHDRAWN / EXPIRED / REJECTED.
Only authorised reviewers (ADMIN/ANALYST) may approve obligations.

**Applicability engine:** deterministic three-valued logic
(TRUE/FALSE/INDETERMINATE) over condition groups (AND/OR). Missing required
inputs yield INDETERMINATE — never false non-applicability.

**Compliance assessments:** immutable snapshots preserving obligation, clause,
source and rule versions at assessment time. Reassessment creates new
snapshots; historical assessments are never overwritten.

**Frontend routes:** `/policy/obligations/*`, `/policy/applicability-rules/*`,
`/policy/compliance-profiles/*`, `/policy/compliance-assessments/*`.

**Tests:** `app/tests/test_policy_engine.py` (24 tests) — obligation CRUD,
lifecycle transitions, reviews, applicability rules, deterministic evaluation,
compliance profiles, assessments, evidence, tenant isolation, permissions.

### Milestone 8C — AI/ML Policy Intelligence — delivered

**New backend tables (migrations 0029–0030):**
- `model_registry`, `dataset_versions`, `evaluation_results`
- `policy_embeddings`, `retrieval_queries`

**New backend modules:**
- `app/modules/policy/models/` — ModelRegistry, DatasetVersion,
  EvaluationResult, PolicyEmbedding, RetrievalQuery
- `app/modules/policy/services/` — ModelRegistryService (model/dataset/evaluation
  CRUD, approval workflow), EmbeddingService (chunking, indexing,
  consistency checks), RetrievalService (full-text + semantic + hybrid)
- `app/modules/policy/repositories/` — repositories for all new models
- `app/modules/policy/schemas/` — Pydantic v2 schemas for model registry,
  datasets, evaluations, embeddings, retrieval queries, RAG
- `app/api/v1/endpoints/policy/ml/` — models, datasets, evaluations,
  embeddings, retrieval, RAG assistant

**Retrieval architecture:** PostgreSQL full-text search (tsvector/ts_rank,
no pgvector dependency) + SQL cosine similarity over stored JSONB embeddings
as semantic fallback. Hybrid search merges both. Full-text + metadata search
is always available; vector search is never a dependency for compliance.

**AI safeguards:** Retrieval enforces tenant permissions before returning
content. Citations are validated against verified clauses. AI suggestions are
reviewable candidates, never authoritative compliance decisions.

**Model registry:** tracks model name, version, type, artefact hash,
deployment/approval status, known limitations. Evaluation results track
recall@K, MRR, citation correctness, hallucination rate, unsupported-claim
rate, human correction rate. Fine-tuning is conditional on reviewed data
and measurable improvement. No foundation model trained from scratch.

**Frontend routes:** `/policy/ml/*` (retrieval, RAG, model registry).

**Tests:** `app/tests/test_policy_ml.py` (12 tests) — model registry, datasets,
evaluations, retrieval, RAG, tenant isolation, permissions.

### Milestone 8D — Regulatory Change Intelligence — delivered

**New backend tables (migration 0031):**
- `policy_change_events`

**New backend modules:**
- `app/modules/policy/models/policy_change_event.py` — PolicyChangeEvent model
- `app/modules/policy/repositories/policy_change_event_repository.py` — repository
- `app/modules/policy/services/change_intelligence_service.py` — change detection,
  impact classification, review workflow, reassessment triggers
- `app/api/v1/endpoints/policy/change_intelligence.py` — change event CRUD, review,
  impact classification, reassessment triggers

**Change event lifecycle:**
- Change types: new_document, amendment, supersession, repeal, changed_clause,
  changed_threshold, changed_effective_date, changed_exemption, changed_reference
- Impact classifications: CONFIRMED_IMPACT, POTENTIAL_IMPACT, REQUIRES_REVIEW,
  NO_IDENTIFIED_IMPACT
- Review workflow: pending → completed / review_required / approved / rejected
- AI-suggested changes are never classified as CONFIRMED_IMPACT without human review
- A detected amendment does not automatically declare an organisation non-compliant

**Frontend routes:** `/policy/change-intelligence/*`

**Tests:** `app/tests/test_policy_change.py` (9 tests) — change event CRUD, review
workflow, impact classification, reassessment triggers, tenant isolation.

### Milestone 8E — Exchange and Industrial Workflow Integration — delivered

**New backend tables (migration 0032):**
- Adds regulatory columns to existing exchange tables:
  `supply_listings`, `demand_listings`, `match_results`, `quote_requests`,
  `orders`, `shipments` (regulatory_requirements, regulatory_status,
  regulatory_assessment_id, transporter_permit_valid).

**New backend modules:**
- `app/modules/policy/services/exchange_integration_service.py` —
  PolicyExchangeIntegrationService: listing readiness, match constraints,
  order context, fulfilment obligations, unified dashboard.
- `app/api/v1/endpoints/policy/exchange_integration.py` — listing readiness,
  match constraints, order context, fulfilment obligations, unified dashboard.

**Frontend routes:** `/policy/exchange/*`

**Tests:** `app/tests/test_policy_exchange.py` (7 tests) — listing readiness,
match constraints, order context, fulfilment obligations, unified dashboard,
tenant isolation.

## 5. How to run

Backend (from `backend/`):
- `.venv/bin/python -m pytest app/tests/` — full suite
- `.venv/bin/ruff check . && .venv/bin/ruff format --check .` — lint/format
- `.venv/bin/python -m alembic upgrade head` — apply migrations
- `.venv/bin/python -m alembic check` — notes pre-existing model/migration
  drift (known, out of scope for 8A)

Frontend (from `frontend/`):
- `npm run lint` — ESLint
- `npx tsc --noEmit` — typecheck
- `npm run test` — Vitest
- `npm run build` — Vite build

## 6. Out of scope for 8E (deferred to post-Phase 8)

- Real regulator document seeding (MoEFCC Fly Ash Notification, CPCB
  directions, SPCB consent conditions, e-Gazette, BIS IS codes)
- Malware scanning integration for policy document uploads
- Automated source monitoring crawling (respecting robots.txt, rate limits)
- Fine-tuned embedding models (conditional on reviewed dataset quality)

## 6. Phase 9 — ML Intelligence Foundation (complete 9A–9E)

**Migration head:** `0039_9e_updated_at` (Phase 9E)

**New module:** `backend/app/modules/ml_intelligence/` with models, repositories,
services, and API endpoints.

**Database tables (migrations 0034–0039):**
- `prediction_records`, `data_drift_records` (0033 — Phase 9A)
- `material_quality_anomalies`, `anomaly_reviews`, `quality_reviews` (0034 — 9B)
- `forecast_records`, `forecast_accuracy` (0035 — 9C)
- `resource_recovery_opportunities`, `recommendation_reviews`,
  `processing_requirements` (0036 — 9D)
- `updated_at` on `recommendation_reviews` (0037 — 9D fix)
- `exchange_opportunities`, `conversion_predictions`,
  `fulfilment_risk_assessments`, `cost_estimates`, `predictive_alerts` (0038 — 9E)
- `updated_at` on 9E tables (0039 — 9E fix)
- Extended `model_registry.model_type` with: `anomaly_detector`, `regressor`,
  `forecaster`, `ranker`

**New backend modules:**
- `app/modules/ml_intelligence/models/` — 13 models across all milestones
- `app/modules/ml_intelligence/repositories/` — 11 repositories with tenant isolation
- `app/modules/ml_intelligence/services/` — 10 services:
  DatasetService, FeatureService, AnomalyDetectionService,
  PropertyPredictionService, ClassificationService, QualityService,
  ForecastingService, RecommendationService, PredictiveMatchingService,
  PredictiveExchangeService
- `app/api/v1/endpoints/ml_intelligence/` — 11 API routers with 50+ endpoints

**API routes:** `/api/v1/anomalies/*`, `/api/v1/drift/*`, `/api/v1/forecasts/*`,
`/api/v1/matching/*`, `/api/v1/ml-intelligence/*`, `/api/v1/ml/materials/*`,
`/api/v1/prediction-records/*`, `/api/v1/predictions/*`, `/api/v1/recommendations/*`,
`/api/v1/ml/exchange/*`

**Dependencies added:** numpy, pandas, scikit-learn

**New tests:** `app/tests/test_ml_intelligence_*.py` (6 test files, ~55 tests)

**Reused infrastructure:** Phase 8's model_registry, dataset_versions,
evaluation_results tables; ModelRegistryService patterns; audit logging;
RLS tenant isolation; background job queue; existing EnvironmentalImpact,
RateCard, Shipment, Order models; deterministic matching engine;
material suitability engine; policy applicability engine.

**Data limitations:** Production DB has 10 material profiles, 37 observations,
0 listings, 0 matches, 0 orders, 0 shipments. Models that require historical
exchange data (forecasting, conversion prediction, fulfilment risk, ranking)
operate in experimental/insufficient-data mode until operational data
accumulates.

## 7. Constraints (non-negotiable)

- Never treat LLM output as law; verified KB is authoritative.
- Missing information → explicit unresolved/indeterminate outcome, never false
  non-applicability.
- Never mutate historical assessments; immutable snapshots.
- No cross-tenant exposure of restricted policy evidence.
- Do not invent Indian legal provisions, thresholds or effective dates.
- No foundation model trained from scratch; no unnecessary vector database.

---

## 8. Frontend State (Post-Frontend UX Audit & Redesign)

**Repository:** `frontend/`  
**Stack:** React 19, TypeScript, Vite, TanStack Query v5, React Router DOM v6, Tailwind CSS, Zustand, Axios, React Hook Form + Zod, Lucide React, Recharts, Vitest + jsdom + React Testing Library  
**Baseline (production audit 2026-12-28/29):** 599 backend tests passed / 3 skipped (with ClamAV real EICAR), 55 frontend tests passed, lint clean, typecheck clean, build clean (with >500 kB chunk warning); production readiness still FAIL due RLS/migration drift/Pillow CVE and blocked external gates.  
**Design system:** Editorial Industrial Intelligence (warm ivory #F8F5ED, paper white #FFFDF8, sage green #B8CE91, soft pink #F2AFC4, muted cyan #A9DDE0, deep charcoal #252525, muted text #68675F, subtle grid lines #E8E3D9)  
**Typography:** DM Serif Display serif for headlines, Inter sans-serif for body/nav/forms/tables, IBM Plex Mono for technical identifiers  
**Layout:** Sidebar 256px / collapsed 72px, Header 64px, Max content width 1440px  
**Navigation:** Minimal top navigation (8 sections), sidebar retained for mobile/complex workflows  
**Visual reference:** PLM editorial website (graph-paper backgrounds, pastel feature panels, oversized serif typography)

### 8.1 Current Top-Level Navigation (11 sections)

Overview, Resources, Assessments, Standards, Policy Intelligence, Network, Exchange, Matching, Commercial, Fulfilment, Administration

### 8.2 Target Top-Level Navigation (8 sections)

Overview, Materials & Resources, Compliance & Standards, Industrial Network, Exchange, Transactions & Logistics, Intelligence, Administration

### 8.3 Phase 9 Frontend Integration Status

Phase 9 frontend pages exist under `/intelligence/*` (IntelligenceWorkspace, MaterialQualityPage, SupplyDemandForecastPage, ResourceRecoveryPage, PredictiveExchangePage, ModelGovernancePage). Backend Phase 9 API endpoints (material quality, forecasting, resource recovery, predictive exchange, model governance) are implemented; some have dedicated frontend pages, others are called via workspace-level services.

**Phase 9 API route groups:**
- `/api/v1/ml/materials/*` — quality profile, history, consistency, anomalies, predictions
- `/api/v1/anomalies/*` — anomaly detection
- `/api/v1/predictions/*` — property predictions
- `/api/v1/prediction-records/*` — prediction records
- `/api/v1/drift/*` — data drift
- `/api/v1/ml/forecasts/*` — supply/demand forecasting
- `/api/v1/ml/recommendations/*` — material-to-application, opportunities
- `/api/v1/ml/exchange/*` — predictive matching, conversion, fulfilment risk, cost, alerts
- `/api/v1/ml-intelligence/*` — datasets, models, features

**Data readiness:** 10 material profiles, 37 observations, 0 listings, 0 matches, 0 orders, 0 shipments. Models operate in experimental/insufficient-data mode. Frontend must show baseline estimates with explicit warnings, never fake data, never stale-as-current.

### 8.4 Key Frontend Patterns

- Auth: access token in Zustand store (never localStorage), HttpOnly refresh cookie, Axios 401 interceptor with single in-flight refresh
- API: `apiClient` with `withCredentials: true`, base URL `VITE_API_BASE_URL` (default `http://localhost:8000/api/v1`)
- Server state: TanStack Query only; no duplicate server-state management
- Role-based access: navigation sections use `allowedRoles`; pages check `canWrite` inline (ADMIN/ANALYST/OPERATOR); VIEWER not explicitly enforced
- Forms: React Hook Form + Zod; inline validation
- Components: `src/components/ui/` (Button, Card, Alert, Badge, Input, Select, Textarea), `src/components/workspace/` (MetricCard, DataTable, DetailDrawer, EvidenceCard, etc.)

### 8.5 Known Frontend Issues

- No Phase 9 pages/hooks/services
- 11 top-level navigation sections (too many)
- Duplicate pages: ResourcesPage vs DocumentLibraryPage; MaterialLibraryPage vs MaterialExplorerPage vs MaterialIntelligencePage; NewAssessmentPage vs ApplicationSuitabilityPage
- No-op buttons on EditSupplyListingPage, SupplyListingDetailsPage, MaterialExplorerPage
- Inconsistent color system (coastal-* vs circuit-* vs hardcoded hex in Alert)
- Alert uses hardcoded hex colors not in coastal palette
- Breadcrumbs use `<a href>` instead of `<Link>`
- PageHeader h1 oversized on data pages
- VIEWER role not explicitly enforced in navigation
- Orphaned unrouted pages: DigitalTwinPage, OptimisationPage, TransformationPage, CompatibilityPage, PassportsPage, MaterialIntelligencePage, ApplicationSuitabilityPage
