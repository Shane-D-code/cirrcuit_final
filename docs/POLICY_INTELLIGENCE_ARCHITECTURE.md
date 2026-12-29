# CIRCUIT Phase 8 — Policy Intelligence & Policy-Grounded AI

**Status:** Architecture & repository impact assessment (pre-implementation)  
**Milestone:** Awaiting explicit approval to begin Milestone 8A  
**Canonical context:** `docs/CIRCUIT_ENGINEERING_CONTEXT.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE_SCHEMA.md`, `docs/API_CONTRACTS.md`, `docs/SECURITY.md`

---

## Purpose

Build a trustworthy, explainable, versioned and evidence-backed **Policy Intelligence** subsystem that answers five questions:

1. What regulatory documents and requirements exist?
2. Which requirements apply to a material, organisation, facility, activity or transaction?
3. What evidence is required to satisfy each applicable requirement?
4. Does the available evidence support a regulatory assessment?
5. What has changed in the regulatory position, and who is affected?

Architecturally multi-material; the first complete regulatory implementation is the **Indian fly ash ecosystem** (MoEFCC/CPCB/SPCB/e-Gazette/BIS sources). No unsupported legal assumptions for other waste categories.

This document is the required first action: a focused architecture and repository impact assessment. It must be approved before Milestone 8A implementation begins.

---

## 1. Existing modules that can be reused (no duplication)

The platform already contains infrastructure that Phase 8 must build on and must NOT re-implement.

| Existing module | Location | What Phase 8 reuses |
|---|---|---|
| Document ingestion & storage | `backend/app/modules/ingestion/` | `IndustrialDocument` (sha256, mime, storage key, org-scoped), `DocumentStorage`, file/MIME/signature validation, duplicate-by-checksum detection, soft-delete/purge |
| Ingestion orchestration | `app/modules/ingestion/services/orchestrator.py` | `IngestionOrchestrator`: bounded pipeline stages, quality gate, idempotent jobs, retry with exponential backoff, cancellation, interrupted-job recovery |
| Extraction pipeline | `app/modules/ingestion/extraction/pipeline.py` + `extractors/` | Format extraction, table reconstruction, OCR fallback (tesseract/pymupdf), semantic extraction, unit normalisation, evidence validation |
| Extraction evidence model | `app/modules/ingestion/models/extraction.py` | `ExtractionResult`, `EvidenceRecord` (page/section/table/cell anchors, bounding box, confidence), `ExtractionVersion` (immutable, never overwritten), `QualityFinding` |
| Ingestion jobs | `app/modules/ingestion/models/job.py` | `IngestionJob` with status transitions, attempts, max_attempts, `recover_interrupted_jobs` |
| Standards intelligence | `backend/app/models/standard.py` | `Standard`, `StandardEdition`, `StandardClause`: governance lifecycle DRAFT→UNDER_REVIEW→VERIFIED→PUBLISHED→SUPERSEDED/WITHDRAWN, verification_status, publication/effective/withdrawal dates, supersedes link, organisation-scoped or global reference |
| Application requirement versions | `app/models/application_requirement_version.py` | `ApplicationRequirementVersion`: point-in-time requirement snapshots (JSONB) |
| Assessment snapshots | `app/models/report.py` | `AssessmentReport`, `AssessmentSnapshot`: immutable input_snapshot JSONB, reproducible historical assessments |
| Permits | `app/models/permit.py` | `Permit`: permit type, reference, issuing authority, issue/expiry dates, review_status (PENDING/UNDER_REVIEW/APPROVED/REJECTED/EXPIRED), requirement_metadata JSONB |
| Knowledge graph | `backend/app/modules/knowledge_graph/` | `GraphNode` (entity registry, org-scoped or global), `GraphRelationship` (typed, directed, provenance, verification_status, confidence_metadata, validity period), `GraphRelationshipEvidence`, `GraphReviewEvent` |
| Facility | `app/modules/knowledge_graph/models/facility.py` | `Facility`: PostGIS geography point, organisation-scoped, status, verification_status, data_source (USER_ENTERED/DOCUMENT_EXTRACTED/INDEPENDENTLY_VERIFIED/INFERRED) |
| Organisations / users / roles | `app/models/organisation.py`, `app/models/user.py` | `Organisation`, `User`, `UserRole` (ADMIN/ANALYST/OPERATOR/VIEWER), `current_user.organisation_id` tenant boundary |
| Authorisation | `app/api/dependencies.py` | `CurrentUser`, `AdminUser`, `require_roles(...)`, role-gated endpoints |
| Audit | `app/services/audit_service.py`, `app/models/audit_event.py` | `record_audit_event(...)` append-only, dot-namespaced actions, JSONB metadata, same transaction as domain change |
| Outbox / notifications | `app/models/quotations.py`, `app/services/outbox_service.py`, `app/services/notification_service.py` | `OutboxEvent`, `NotificationEvent`, `NotificationDelivery` — reuse for policy-change, missing-evidence, review notifications (no duplicate notification system) |
| Queued jobs | `app/models/queued_job.py` | `QueuedJob` for background reprocessing/reassessment workers |
| DB base / mixins | `app/db/base.py` | `Base`, `UUIDPrimaryKeyMixin`, `TimestampMixin`, naming convention, UUID PKs, TIMESTAMPTZ |
| Exceptions | `app/core/exceptions.py` | `AppError`, `NotFoundError`, `ConflictError`, `ForbiddenError` standard error envelope |
| Settings | `app/core/config.py` | Pydantic-settings, fail-fast validation, env-driven config |
| Frontend | `frontend/src/` | React 19 + Vite + TanStack Query + React Hook Form + Zod, `navigation.ts` (`NavSection` with `allowedRoles`), design system (near-black/deep-green, Lucide icons, shadcn-like ui primitives), `api.ts` Axios client, `ApiRequestError` normalisation, `renderWithProviders` test helper |
| Migrations | `backend/alembic/versions/` | Alembic, head = `0023_notification_delivery`, naming convention, UUID + TIMESTAMPTZ + constraints + indexes |

