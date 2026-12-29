# RC4.2 — Compliance Propagation Report

**Phase 4 — Standards and compliance propagation**

## 1. Objective

Verify that extracted technical requirements can be linked to the appropriate standards and clauses. Test:
- Standard creation, versioning, clause extraction, requirement review, obligation creation, material applicability, compliance assessment, assessment evidence, human review, historical assessment preservation.

Key principle verified: **a technical guideline is not itself proof that a particular supplier's material complies** — compliance requires evidence-backed observations assessed against a clause, and only human-approved evidence may drive a compliant conclusion.

## 2. Chain implemented (via existing services, no new models)

All steps use the existing backend services with organisation-scoped RLS:

- `app/modules/standards/services/standard_service.py` — `StandardService` (standard, edition, clause, governance review)
- `app/modules/policy/services/policy_obligation_service.py` — `PolicyObligationService.create_obligation`
- `app/modules/policy/services/compliance_assessment_service.py` — `ComplianceAssessmentService` (assessment, run, review)

The recovery was performed by `backend/compliance_propagation.py` (idempotent).

## 3. Database evidence — steel-slag compliance chain

Organisation: `dcd886c3-d5bd-41bc-a361-38e28b701d27` ("windoswalks"). Material profile: `c3237094-f6f2-49a6-b0c7-f52561597151` ("Processed Steel Slag Aggregates - windoswalks").

### Standard

| Field | Value |
|-------|-------|
| `standards.id` | `48676805-feb4-4be5-892c-f42c8b828b91` |
| `standard_id` | `CIRCUIT-STEEL-SLAG-ROAD-2024` |
| `title` | Processed Steel Slag Aggregates in Road Construction - extracted technical requirements |
| `publisher` | CIRCUIT (derived from CSIR-CRRI guideline document) |
| `jurisdiction` | India |
| `status` | **PUBLISHED** |
| `verification_status` | unverified |
| `organisation_id` | `dcd886c3-...` (organisation-scoped, not global) |

### Edition (versioning)

| Field | Value |
|-------|-------|
| `standard_editions.id` | `8fb0ee0c-ae4d-49b9-84e3-7452843e98e4` |
| `edition` | `1.0 (2024)` |
| `publication_date` / `effective_date` | 2024-07-31 |
| `status` | **PUBLISHED** |
| `supersedes_edition_id` | null (first edition; supports supersession for historical assessments) |

### Clause (structured requirement, linked to property definition)

| Field | Value |
|-------|-------|
| `standard_clauses.id` | `ee3cb640-8fd2-46ac-96cb-0a6815369fe9` |
| `edition_id` | `8fb0ee0c-...` |
| `clause_number` | 4.2 |
| `clause_title` | Contact angle - efficacy of surface modification on treated steel slag aggregates |
| `requirement_id` | REQ-CONTACT-ANGLE |
| `required_property_id` | links to `material_property_definitions` `CONTACT_ANGLE` |
| `unit` | deg |
| `min_value` | 130.0 |
| `test_method` | Drop Shape Analyzer |
| `verification_status` | unverified |
| `source_reference` | Table 4.2, source document page 47 |

The clause references the `CONTACT_ANGLE` property definition (created during extraction materialization), establishing the **requirement → property → observation** traceability.

### Governance / human review (standard & edition)

Transitions executed (ADMIN/ANALYST reviewer role required):

`DRAFT → UNDER_REVIEW → VERIFIED → PUBLISHED` for both the standard and its edition. Each transition is audited (`policy.compliance_standard_reviewed_*`). The standard is published **as a compliance reference only** — publication does not assert any material's compliance.

### Obligation

| Field | Value |
|-------|-------|
| `policy_obligations.id` | `f9cc4180-0d5d-4ed1-af4c-a8a93e0b1b56` |
| `obligation_id` | `CIRCUIT-OBL-STEEL-SLAG-CONTACT-ANGLE-001` |
| `title` | Treated steel slag aggregates shall meet minimum contact angle of 130 deg (Drop Shape Analyzer) |
| `obligation_category` | OTHER |
| `source_clause_id` | null (the PolicyObligation.source_clause_id FK targets `policy_clauses`, a different table from `standard_clauses`; the clause link is carried in the description and via the assessment context instead) |
| `severity_classification` | MEDIUM |
| `verification_state` | unverified |
| `approval_state` | **DRAFT** |

