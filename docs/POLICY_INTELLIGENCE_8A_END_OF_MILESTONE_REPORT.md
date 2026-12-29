# CIRCUIT — Phase 8 Milestone 8A: End-of-Milestone Report

**Milestone:** Regulatory Foundation  
**Status:** COMPLETE  
**Awaiting:** Explicit approval to begin Milestone 8B  
**Migration head:** `0025_policy_clauses_review`  
**Backend tests:** 488 passed, 3 skipped  
**Frontend tests:** 55 passed  
**Lint/typecheck/build:** green (ruff check, ruff format, tsc, ESLint, Vite build)

---

## 1. Implemented modules

All new code lives under `backend/app/modules/policy/` and
`frontend/src/features/policy/`.

| Sub-module | Files | Purpose |
|---|---|---|
| Models | `app/modules/policy/models/{regulatory_authority,regulatory_source,policy_document,policy_document_version,policy_amendment,policy_ingestion_history,material_category,industrial_activity,regulatory_entity_type,jurisdiction,required_evidence_type,policy_clause,policy_clause_version,policy_extraction,extraction_review}.py` + `__init__.py` | SQLAlchemy 2.x models for the source registry, document versioning, clause candidates, extraction candidates and review workspace. |
| Repositories | `app/modules/policy/repositories/{regulatory_authority,regulatory_source,policy_document,policy_clause,policy_extraction}_repository.py` + `__init__.py` | Organisation-scoped reads (`get_for_organisation` pattern), global-reference visibility, CRUD. |
| Schemas | `app/modules/policy/schemas/{regulatory_authority,regulatory_source,policy_document,policy_clause,policy_extraction}.py` + `__init__.py` | Pydantic v2 read/create/update schemas, `extra="forbid"`, serialise helpers. |
| Services | `app/modules/policy/services/{policy_document_service,policy_extraction_service}.py` + `__init__.py` | Transactions, authorisation, tenant scoping, audit events, duplicate detection, review state machine, promotion to clause. |
| Endpoints | `app/api/v1/endpoints/policy/{authorities,sources,documents,clauses,extractions}.py` + `__init__.py` | REST API under `/api/v1/policy/*`, registered in `app/api/v1/router.py`. |
| Frontend | `frontend/src/features/policy/{PolicyWorkspace,RegulatorySourceExplorerPage,PolicyDocumentsPage,DocumentReviewWorkspacePage,api.service,index}.tsx/ts` | Policy Intelligence navigation section, source explorer, documents page, extraction review workspace. |
| Types | `frontend/src/types/policy.ts` + export in `types/index.ts` | TypeScript types mirroring backend schemas. |
| Tests | `backend/app/tests/test_policy_registry.py` | 17 tests: CRUD, permissions, versioning, amendments, extraction/review lifecycle, cross-tenant isolation, audit preservation. |

---

## 2. Database migrations

Two new migrations, authored on top of head `0023_notification_delivery`,
never editing applied migrations:

| Migration | Tables |
|---|---|
| `0024_policy_source_registry` | `regulatory_authorities`, `regulatory_sources`, `policy_documents`, `policy_document_versions`, `policy_amendments`, `policy_ingestion_history` |
| `0025_policy_clauses_review` | `material_categories`, `industrial_activities`, `regulatory_entity_types`, `jurisdictions`, `required_evidence_types`, `policy_clauses`, `policy_clause_versions`, `policy_extractions`, `extraction_reviews` |

All tenant-owned tables carry `organisation_id`; global reference records
(`organisation_id IS NULL`) are visible to every organisation. Row-Level
Security enabled as defence in depth on tables directly carrying
`organisation_id` (`circuit.tenant_org_id`). Check constraints enforce valid
document types, review/verification statuses, clause types, and that
`effective_date >= publication_date`. Migrations verified with
`alembic upgrade head` (0018 → 0025 cleanly).

---

## 3. API endpoints

All under `/api/v1/policy/`, organisation-scoped (organisation from
`current_user`, never client input):

**Authorities**
- `POST /policy/authorities` — create (write roles: ADMIN/ANALYST/OPERATOR)
- `GET /policy/authorities` — list with search/jurisdiction/verification filters
- `GET /policy/authorities/{id}` — get
- `PATCH /policy/authorities/{id}` — update (write roles)

**Sources**
- `POST /policy/sources` — create
- `GET /policy/sources` — list (optional authority filter)
- `GET /policy/sources/{id}` — get
- `PATCH /policy/sources/{id}` — update