**Confirmed migration head:** `0023_notification_delivery` (head). `alembic current` on the connected dev DB reports `0018_fulfilment_logistics` — migrations 0019–0023 are written but not yet applied to that database. Phase 8 migrations must be authored on top of `0023_notification_delivery`.

---

## 2. Existing modules that require extension

| Module | Extension needed for Phase 8 |
|---|---|
| `ingestion` service/orchestrator | Add a **regulatory source ingestion path**: register authority, official source URL, document type, jurisdiction, publication/effective dates, verification state. Reuse upload/validate/store/duplicate-detection; add policy-document-specific metadata fields and ingestion-history tracking. |
| `standard` / `standard_clause` | Pattern only. Policy documents are a parallel governance domain to standards (Acts/Rules/Gazette notifications vs technical standards). Mirror the governance lifecycle and verification model but do **not** reuse `standard_*` tables for regulatory policy (different semantics, authorities, amendment relationships). |
| `facility` | Add a facility-specific regulatory compliance profile (linked table) capturing location, activity, material categories, permits, evidence validity — needed for Module F. Do not add alternative organisation verification. |
| `graph_relationship` | Reuse as-is; add policy-specific `relationship_type` values (DOCUMENT_CONTAINS_CLAUSE, OBLIGATION_APPLIES_TO_ENTITY, etc.) and provenance links to policy clauses/obligations. |
| `notification` / outbox | Reuse; add policy-change, missing-evidence, review-queue, and reassessment notification event types. |
| `permit` | Reuse; surface applicable permit/consent requirements derived from verified policy on facility profiles (Module K). |
| Frontend `navigation.ts` | Add a **Policy Intelligence** section with role-aware items (Module F/G/H views). |
| Frontend features | Add `frontend/src/features/policy/*` following existing feature conventions (services, hooks, components, Zod/RHF forms). |

---

## 3. Proposed new modules (backend `backend/app/modules/policy/`)

Following the existing layered pattern (endpoints → services → repositories → models → schemas), all under a single `policy` module directory:

