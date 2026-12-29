# CIRCUIT — Phase 8 Milestone 8B: Deterministic Policy Intelligence Engine

**Milestone:** Deterministic Policy Intelligence Engine  
**Status:** COMPLETE  
**Migration head:** `0028_compliance_profiles`  
**Backend tests:** 512 passed, 3 skipped (including 24 new 8B tests)  
**Frontend tests:** 55 passed  
**Lint/typecheck/build:** green (ruff check, ruff format, tsc, ESLint, Vite build)

---

## 1. Overview

Milestone 8B converts approved and verified regulatory clauses from 8A into
structured obligations, applicability rules, compliance profiles and
deterministic compliance assessments. This creates the decision-making
foundation for Policy Intelligence.

AI-generated suggestions cannot become authoritative without human approval.
Missing information never silently produces a compliance pass.

---

## 2. New database tables

| Migration | Tables |
|-----------|--------|
| `0026_policy_obligations` | `policy_obligations`, `policy_obligation_versions`, `policy_obligation_reviews` |
| `0027_applicability_rules` | `applicability_rules`, `applicability_conditions`, `applicability_rule_versions`, `applicability_rule_reviews` |
| `0028_compliance_profiles` | `organisation_compliance_profiles`, `facility_compliance_profiles`, `compliance_assessments`, `compliance_findings`, `compliance_evidence`, `compliance_reviews` |

All tenant-owned tables carry `organisation_id`; global reference records
(`organisation_id IS NULL`) are visible to every organisation. Row-Level
Security enabled as defence in depth on tables directly carrying
`organisation_id`.

---

## 3. New backend modules

### `app/modules/policy/models/`

- **PolicyObligation** — structured regulatory obligation with full provenance
  (source clause, document, version, authority), applicability dimensions
  (organisation type, facility type, activity, material, application,
  jurisdiction), required evidence types, effective/expiry dates, supersession
  link, severity, verification and approval state, version.
- **PolicyObligationVersion** — immutable obligation version snapshot.
- **PolicyObligationReview** — audited reviewer decision on an obligation.
- **ApplicabilityRule** — versioned deterministic rule governing whether an
  obligation applies.
- **ApplicabilityCondition** — individual condition within a rule (type,
  operator, value, negation, required flag, group logic).
- **ApplicabilityRuleVersion** — immutable rule version snapshot.
- **ApplicabilityRuleReview** — audited reviewer decision on a rule.
- **OrganisationComplianceProfile** — organisation-level compliance profile.
- **FacilityComplianceProfile** — facility-level compliance profile (separate
  from organisation-level).
- **ComplianceAssessment** — immutable compliance assessment snapshot.
- **ComplianceFinding** — per-obligation finding within an assessment.
- **ComplianceEvidence** — evidence link per finding (uploaded/reviewed/verified/expired/rejected).
- **ComplianceReview** — audited reviewer decision on an assessment.

### `app/modules/policy/applicability_engine/`

Deterministic three-valued logic (TRUE / FALSE / INDETERMINATE) applicability
engine. Evaluates condition groups (AND within group, OR across groups per
rule_logic). Missing required inputs yield INDETERMINATE — never false
non-applicability. No LLM is involved in authoritative applicability decisions.

### `app/modules/policy/services/`

- **PolicyObligationService** — obligation CRUD, lifecycle state machine
  (DRAFT → EXTRACTION_PENDING → UNDER_REVIEW → APPROVED → ACTIVE →
  SUPERSEDED / WITHDRAWN / EXPIRED / REJECTED), version snapshots, reviews.
- **ApplicabilityRuleService** — rule CRUD, conditions, reviews, evaluation.
- **ComplianceProfileService** — organisation and facility profile management.
- **ComplianceAssessmentService** — immutable assessment engine, reassessment,
  evidence management, should-reassess triggers.

### `app/modules/policy/repositories/`