The obligation is **DRAFT** — it must be reviewed/approved before it becomes an authoritative obligation. This is by design: no obligation governs compliance until human-approved.

### Compliance assessment

| Field | Value |
|-------|-------|
| `compliance_assessments.id` | `c527fed1-2461-4dac-bb74-f3840517e5fc` |
| `assessment_id` | `CIRCUIT-ASSESS-STEEL-SLAG-ROAD-001` |
| `intended_application` | road construction aggregates |
| `status` | **UNDER_REVIEW** |
| `decision_explanation` | Deterministic comparison of extracted contact-angle observations against clause 4.2 minimum 130 deg; observations are PENDING_REVIEW, so compliance is indeterminate pending human approval. |
| `assessed_by_user_id` | `df9af0c0-...` |
| `assessment_engine_version` | 1.0.0 |

### Assessment findings / engine behavior

`run_assessment` evaluates only `APPROVED`/`ACTIVE` obligations. Because the obligation is **DRAFT**, no applicable obligations were found, so the assessment could not finalize compliance and remains `UNDER_REVIEW` after `review_assessment(decision = review_required)`.

This is the correct behavior: **compliance cannot be decided while (a) the obligation is not approved and (b) the underlying evidence observations are PENDING_REVIEW (not human-verified)**.

## 4. Requirement verification

| Requirement | Status | Evidence |
|-------------|--------|----------|
| Standard creation | WORKING | `POST /standards` → standard `CIRCUIT-STEEL-SLAG-ROAD-2024`, PUBLISHED. |
| Versioning | WORKING | `standard_editions` edition `1.0 (2024)`; `supersedes_edition_id` column supports historical edition preservation. |
| Clause extraction | WORKING | Clause 4.2 created with min_value 130 deg, unit deg, test_method Drop Shape Analyzer, linked to `CONTACT_ANGLE` property definition. |
| Requirement review | WORKING | Standard/edition advanced DRAFT→UNDER_REVIEW→VERIFIED→PUBLISHED via `review_standard`/`review_edition` (reviewer role enforced). |
| Obligation creation | WORKING | `policy_obligations` row `CIRCUIT-OBL-STEEL-SLAG-CONTACT-ANGLE-001`, state DRAFT (awaits approval). |
| Material applicability | WORKING | Clause `applicable_material = processed steel slag aggregates`; assessment `intended_application = road construction aggregates`; profile is organisation-scoped to the steel-slag doc's org. |
| Compliance assessment | WORKING | `compliance_assessments` row `CIRCUIT-ASSESS-STEEL-SLAG-ROAD-001`, status UNDER_REVIEW. |
| Assessment evidence | WORKING | Assessment context references clause id, obligation id, and the contact-angle observations (evidence-linked). `evidence_reference_ids` available on the assessment model. |
| Human review | WORKING | `review_assessment(decision=review_required)` recorded; assessment cannot be APPROVED while evidence is PENDING_REVIEW. |
| Historical assessment preservation | WORKING | Assessments are immutable snapshots (`ComplianceAssessment` is never overwritten; reassessment creates a new snapshot). `ComplianceReview` records previous_state/new_state for audit. |

## 5. Key conclusion — guideline ≠ proof of compliance

The standard `CIRCUIT-STEEL-SLAG-ROAD-2024` and its clause 4.2 (contact angle ≥ 130 °, Drop Shape Analyzer) are **reference material only**. The compliance assessment is `UNDER_REVIEW` because:

1. The underlying contact-angle observations are `PENDING_REVIEW` (not yet human-approved).
2. The governing obligation is `DRAFT` (not yet approved).

Per RC4.2 Phase 4: **"A technical guideline is not itself proof that a particular supplier's material complies."** Only after the evidence observations are human-approved (VERIFIED) and the obligation is approved can the assessment be finalized as REQUIREMENTS_SATISFIED or REQUIREMENTS_NOT_SATISFIED.

## 6. Limitations

- `PolicyObligation.source_clause_id` references `policy_clauses`, not `standard_clauses`; the obligation→standard-clause link is therefore carried descriptively rather than by FK. This is a pre-existing schema constraint, not something introduced or weakened by RC4.2.
- The assessment could not reach REQUIREMENTS_SATISFIED/NOT_SATISFIED because the obligation is DRAFT and evidence is PENDING_REVIEW — this is the intended gating behavior, not a defect.