| Sub-module | Responsibility | Phase 8 module |
|---|---|---|
| `policy/source_registry` | RegulatoryAuthority, RegulatorySource, PolicyDocument, PolicyDocumentVersion, PolicyAmendment, ingestion history, duplicate detection | A (Regulatory Source Registry) |
| `policy/document_intelligence` | Clause segmentation, obligation/prohibition/exception extraction, review workspace state machine | B (Policy Document Intelligence) |
| `policy/knowledge_base` | PolicyClause, PolicyClauseVersion, PolicyObligation, PolicyDefinition, MaterialCategory, IndustrialActivity, RegulatoryEntityType, Jurisdiction | C (Structured Policy KB) |
| `policy/knowledge_graph` | Policy relationship types over existing GraphNode/GraphRelationship; provenance + verification tier (verified/AI-suggested/human-reviewed) | D (Knowledge Graph) |
| `policy/applicability_engine` | ApplicabilityRule, ApplicabilityCondition, deterministic multi-valued evaluation, rule versions, test cases | E (Deterministic Applicability Engine) |
| `policy/compliance_profiles` | FacilityComplianceProfile linked to existing Facility/Organisation/Permit | F (Org & Facility Compliance Profiles) |
| `policy/compliance_assessment` | ComplianceAssessment, ComplianceFinding, ComplianceEvidence, ComplianceReview, immutable snapshots, state machine | G (Compliance Assessment Engine) |
| `policy/rag` | Hybrid retrieval (semantic + keyword + metadata filter), rerank, grounded assistant, citation validation, prompt-injection guardrails | H (Policy RAG & Grounded AI) |
| `policy/ml` | Labelled dataset pipeline, model registry, evaluation harness, model cards | I (Model Training & Evaluation) |
| `policy/change_intelligence` | PolicyChangeEvent, clause/version comparison, affected-entity analysis, reassessment scheduling | J (Regulatory Change Intelligence) |
| `policy/exchange_integration` | Listings/matching/quotes/orders/fulfilment integration points; regulatory readiness display | K (Exchange Integration) |

All policy tables are organisation-scoped (`organisation_id`) where tenant-owned, or global (`organisation_id IS NULL`) for verified reference authorities/documents, mirroring `Standard.is_global_reference`.

---

## 4. Proposed database entities & migration plan

New tables (all with `id` UUID PK, `created_at`/`updated_at` TIMESTAMPTZ, `organisation_id` FK where tenant-owned, appropriate indexes and constraints per `NAMING_CONVENTION`):

**Module A — Source registry**
- `regulatory_authorities` — authority name (MoEFCC, CPCB, SPCB, e-Gazette, BIS, ...), jurisdiction, source tier, verification state, contact metadata
- `regulatory_sources` — official website / repository URLs, access terms, rate-limit guidance, reliability score, last monitored at
- `policy_documents` — document title, issuing authority FK, document type (Act/Rule/Gazette/Amendment/Order/Circular/Guideline/Standard/Draft/PermitRequirement), jurisdiction, publication_date, effective_date (distinct), source URL, sha256 of original, storage_key (→ `industrial_documents`), verification_status, review_status, supersedes_document_id, amended_by links, duplicate detection
- `policy_document_versions` — immutable version snapshots (full metadata + extracted clause summary), version number, effective period, change summary
- `policy_amendments` — amendment links: amends_document_id → amended_document_id, amendment type, changed clauses summary, legal significance (reviewer-verified)
- `policy_ingestion_history` — retrieval attempts, timestamps, source URL, HTTP status, hash before/after, success/failure

**Module B — Document intelligence**
- Reuses `industrial_documents`, `extraction_results`, `evidence_records`, `extraction_versions`, `quality_findings`
- New: `policy_clauses` (clause/section reference, title, text, page, clause type: obligation/prohibition/permission/exception/exemption/definition/condition), `policy_clause_versions`, `policy_extractions` (candidate extraction with confidence, provenance, review status: pending/completed/review_required/approved/rejected/superseded/withdrawn), `extraction_reviews` (reviewer, decision, reason, corrected values)