Repositories for all new models with organisation-scoped access patterns.

### `app/modules/policy/schemas/`

Pydantic v2 schemas (`extra="forbid"`) and serialize functions for all new models.

### `app/api/v1/endpoints/policy/`

- **obligations** — CRUD, lifecycle transitions, reviews, pending-review queue
- **applicability_rules** — CRUD, conditions, evaluation, reviews, pending-review queue
- **compliance_profiles** — organisation and facility profile CRUD, obligation linking
- **compliance_assessments** — CRUD, run/reassess, findings, evidence, reviews, should-reassess

---

## 4. Obligation lifecycle

States: `DRAFT`, `EXTRACTION_PENDING`, `UNDER_REVIEW`, `APPROVED`, `ACTIVE`,
`SUPERSEDED`, `WITHDRAWN`, `EXPIRED`, `REJECTED`.

Allowed transitions are validated in `PolicyObligationService._validate_transition()`.
Transitions to `APPROVED`, `REJECTED`, `SUPERSEDED`, `WITHDRAWN`, `EXPIRED`
require reviewer authorisation (ADMIN/ANALYST).

Every state change creates an immutable `PolicyObligationVersion` snapshot and
an audited `PolicyObligationReview`.

---

## 5. Applicability engine

The engine evaluates whether an obligation applies to an organisation,
facility, material or industrial activity using versioned applicability rules.

Condition types: `organisation_type`, `organisation_verification`,
`facility_type`, `facility_location`, `industrial_activity`, `material_category`,
`intended_application`, `quantity_threshold`, `regulatory_jurisdiction`,
`permit_status`, `effective_date`, `exemption`.

Operators: `equals`, `not_equals`, `in`, `not_in`, `greater_than`,
`greater_than_or_equal`, `less_than`, `less_than_or_equal`, `contains`,
`not_contains`, `is_null`, `is_not_null`.

Three-valued logic: missing required inputs → `INDETERMINATE`. Exemption
conditions can force `NOT_APPLICABLE`.

---

## 6. Compliance profiles

- **Organisation-level profiles** — reference applicable obligations, evidence
  and previous assessments at the organisation level.
- **Facility-level profiles** — linked to the existing `facilities` table,
  capturing location, activity, material categories, permits and evidence
  validity. Kept separate from organisation-level information.

Profiles can be linked to obligations via the API.

---

## 7. Compliance assessment engine

Immutable compliance assessments. Every assessment preserves:

- Organisation and facility context
- Material and application context
- Applicable and non-applicable obligations (with explanations)
- Missing evidence and failed requirements
- Evidence references, source versions, clause versions, obligation versions,
  rule versions
- Assessment engine version, timestamp, decision explanation

Assessments are never overwritten; reassessment creates a new snapshot.

Reassessment triggers: evidence changes, obligation changes, rule changes,
source version changes, permit expiry, facility information changes.

Evidence verification states: `uploaded`, `reviewed`, `verified`, `expired`,
`rejected`. An uploaded document is not automatically valid evidence.

---

## 8. New API endpoints

All under `/api/v1/policy/`, organisation-scoped (organisation from
`current_user`, never client input):

### Obligations
- `POST /obligations` — create (write roles: ADMIN/ANALYST/OPERATOR)
- `GET /obligations` — list with filters
- `GET /obligations/{id}` — get
- `PATCH /obligations/{id}` — update (DRAFT/EXTRACTION_PENDING only)
- `POST /obligations/{id}/transition` — lifecycle transition
- `POST /obligations/{id}/review` — reviewer decision (ADMIN/ANALYST)
- `GET /obligations/{id}/reviews` — review history
- `GET /obligations/pending-review` — review queue