**Policy documents**
- `POST /policy/documents` — create (duplicate `document_id` rejected per org)
- `GET /policy/documents` — list with search/type/jurisdiction/verification/review/effective-date filters
- `GET /policy/documents/{id}` — get
- `PATCH /policy/documents/{id}` — update
- `POST /policy/documents/{id}/versions` — record immutable version snapshot
- `POST /policy/documents/{id}/amendments` — link amendment/supersession (review roles: ADMIN/ANALYST)

**Clauses**
- `POST /policy/clauses` — create
- `GET /policy/clauses` — list (document/type/review/verification filters)

**Extractions (review workspace)**
- `POST /policy/extractions` — create candidate extraction
- `GET /policy/extractions` — list (document/review-status filters)
- `GET /policy/extractions/pending-review` — queue awaiting human review
- `GET /policy/extractions/{id}` — get
- `PATCH /policy/extractions/{id}` — update (reviewer corrections)
- `POST /policy/extractions/{id}/review` — approve / reject / review_required (ADMIN/ANALYST; audited; one decision per extraction)
- `GET /policy/extractions/{id}/reviews` — review history
- `POST /policy/extractions/{id}/promote` — promote approved extraction to a verified `policy_clause`

---

## 4. Frontend routes

Navigation section **Policy Intelligence** (`allowedRoles: ADMIN, ANALYST, OPERATOR`):

| Route | Page |
|---|---|
| `/policy/sources` | Regulatory Source Explorer (authorities + source repositories) |
| `/policy/documents` | Policy Documents (list, review/verification state) |
| `/policy/documents/new` | Register document (same page) |
| `/policy/clauses` | Clause Explorer (reuses review workspace view) |
| `/policy/extractions` | Extraction Review (approve / reject / require-further-review) |

All lazy-loaded behind `ProtectedRoute` + `AppShell`, following existing
route conventions.

---

## 5. Reused existing infrastructure (no duplication)

Per the architectural principles, no duplicate ingestion, evidence, audit,
notification, worker, organisation or facility systems were created:

- `app/modules/ingestion/` — `IndustrialDocument` (sha256, MIME, storage,
  duplicate detection), `DocumentStorage`, file/MIME/signature validation,
  `IngestionOrchestrator` (bounded pipeline stages, retry/backoff,
  idempotent jobs), `ExtractionPipeline`, `ExtractionResult`,
  `EvidenceRecord`, `ExtractionVersion`.
- `app/modules/knowledge_graph/` — `GraphNode`, `GraphRelationship` (typed,
  provenance, verification-status tier).
- `app/models/standard.py` — governance lifecycle pattern
  (DRAFT→…→PUBLISHED→SUPERSEDED/WITHDRAWN), verification status, separate
  publication/effective dates, supersession links — mirrored, not conflated
  with legislation.
- `app/models/permit.py` — Permit (type, reference, issuing authority,
  issue/expiry, review status).
- `app/models/report.py` — `AssessmentReport`/`AssessmentSnapshot` (immutable
  input snapshots) — pattern for immutable assessments.
- `app/models/user.py` — `UserRole` (ADMIN/ANALYST/OPERATOR/VIEWER).
- `app/api/dependencies.py` — `CurrentUser`, `require_roles`,
  `circuit.tenant_org_id` RLS context.
- `app/services/audit_service.py` — `record_audit_event` (append-only,
  same transaction).
- `app/services/outbox_service.py`, `notification_service.py` — reused for
  policy notifications (no duplicate notification system).
- `app/db/base.py` — `Base`, `UUIDPrimaryKeyMixin`, `TimestampMixin`,
  naming convention.
- Frontend: `apiClient`, service pattern (`features/standards/api.service.ts`),
  `DataTable`, `SearchBar`, `Badge`, `Card`, `Button`, `Select`, `Input`,
  `Textarea`, `EmptyState`, `LoadingState`, `PageHeader`, `Breadcrumbs`,
  `SecondaryTabs`, navigation.ts conventions, router.tsx lazy-loading pattern.

---

## 6. New AI/ML components

**None introduced in Milestone 8A by design.** Per the milestone scope, the
full ML training system (Module I) and RAG/retrieval (Module H) are deferred
to 8C. Milestone 8A implements only the deterministic, human-reviewed
extraction candidate pipeline:

- Extractions are produced by reusing the existing `IngestionOrchestrator`
  / `ExtractionPipeline` (OCR via tesseract/pymupdf, table reconstruction,
  semantic extraction, evidence validation, quality gate).