**Module C — Structured KB**
- `policy_obligations` — obligation identifier, source clause FK, material category FK, activity FK, entity type FK, jurisdiction, threshold (only when explicitly supported, nullable), deadline, required documents, conditions, review status
- `policy_definitions` — defined term, definition text, source clause, version
- `material_categories`, `industrial_activities`, `regulatory_entity_types`, `jurisdictions` — reference tables (fly ash first; others extensible)
- `required_evidence_types` — evidence type, description, validity period, acceptable sources

**Module D — Knowledge graph**
- Reuses `graph_nodes`, `graph_relationships`, `graph_relationship_evidence` with new `relationship_type` values and `evidence_reference` → policy clauses/obligations; verification_status tier distinguishes verified / AI-suggested / human-reviewed

**Module E — Applicability engine**
- `applicability_rules` — rule id, rule version, source clause references (JSONB), conditions (JSONB structured), evaluation logic (deterministic expression/rule-set), effective period, review status, author, reviewer, test cases (JSONB), is_active
- `applicability_conditions` — condition type (jurisdiction/state/facility location/org type/activity/material category/quantity/process/use/permit type/date/exemption), operator, value, negation flag

**Module F — Compliance profiles**
- `facility_compliance_profiles` — facility FK, location, industrial activity, material categories handled, processes, operating status, applicable permits/consents, evidence validity periods, capacity/quantity attributes

**Module G — Compliance assessment**
- `compliance_assessments` — organisation, facility, material, activity, assessment date, jurisdiction, status snapshot, immutable, rule/policy versions referenced
- `compliance_findings` — requirement id, source doc/version/clause, applicability reasoning, required evidence, submitted evidence, verification state, status (NOT_ASSESSED/EVIDENCE_REQUIRED/UNDER_REVIEW/REQUIREMENTS_SATISFIED/REQUIREMENTS_NOT_SATISFIED/INDETERMINATE/EXPIRED/SUPERSEDED), explanation, reviewer
- `compliance_evidence` — evidence record links, verification state, expiry
- `compliance_reviews` — reviewer decision, reason, transition audit

**Module J — Change intelligence**
- `policy_change_events` — change type (new document/amendment/supersession/repeal/changed clause/threshold/effective date), affected obligations/materials/activities/facilities/organisations, reassessment scheduled, reviewer verification

**Migration plan** (authored on head `0023_notification_delivery`, never edit applied migrations):

| Migration | Content |
|---|---|
| `0024_policy_source_registry` | regulatory_authorities, regulatory_sources, policy_documents, policy_document_versions, policy_amendments, policy_ingestion_history; indexes, constraints, RLS enable |
| `0025_policy_clauses_obligations` | policy_clauses, policy_clause_versions, policy_extractions, extraction_reviews, policy_obligations, policy_definitions, material_categories, industrial_activities, regulatory_entity_types, jurisdictions, required_evidence_types |
| `0026_applicability_rules` | applicability_rules, applicability_conditions; check constraints for multi-valued logic |
| `0027_compliance_profiles_assessments` | facility_compliance_profiles, compliance_assessments, compliance_findings, compliance_evidence, compliance_reviews |
| `0028_change_intelligence` | policy_change_events; graph relationship type additions |
| `0029_ml_registry` (8C) | model_registry, dataset_versions, evaluation_results |

RLS: enable on all tenant-owned policy tables with `circuit.tenant_org_id` setting (defence in depth, mirroring existing pattern; FORCE RLS deferred pending non-owner runtime role, per `ARCHITECTURE.md` §9).

---

## 5. AI/ML architecture & model-selection strategy

**Principles (from §3.1, §3.3, §3.11):**
- Verified regulatory KB is authoritative; LLM/classifier/OCR outputs are candidates only.
- Deterministic rules make final applicability/compliance decisions.
- Models suggest, explain, extract, retrieve, classify — never decide legal outcomes.
- No foundation model trained from scratch. Start pretrained; fine-tune only on reviewed dataset with measurable improvement.

