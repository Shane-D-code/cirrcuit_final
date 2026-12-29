# CIRCUIT — Industrial Pilot Plan

**Audit date:** 2026-12-28/29
**Status:** PLAN ONLY — not executed. Production readiness gates are not met, so pilot execution must wait for remediation or be explicitly scoped as a non-production technical trial with legal approval.

## Objectives

1. Validate real-world material data ingestion, verification, and comparability with industrial participants.
2. Test supply/demand listing, matching, quote/order/fulfilment/custody workflows with real (or realistically staged) material transactions.
3. Measure data quality, extraction accuracy, matching relevance, and user workflows.
4. Collect feedback and operational metrics for production readiness.

## Prerequisites (entry gates)

- [ ] Critical RLS/superuser remediation complete and independently verified.
- [ ] Migration `alembic check` clean and staging upgrade/downgrade verified.
- [ ] Pillow CVE mitigated/accepted with documented risk approval.
- [ ] Staging deployment accepted (`STAGING_ACCEPTANCE_REPORT.md`).
- [ ] Independent penetration test completed with highs remediated.
- [ ] Legal/privacy/DPA/terms and data-processing agreements approved for pilot participants and data.
- [ ] Real or sandbox provider integrations configured (email, storage, malware signatures).
- [ ] Backup/restore/DR drill on staging (encrypted/offsite) passed.
- [ ] Participant onboarding/training materials and support escalation path ready.
- [ ] Pilot success metrics and stop criteria agreed (`INDUSTRIAL_PILOT_ACCEPTANCE_CRITERIA.md`).

## Scope (proposed)

- Participants: 2–5 organisations (e.g., at least one waste/material generator, one buyer/processor, optionally transporter), each with named admin/pilot contact.
- Materials: 2–3 real material streams with known properties, units, test standards, and verification evidence.
- Workflows:
  1. Organisation onboarding, verification, role assignment.
  2. Material profile creation + observations upload/review/comparability/variability.
  3. Document upload with malware scan/extraction/review/evidence access.
  4. Supply/demand listings, search, deterministic matching, quote/order/shipment/fulfilment/custody timeline (test or controlled transaction).
  5. Reporting/policy/standards views as relevant.
  6. ML forecasting/anomaly views labelled experimental; no automated consequential decisions.
- Data handling: documented consent, retention, minimisation, access controls; no unnecessary personal data; tenant data segregated.

## Phases and timeline (proposed)

| Phase | Duration | Activities | Exit criteria |
|---|---|---|---|
| 0. Readiness | 2–4 weeks | Close blockers, staging acceptance, legal agreements, participant recruitment | All entry gates checked |
| 1. Technical dry run | 1 week | Internal/staging data + scripted workflows, load and backup drill | No SEV1/SEV2 defects; criteria baseline |
| 2. Onboarding | 1 week | Accounts, training, material data import | Participants can log in/use workflows; data validated |
| 3. Supervised pilot | 4–6 weeks | Real data ingestion/review/matching, weekly support/issue triage | Success criteria met; critical defects resolved |
| 4. Evaluation | 1–2 weeks | Metrics analysis, participant interviews, go/no-go review | Go/no-go decision documented |

## Roles

- Pilot coordinator, engineering on-call, security lead, data/ML reviewer, legal/privacy lead, participant champions.
- Issue tracking with severity/SLA; weekly steering review.

## Risks and controls

- Data confidentiality/cross-tenant leakage → RLS remediation + audit logging + access reviews; stop on any suspected exposure.
- Inaccurate property extraction/predictions → human verification required; label ML as experimental; compare extracted vs lab ground truth.
- Operational disruption → phased rollout, maintenance windows, rollback plan, support channel.
- Legal non-compliance → signed agreements, DPIA, retention policy before data loading.
- Low data volume/quality → pre-agree minimum participants/materials/observations; extend data collection rather than force conclusions.

## Deliverables

- Signed pilot agreements and participant list (redacted where needed).
- Pilot results report with metrics, incidents, feedback, defects, go/no-go recommendation.
- Updated runbooks/documentation and prioritized remediation list.
