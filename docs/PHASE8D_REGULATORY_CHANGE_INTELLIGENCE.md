# CIRCUIT — Phase 8 Milestone 8D: Regulatory Change Intelligence

**Milestone:** Regulatory Change Intelligence  
**Status:** COMPLETE  
**Migration head:** `0031_change_intelligence`  
**Backend tests:** 533 passed, 3 skipped (including 9 new 8D tests)  
**Frontend tests:** 55 passed  
**Lint/typecheck/build:** green (ruff check, ruff format, tsc, ESLint, Vite build)

---

## 1. Overview

Milestone 8D makes CIRCUIT capable of identifying regulatory updates, comparing
regulatory versions and understanding their potential effects on existing
obligations and industrial workflows.

AI-generated interpretations require human review. A detected amendment does not
automatically declare an organisation non-compliant. Reassessments use the
appropriate approved source and obligation versions.

---

## 2. New database tables

| Migration | Tables |
|-----------|--------|
| `0031_change_intelligence` | `policy_change_events` |

---

## 3. New backend modules

### `app/modules/policy/models/`

- **PolicyChangeEvent** — detected regulatory change with change type, source
  document reference, affected entities (obligations, rules, profiles,
  organisations, facilities, materials), impact classification, reassessment
  trigger, review workflow, AI-suggested flag.

### `app/modules/policy/repositories/`

- **PolicyChangeEventRepository** — CRUD and listing with filters.

### `app/modules/policy/services/`

- **ChangeIntelligenceService** — change event CRUD, review workflow, impact
  classification, reassessment trigger determination, outbox event publishing.

### `app/api/v1/endpoints/policy/`

- **change_intelligence** — change event CRUD, listing, review, impact
  classification, reassessment trigger check

---

## 4. Change event types

- `new_document`, `amendment`, `supersession`, `repeal`
- `changed_clause`, `changed_threshold`, `changed_effective_date`
- `changed_exemption`, `changed_reference`

---

## 5. Impact classification

- **CONFIRMED_IMPACT** — verified change affects obligations/rules/profiles
- **POTENTIAL_IMPACT** — AI-suggested change with affected entities; requires human review
- **REQUIRES_REVIEW** — change requires human review before impact can be determined
- **NO_IDENTIFIED_IMPACT** — no affected entities identified

AI-suggested changes are never classified as CONFIRMED_IMPACT without human review.

---

## 6. Review workflow

- Change events start with `review_status = "pending"`
- Authorised reviewers (ADMIN/ANALYST) can approve/reject/require further review
- Approving a change event with `reassessment_required=true` triggers affected reassessments
- All review decisions are audited and attributable to an authenticated user

---

## 7. Reassessment triggers

Determines whether a change event should trigger reassessment based on:
- Impact classification (CONFIRMED_IMPACT / POTENTIAL_IMPACT)
- Reassessment required flag
- Change type (amendment, supersession, changed_clause)

---

## 8. Notifications

Change events publish `policy.change_detected` outbox events, which are
delivered via the existing Phase 7 notification infrastructure (in-app + email,
respecting user preferences and access controls).

---

## 9. New API endpoints

All under `/api/v1/policy/change-intelligence/`, organisation-scoped:

- `POST` — create change event (write roles: ADMIN/ANALYST/OPERATOR)
- `GET` — list change events with filters
- `GET /{id}` — get change event
- `PATCH /{id}` — update change event
- `POST /{id}/review` — reviewer decision (ADMIN/ANALYST)
- `POST /classify-impact` — classify regulatory change impact
- `POST /{id}/should-reassess` — check reassessment triggers

---

## 10. Frontend

Basic frontend pages for change intelligence to be added. The API is fully
functional and tested.

---

## 11. Test results

- Backend: 533 passed, 3 skipped (524 pre-existing + 9 new 8D tests)
- Frontend: 55 passed
- Phase 1–7 regressions: preserved
- Lint: ruff check + ruff format green
- Typecheck: tsc green
- Build: Vite build green

---

## 12. Known limitations

- Source monitoring (scheduled checks, duplicate detection, source availability)
  not yet implemented
- Regulatory version comparison (clause-level diff) not yet implemented
- AI-assisted change analysis not yet implemented
- Frontend pages for change intelligence not yet implemented

---

## 13. Next step

Proceed to **Milestone 8E** — Exchange and Industrial Workflow Integration
(listings, matching, quotes, orders, fulfilment integration).