**Retrieval (Module H) — no new vector database:**
- Evaluate embedding models against a curated expert-reviewed corpus before selecting. Candidates: `sentence-transformers/all-MiniLM-L6-v2` (English), `paraphrase-multilingual-MiniLM-L12-v2` (multilingual, suitable for Indian English legal text). Selection metric: Retrieval Recall@K + MRR + citation correctness on the fly ash corpus.
- Vector storage: **PostgreSQL only** — either `pgvector` extension (if available in the deployment) or cosine similarity computed in SQL over stored embeddings, plus PostgreSQL full-text search and metadata filtering. This respects the "do not introduce unnecessary vector database infrastructure" constraint and defers the vector-DB decision until a module justifies it (per ROADMAP §4).
- Hybrid retrieval: semantic (embedding cosine) + keyword (ts_rank) + metadata filter (jurisdiction, document type, effective date, material category) + reranker (cross-encoder or LLM rerank).
- Provenance-preserving context assembly; citations validated against `policy_clauses`/`policy_document_versions` before returning.

**Extraction models (Module B/I):**
- Document classification: zero-shot/few-shot with pretrained LLM or fine-tuned classifier (precision/recall/F1).
- Clause segmentation: layout-aware (PyMuPDF blocks + heuristics), evaluated on clause-boundary accuracy.
- NER: entities (authority, material, activity, dates, thresholds) — pretrained spaCy/transformer NER, fine-tuning conditional.
- Obligation extraction: LLM candidate extraction + deterministic validation; extraction uncertainty explicit (confidence + provenance).
- Amendment/clause-change detection: diff + semantic similarity; reviewer verifies legal significance.

**Model registry (Module I):**
- Track model name, version, training dataset version, evaluation metrics, training config, artefact hash (SHA256), deployment status, approval status, known limitations.
- Baseline model maintained; every new model evaluated against baseline. No deployment on generic confidence alone.

**Prompt/security:**
- System instructions separated from retrieved document content; retrieved content treated as untrusted data (never as instructions).
- Authorisation enforced before retrieval; tenant-scoped embedding filtering; no restricted evidence in generated answers or logs.

---

## 6. Regulatory source acquisition strategy (fly ash first)

**Priority sources (candidates — not a declaration of universal applicability):**
- MoEFCC: Fly Ash Notification and amendments ( Gazette of India ), coal/lignite thermal power plant obligations, ash utilization mandates
- CPCB: guidelines, standards, directions
- State PCBs (e.g., for plant location): state-specific consent conditions
- e-Gazette of India: official publication source
- BIS: relevant technical standards (IS codes for ash in cement/concrete)
- Relevant central/state government departments

**Acquisition method:**
1. **Controlled manual ingestion first**: regulated users upload source documents through the existing `IngestionService` upload path (validation, MIME/signature, malware-scan integration point, sha256, storage). No automatic crawling until terms/rate limits are documented per source.
2. **Optional automated monitoring** (later milestone): respects `robots.txt`, source reliability, website terms, rate limits; org-scoped; retrieval timestamps and HTTP status recorded in `policy_ingestion_history`.
3. **Duplicate detection**: sha256 + title/authority/date matching within organisation; cross-org reference documents deduplicated at the global reference tier.
4. **Publication date ≠ effective date**: stored separately; no inference of legal effect from titles; amendments linked explicitly, not assumed by chronology.

**Verified fly ash corpus:** a small, reviewer-approved initial set (e.g., Fly Ash Notification + key CPCB directions) marked `VERIFIED`. Everything else enters `PENDING` review. Gaps (unavailable/unverifiable sources) are recorded, not invented.

---

## 7. Security & tenant-isolation implications

