# RC4 compliance and standards repair

## Result

**PARTIALLY_VERIFIED.** The reported `GET /api/v1/standards?verification_status=UNVERIFIED&limit=5` validation error came from the frontend sending uppercase `UNVERIFIED`, while the standards query contract accepts lowercase `unverified` or `verified`. `frontend/src/features/overview/useOverviewMetrics.ts` now sends `unverified`. A standards test asserts the accepted filter and a full backend suite passed.

The source defines organisation-scoped standard CRUD and governance routes, edition and clause CRUD/review routes, regulatory source/document/clause/extraction/obligation/applicability/compliance assessment/change-intelligence routes. Their presence is not proof that every browser workflow was exercised. No statutory identity or regulatory event was invented.

## Standards CRUD matrix

| Workflow | API contract in source | Result |
|---|---|---|
| List/search/filter | `GET /api/v1/standards` (`search`, `verification_status`, pagination) | Filter contract fixed; full UI flow not browser-tested |
| Create/get/update/delete | `POST`, `GET/PATCH/DELETE /api/v1/standards[/{standard_id}]` | Routes and schemas present; not all mutations exercised live |
| Review/publish lifecycle | `POST /api/v1/standards/{id}/review` | Role-gated in source; not live role-matrix tested |
| Editions | `GET/POST /api/v1/standards/{id}/editions`, `GET/PATCH` detail, `POST .../review` | Routes present; not end-to-end verified |
| Clauses | `GET/POST /api/v1/standards/{id}/editions/{edition_id}/clauses`, `GET/PATCH` clause | Routes present; not end-to-end verified |
| Materials/applications linkage | No complete tested UI workflow established in this repair | Partially verified / open |

The standard schema includes title, identifier, publisher, jurisdiction, industry/material/application categories, source reference and verification status. Edition and clause schemas are the contract authority; the UI must not claim a source is an authenticated BIS standard solely because a user uploaded it.

## Regulatory workflows

Policy source, authority, document, extraction, clause, obligation, applicability rule, compliance profile, assessment and change-intelligence routes are included by the API router. The code supports stored assessments and applicability outcomes, but this run did not create and inspect a complete source-to-assessment record. The dashboard's “No regulatory changes detected” cannot be certified as a legitimate empty state without a successful change-intelligence request; errors must remain distinguishable from empty results.

| Area | Status | Evidence still needed |
|---|---|---|
| Source creation/upload/metadata and version history | PARTIALLY_VERIFIED | Browser mutation and persisted reload |
| Obligation applicability and evidence | PARTIALLY_VERIFIED | Real scoped obligation and evidence links |
| TRUE/FALSE/INDETERMINATE assessment and immutable history | PARTIALLY_VERIFIED | Stored assessment journey and reassessment audit |
| Regulatory change event detection and impact | BLOCKED | Successful live API response plus real source-version delta |

## Change and verification

Changed file: `frontend/src/features/overview/useOverviewMetrics.ts`. Added coverage: `backend/app/tests/test_standards.py`. No database migration or schema change was made.

```bash
cd backend && .venv/bin/pytest -q
cd frontend && npm run typecheck && npm run build
```

Results: backend **629 passed, 4 skipped**; frontend typecheck and production build passed. Browser CRUD and tenant/role matrix checks remain outstanding.