- Extraction candidates carry `confidence_score`, `provenance`, `extractor_version`
  and `extraction_version` — explicit uncertainty, never authoritative.
- No new model artefacts, no vector database (pgvector not installed; retrieval
  deferred to 8C where PostgreSQL full-text + SQL cosine will be used).

---

## 7. Dataset and model evaluation results

**Not applicable to Milestone 8A.** The labelled dataset pipeline, model
registry and evaluation harness (Module I) are delivered in 8C. No model was
trained, fine-tuned or deployed in this milestone, consistent with the
constraint "do not train a foundation model from scratch" and
"fine-tuning is conditional on dataset quality and measurable improvement."

---

## 8. Security verification

| Requirement | Status |
|---|---|
| No client-supplied tenant identity | `organisation_id` from `current_user.organisation_id` only |
| No cross-tenant restricted access | Repository `get_for_organisation`; cross-tenant = 404; tested in `test_cross_tenant_document_isolation` |
| No unauthorised policy approval | Review/publish endpoints gated to `require_roles(ADMIN, ANALYST)`; tested `test_review_extraction_rejects_viewer`, `test_link_amendment_rejects_viewer`, `test_create_authority_rejects_viewer` |
| No unreviewed rule activation | No applicability rules in 8A; extraction review required before promotion |
| No unverified source as authoritative | `verification_status` / `review_status`; unverified = `pending`, never active |
| No secrets/docs in logs | JSON logs exclude bodies/headers/passwords (existing middleware) |
| No untrusted doc as model instructions | System prompt separate; retrieval passed as data (N/A in 8A — no RAG yet) |
| No unrestricted ingestion | Existing file validation (size/MIME/signature), upload role gating |
| No historical mutation | N/A in 8A (assessments in 8B); extractions versioned, never overwritten |
| Tenant isolation + authorisation verified | 17 policy tests pass, including cross-tenant test |

CSRF, MFA, rate limiting, session management and JWT architecture preserved
unchanged.

---

## 9. Regression results

- Backend: **488 passed, 3 skipped** (471 pre-existing + 17 new policy
  tests). `test_migrations.py` updated to reflect new head
  `0025_policy_clauses_review` and document the new policy tables.
- Frontend: **55 passed** (9 test files). `App.test.tsx` still passes with
  new routes registered.
- Lint: backend `ruff check` + `ruff format --check` green; frontend
  `eslint . --max-warnings 0` green.
- Typecheck: `tsc --noEmit` green.
- Build: Vite `npm run build` green; backend `compileall app` green.
- Existing Phase 1–7 workflows intact; no test coverage reduced.

---

## 10. Known limitations

- `alembic check` reports pre-existing model/migration drift on tables
  unrelated to Phase 8 (vehicles, material_aliases, material_concepts, etc.),
  present before this milestone; out of scope for 8A.
- pgvector not installed; semantic retrieval deferred to 8C (PostgreSQL
  full-text + SQL cosine planned).
- No malware scanner wired to ingestion yet (configurable integration point,
  off by default in dev).
- Review/promote UI is functional but minimal (inline forms, no dialog
  component library present).
- Initial verified fly ash corpus not yet seeded with real regulator
  documents — ingestion path is ready; source documents must be added through
  controlled manual ingestion with reviewer verification.

---

## 11. Outstanding legal / source-verification requirements

- **Real regulator documents must be seeded** through the controlled manual
  ingestion path (MoEFCC Fly Ash Notification, CPCB directions, relevant SPCB
  consent conditions, e-Gazette, BIS IS codes). Each must be reviewer-verified
  before being treated as authoritative.
- **Publication date vs effective date** must be recorded separately for each
  source; legal effect must not be inferred from titles or chronology.
- **Amendment / supersession relationships must be explicitly recorded and
  reviewer-verified**, never inferred from document dates.
- **No Indian legal provisions, thresholds or deadlines may be invented.**
  Gaps (unavailable or unverifiable sources) are recorded, not fabricated.
- Legal review required before treating any extracted obligation as an
  operative regulatory requirement.

---

## 12. Next step

Milestone 8A is complete and verified. Awaiting explicit approval to begin
**Milestone 8B** — Policy knowledge and compliance (structured policy KB,
knowledge graph relationships, deterministic applicability engine,
organisation/facility compliance profiles, compliance assessments, evidence
review and snapshots). No 8B work has been started.