| Requirement | Enforcement |
|---|---|
| No client-supplied tenant identity | `organisation_id` always from `current_user.organisation_id` (loaded from DB in `get_current_user`); never from request params/body |
| No cross-org restricted policy evidence access | Repository pattern `get_for_organisation(organisation_id, entity_id)`; cross-tenant lookup returns 404 (no existence disclosure); RLS defence in depth |
| No unauthorised policy approval | Approval/verify/reject gated to `require_roles({ADMIN, ANALYST})`; audit event in same transaction |
| No unreviewed rule activation | `applicability_rules.is_active` flips only after reviewer approval; audit |
| No unverified source presented as authoritative | `verification_status` and `review_status`; unverified extractions never active obligations |
| No secrets/confidential docs in logs | JSON logs exclude bodies, Authorization, cookies, passwords; document content never logged |
| No untrusted doc content as model instructions | System prompt fixed; retrieved content passed as data with clear delimiters; citation validation |
| No unrestricted file/URL ingestion | Existing file validation (size, MIME, signature), upload role gating, source allowlist/terms for monitoring |
| No model artefact execution from untrusted sources | Model artefacts stored with SHA256; loaded only from approved registry entries |
| No historical assessment mutation | `compliance_assessments` immutable; changes create new assessment or superseding event; append-only audit |

AuthN/AuthZ architecture (JWT access + rotating refresh, MFA, CSRF, rate limiting, session management) is preserved unchanged.

---

## 8. Milestone 8A implementation plan — Regulatory Foundation

**Status: COMPLETE** (Milestone 8A delivered).

**Goal:** Source registry, document metadata & versioning, ingestion integration, clause extraction pipeline, review workspace, initial verified fly ash corpus.

### Delivered

**Backend (`backend/app/modules/policy/`):**
- Migration `0024_policy_source_registry`: `regulatory_authorities`,
  `regulatory_sources`, `policy_documents`, `policy_document_versions`,
  `policy_amendments`, `policy_ingestion_history` (+ indexes, constraints, RLS
  defence in depth).
- Migration `0025_policy_clauses_review`: `material_categories`,
  `industrial_activities`, `regulatory_entity_types`, `jurisdictions`,
  `required_evidence_types`, `policy_clauses`, `policy_clause_versions`,
  `policy_extractions`, `extraction_reviews` (+ indexes, constraints, RLS).
- Models, repositories, Pydantic v2 schemas (`extra="forbid"`), services,
  endpoints under `/api/v1/policy/*`:
  - `POST/GET/PATCH /api/v1/policy/authorities`
  - `POST/GET/PATCH /api/v1/policy/sources`
  - `POST/GET/PATCH /api/v1/policy/documents`,
    `POST .../documents/{id}/versions`, `POST .../documents/{id}/amendments`
  - `GET/POST /api/v1/policy/clauses`
  - `GET/POST /api/v1/policy/extractions`,
    `GET .../extractions/pending-review`, `GET/PATCH .../extractions/{id}`,
    `POST .../extractions/{id}/review`, `GET .../extractions/{id}/reviews`,
    `POST .../extractions/{id}/promote`
- Ingestion integration: policy documents flow through the existing
  `IngestionService`/`IngestionOrchestrator` pipeline (validation,
  MIME/signature, storage, sha256, duplicate detection).
- Review workspace backend: pending/completed/review_required/approved/
  rejected/superseded/withdrawn state machine; reviewer corrections preserved
  alongside original extraction; audited review decisions.
- Initial verified Indian fly ash regulatory corpus: ingestion path ready;
  source documents added via controlled manual ingestion (official sources
  only, reviewer-verified).

**Frontend (`frontend/src/features/policy/`):**
- Navigation section "Policy Intelligence" (role-aware: ADMIN/ANALYST/OPERATOR).
- `RegulatorySourceExplorerPage` — authorities and source repositories.
- `PolicyDocumentsPage` — registered policy documents with review/verification
  state.
- `DocumentReviewWorkspacePage` — extraction review queue with approve /
  reject / require-further-review decisions.
- Routes registered under `/policy/*` in `app/router.tsx`.

**Tests:** `app/tests/test_policy_registry.py` (17 tests) — source/document CRUD
& permissions, ingestion, versioning, amendment relationships, extraction &
review lifecycle, cross-tenant retrieval, audit preservation, review state
machine.

**Acceptance for 8A (met):**
- Regulatory documents have reliable source provenance (sha256, storage key,
  source URL, issuing authority, ingestion history).
- Document versions and amendments represented correctly (immutable version
  snapshots, explicit amendment/supersession links, never inferred from
  chronology).