### Applicability rules
- `POST /applicability-rules` — create (write roles)
- `GET /applicability-rules` — list with filters
- `GET /applicability-rules/{id}` — get with conditions
- `PATCH /applicability-rules/{id}` — update (DRAFT/EXTRACTION_PENDING only)
- `POST /applicability-rules/{id}/conditions` — replace conditions
- `GET /applicability-rules/{id}/conditions` — list conditions
- `POST /applicability-rules/{id}/evaluate` — deterministic evaluation
- `POST /applicability-rules/evaluate-obligations` — multi-obligation evaluation
- `POST /applicability-rules/{id}/transition` — lifecycle transition
- `POST /applicability-rules/{id}/review` — reviewer decision (ADMIN/ANALYST)
- `GET /applicability-rules/{id}/reviews` — review history
- `GET /applicability-rules/pending-review` — review queue

### Compliance profiles
- `POST/GET /compliance-profiles/organisation` — org profiles
- `GET/PATCH/DELETE /compliance-profiles/organisation/{id}` — org profile CRUD
- `POST /compliance-profiles/organisation/{id}/obligations` — link obligations
- `POST/GET /compliance-profiles/facility` — facility profiles
- `GET/PATCH/DELETE /compliance-profiles/facility/{id}` — facility profile CRUD
- `GET /compliance-profiles/facility/by-facility/{id}` — profile by facility
- `POST /compliance-profiles/facility/{id}/obligations` — link obligations

### Compliance assessments
- `POST/GET /compliance-assessments` — CRUD/list
- `GET /compliance-assessments/{id}` — get with findings
- `POST /compliance-assessments/{id}/run` — run assessment engine
- `POST /compliance-assessments/{id}/reassess` — reassess (new snapshot)
- `GET /compliance-assessments/{id}/should-reassess` — check reassessment triggers
- `GET /compliance-assessments/{id}/findings` — list findings
- `POST /compliance-assessments/findings/{id}/evidence` — add evidence
- `GET /compliance-assessments/findings/{id}/evidence` — list evidence
- `PATCH /compliance-assessments/evidence/{id}` — verify/reject evidence (ADMIN/ANALYST)
- `POST /compliance-assessments/{id}/review` — reviewer decision (ADMIN/ANALYST)
- `GET /compliance-assessments/{id}/reviews` — review history

---

## 9. New frontend pages

| Page | Route | Description |
|------|-------|-------------|
| Obligation Explorer | `/policy/obligations` | List and browse obligations |
| Obligation Detail | `/policy/obligations/:id` | View obligation with provenance and review history |
| Applicability Rules Workspace | `/policy/applicability-rules` | List and manage rules |
| Compliance Assessment Workspace | `/policy/compliance-assessments` | List and run assessments |
| Compliance Profile Management | `/policy/compliance-profiles` | Organisation and facility profiles |

All added to the "Policy Intelligence" navigation section.

---

## 10. Security

- Tenant isolation: `organisation_id` always from `current_user`, never client input.
- Cross-tenant lookups return `404` (no existence disclosure).
- RLS enabled on tenant-owned tables as defence in depth.
- Obligation/rule approval gated to `ADMIN`/`ANALYST` roles.
- Evidence verification gated to `ADMIN`/`ANALYST` roles.
- All approvals audited with dot-namespaced actions.

---

## 11. Test results

- Backend: 512 passed, 3 skipped (488 pre-existing + 24 new 8B tests)
- Frontend: 55 passed
- Phase 1–7 regressions: preserved
- Lint: ruff check + ruff format green
- Typecheck: tsc green
- Build: Vite build green

---

## 12. Known limitations

- Obligation creation form UI is not yet implemented (frontend route redirects to explorer).
- Rule evaluation UI is not yet implemented (frontend route shows list only).
- Assessment detail view with findings evidence is not yet implemented.
- Real regulator documents not yet seeded (ingestion path ready from 8A).

---

## 13. Next step

Awaiting explicit approval to begin **Milestone 8C** — AI/ML Policy
Intelligence (retrieval, embeddings, RAG assistant, model evaluation).