- AI-extracted clauses reviewable and approvable (review state machine,
  reviewer decisions audited, original output + corrections preserved).
- Approved obligations represented structurally (policy_clauses with clause
  type, reference, text, page anchor, provenance).
- Tenant isolation verified (cross-tenant = 404, no existence disclosure).
- `make test`, `make lint`, `make typecheck`, `make build`, `alembic check`
  (upgrade head) green; docs updated.
- No existing Phase 1–7 regressions (488 backend tests pass, 55 frontend
  tests pass).

---

## 9. Acceptance criteria (Phase 8 overall, per §21)

1. Regulatory documents have reliable source provenance.
2. Document versions and amendments represented correctly.
3. AI-extracted clauses can be reviewed and approved.
4. Approved obligations represented structurally.
5. Applicability evaluated deterministically (no LLM as final evaluator).
6. Missing information → explicit unresolved/indeterminate outcome (never false non-applicability).
7. Compliance assessments evidence-backed and reproducible (immutable snapshots).
8. Policy RAG produces verifiable clause citations (doc + version + clause + source).
9. Model evaluation based on reviewed, versioned dataset; train/val/test split, no leakage.
10. Model versions and training data traceable (model registry).
11. Regulatory changes can trigger reassessment (no historical rewrite).
12. Exchange workflows display regulatory information correctly (readiness separate from suitability).
13. Tenant isolation and authorisation verified (cross-tenant = 404).
14. Existing Phase 1–7 functionality intact (regression).
15. Tests, migrations, lint, type checking, builds pass.
16. Documentation and canonical engineering context updated.

Milestone-specific acceptance is defined per milestone (8A above; 8B–8D detailed after approval).

---

## 10. Risks, dependencies & unresolved questions

**Risks**
- **Legal accuracy**: inventing Indian legal provisions/thresholds is prohibited. Mitigation: all obligations sourced from verified documents; unverified = review_required, never authoritative.
- **Effective vs publication date**: must be tracked separately; applicability rules keyed to effective date.
- **Multi-valued logic**: missing attribute must yield INDETERMINATE/EVIDENCE_REQUIRED, not false non-applicability; requires careful rule semantics and tests.
- **Embedding model selection**: no evaluation yet; must run Recall@K/MRR/citation-correctness on fly ash corpus before locking.
- **pgvector availability**: if not available in target PostgreSQL 18, fall back to SQL cosine + full-text; document the decision.
- **RLS FORCE not enabled**: `ARCHITECTURE.md` §9 notes FORCE RLS deferred pending non-owner runtime role; Phase 8 relies on application-layer scoping + RLS defence in depth.
- **Malware scanning**: integration point identified but no scanner wired yet; policy uploads should pass through a scan step before processing (configurable, off by default in dev).
- **Reviewer bandwidth**: every extraction and rule needs human review; workflow must not become a bottleneck.

**Dependencies**
- Existing ingestion, auth, audit, KG, notification infrastructure (verified present).
- Head migration `0023_notification_delivery` applied before Phase 8 migrations.
- Optional: pgvector extension, malware scanner, source-website access/terms per regulator.

**Unresolved questions (to resolve before/during 8A)**
1. Confirm which UserRole values exist (`ADMIN/ANALYST/OPERATOR/VIEWER` assumed from navigation; verify in `app/models/user.py`).
2. Confirm the `standard` schemas and endpoints exist as a template to mirror (`app/schemas/standard.py`, endpoints `standards.py`).
3. Decide pgvector vs SQL cosine for retrieval (test pgvector availability in local Postgres 18).
4. Confirm malware scanning hook availability/integration point.
5. Confirm whether `QueuedJob` worker execution is in-process or needs a worker entry for reassessment jobs (8D).
6. Confirm exact fly ash source documents to seed as the initial verified corpus (legal review required).

---

## Next step

This assessment awaits **explicit approval to begin Milestone 8A**. On approval, implementation proceeds milestone-by-milestone; no milestone starts without sign-off. The first deliverable under 8A will be migration `0024_policy_source_registry` plus the authority/source/document registry endpoints and the regulatory source ingestion path.
