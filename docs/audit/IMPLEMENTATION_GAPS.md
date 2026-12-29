# CIRCUIT — IMPLEMENTATION GAPS (Phase 0 Audit)

**Date:** 2026-12-27  
**Auditor:** Principal Software Architect  
**Repository:** `/Users/shantanu/Circuit`

---

## 1. Purpose

This document catalogues all gaps between the current implementation and a production-ready industrial symbiosis platform. Each gap includes severity, recommended solution, dependencies, and whether it requires a database migration.

No existing functionality was removed or rewritten during this audit. All gaps are additive improvements.

---

## 2. Critical Security Gaps (Must Address Before Phase 1)

| ID | Gap | Severity | Current Behaviour | Problem | Recommended Solution | Dependencies | Migration Required |
|---|---|---|---|---|---|---|---|
| G-01 | No API rate limiting | CRITICAL | No rate limiting on any endpoint | Login brute-force, upload DoS, endpoint abuse | Add rate limiting middleware (slowapi or redis sliding window): auth 5/min, upload 10/min, general 100/min | Redis (optional), slowapi | No |
| G-02 | No PostgreSQL Row Level Security | CRITICAL | Tenant isolation is application-layer only | A service/repository bug could leak cross-tenant data | Enable RLS on all organisation-scoped tables with policies keyed to `current_user.organisation_id` | PostgreSQL 18 (RLS native) | Yes — new migration |
| G-03 | No CSRF token protection | HIGH | SameSite=Lax cookies only | Same-site and some cross-site state-changing attacks possible | Add CSRF token validation for state-changing operations, or upgrade to SameSite=Strict | Frontend must send CSRF header | No |
| G-04 | No failed-login tracking / lockout | HIGH | No account lockout after repeated failures | Brute-force password guessing on login endpoint | Add `login_attempts` table, track failures per email, lock after N failures | New table | Yes — new migration |
| G-05 | No virus/malware scanning on upload | MEDIUM | File signature validation only | Malicious documents (PDFs with embedded scripts) pass validation | Integrate ClamAV or similar scanner in ingestion pipeline | ClamAV daemon | No |

---

## 3. High-Priority Functional Gaps

| ID | Gap | Severity | Current Behaviour | Problem | Recommended Solution | Dependencies | Migration Required |
|---|---|---|---|---|---|---|---|
| G-06 | `alembic check` drift | HIGH | `alembic check` exits 255 with detected drift | Zero-drift CI gate broken; model metadata out of sync with migrations | Align SQLAlchemy model `__table_args__` Index names with migration 76b2c90c90b0 names; or add consolidation migration | None | No (align models) or Yes (new migration) |
| G-07 | Backend lint failures | HIGH | 59 ruff errors across 40+ files | Code quality gate broken; import sorting, unused imports, quoted annotations | Run `ruff check --fix` and `ruff format` | None | No |
| G-08 | No password reset flow | HIGH | `is_verified=false` default, no reset mechanism | Users cannot recover locked/forgotten accounts | Implement forgot-password → reset token → reset password flow with email | Email service (SMTP) | Yes — new table (password_reset_tokens) |
| G-09 | No email verification | HIGH | Users created unverified, no verification flow | Unverified users can access platform | Implement email verification token flow | Email service (SMTP) | Yes — new column or table |
| G-10 | No MFA / SSO | MEDIUM | Single-factor password auth only | Industrial platform requires stronger auth | Implement TOTP MFA and/or SAML/OIDC SSO | pyotp, python-saml, or authlib | Yes — new columns/tables |
| G-11 | No user invitations | MEDIUM | Self-registration only | Organisations cannot invite team members | Implement invitation token flow (invite → register with token) | Email service (SMTP) | Yes — new table (invitations) |
| G-12 | No multi-application assessment comparison | RESOLVED | Single assessment per profile+application | Users cannot compare suitability across multiple applications | Implemented: `POST /suitability/compare-multi`, `MultiApplicationComparisonPage` | Existing assessment tables | No |
| G-13 | No real dashboard metrics | RESOLVED | Overview page shows empty state | No operational visibility | Implemented: `useOverviewMetrics` with per-metric API calls, pending review count endpoint | Existing data tables | No |
| G-14 | Frontend `use-api.ts` issues | MEDIUM | `errData.detail` undefined (backend uses `{error.message}`); `refetch` is no-op | Error messages show "undefined"; refetch non-functional | Fix error parsing to `errData.error?.message`; implement actual refetch | None | No |
| G-15 | Placeholder modules | MEDIUM | compatibility, digital-twin, optimisation, passports, transformation are page shells | No backend or UI implementation | Implement when business requirements are defined | Existing graph/material APIs | Depends on module |

---

## 4. Medium-Priority Functional Gaps

| ID | Gap | Severity | Current Behaviour | Problem | Recommended Solution | Dependencies | Migration Required |
|---|---|---|---|---|---|---|---|
| G-16 | Organisation creation not exposed in frontend | MEDIUM | `POST /api/v1/organisations` backend exists; no frontend service method | Users cannot create additional organisations from UI | Add `organisationService.createOrganisation()` and UI | None | No |
| G-17 | User management endpoints incomplete | MEDIUM | Only `GET/PATCH /api/v1/users/me`; no list/update-role/delete | Administrators cannot manage organisation users | Add `GET /users`, `PATCH /users/{id}/role`, `DELETE /users/{id}` | Existing user model | No |
| G-18 | Frontend missing service methods | LOW | 5 backend endpoints without frontend methods (observation validate, conditions CRUD, pathway/relationship statuses reference) | Incomplete frontend coverage | Add service methods to `materialIntelligenceService` and `knowledgeGraphService` | None | No |
| G-19 | Knowledge Graph Explorer is partial | LOW | `KnowledgeGraphPage` renders descriptive card; `KnowledgeGraphExplorer` component not fully connected | Interactive graph visualisation not yet live | Connect `GraphExplorerPage` to `/traverse` and `/nodes/{id}/connections` APIs | Existing traversal API | No |
| G-20 | Duplicated suitability standard detail logic | LOW | Identical code block in `application_suitability.py` lines 402-428 and 554-575 | Maintenance risk | Extract to shared helper function | None | No |
| G-21 | `_iso` datetime helper duplicated | LOW | Defined in both `application_suitability.py` and `material_intelligence.py` | Duplication | Move to shared `app/utils/datetime.py` | None | No |
| G-22 | `resource_flows.source_material_id` no FK | MEDIUM | Bare UUID, no referential integrity | Orphaned material references possible | Add FK to `material_concepts` or `material_profiles` | None | Yes — new migration |
| G-23 | `resource_flows.evidence_reference` no FK | MEDIUM | Plain text, no FK to evidence_records | Provenance not traceable | Add FK to `evidence_records.id` | None | Yes — new migration |
| G-24 | `industrial_processes.evidence_reference` no FK | MEDIUM | Plain text, no FK to evidence_records | Provenance not traceable | Add FK to `evidence_records.id` | None | Yes — new migration |
| G-25 | Float for scientific measurements | MEDIUM | `Float` used for `numeric_value`, `normalised_value`, `quantity` | Potential rounding for scientific data | Consider `Numeric(precision, scale)` for critical columns | None | Yes — migration with USING clause |
| G-26 | `updated_at` not auto-updated by DB | LOW | SQLAlchemy `onupdate` only; raw SQL bypasses it | Stale timestamps on direct DB updates | Add PostgreSQL trigger for auto `updated_at` | None | Yes — new migration |
| G-27 | `graph_review_events` no append-only trigger | MEDIUM | No mutation protection | Audit-adjacent table can be modified | Add trigger like `audit_events_append_only` | None | Yes — new migration |
| G-28 | `material_families` orphaned table | LOW | FK dropped in migration 76b2c90c90b0; table still exists | Unused table with no FK | Remove or repurpose `material_families` | None | Yes — new migration |

---

## 5. Low-Priority / Polish Gaps

| ID | Gap | Severity | Current Behaviour | Problem | Recommended Solution | Dependencies | Migration Required |
|---|---|---|---|---|---|---|---|
| G-29 | Access token 15-min lifetime | LOW | 15-minute access token | Longer than necessary for high-security platform | Reduce to 5-10 minutes | None | No |
| G-30 | No `__Host-`/`__Secure-` cookie prefix | LOW | Standard cookie prefix | Less cookie isolation | Add `__Secure-` prefix | None | No |
| G-31 | No `deleted_at` on most tables | LOW | Status flags instead of soft-delete timestamps | Inconsistent soft-delete pattern | Status flags acceptable; no change needed | None | No |
| G-32 | No composite index on `audit_events` (org, action) | LOW | Single-column and (org, created_at) indexes | Audit filtering by action could be slower | Add composite index | None | Yes — new migration |
| G-33 | README test counts outdated | LOW | Reports 228 backend tests; actual is 394 | Documentation inaccuracy | Update README to reflect actual baseline | None | No |
| G-34 | Production cookie secure=False in dev | LOW | Development .env has `REFRESH_COOKIE_SECURE=false` | Expected for dev; production enforces True | No change needed (config validator enforces production) | None | No |

---

## 6. Gap Summary by Severity

| Severity | Count | Gaps |
|---|---|---|
| CRITICAL | 2 | G-01 (rate limiting), G-02 (RLS) |
| HIGH | 5 | G-03 (CSRF), G-04 (lockout), G-06 (alembic drift), G-07 (lint), G-08 (password reset) |
| MEDIUM | 15 | G-05, G-09, G-10, G-11, G-12, G-13, G-14, G-16, G-17, G-22, G-23, G-24, G-25, G-27, G-28 |
| LOW | 6 | G-15, G-18, G-19, G-20, G-21, G-26, G-29, G-30, G-31, G-32, G-33, G-34 |

**Total: 34 gaps** (2 critical, 5 high, 15 medium, 12 low)

---

## 7. Migration Requirements Summary

| Migration | Purpose | Tables Affected | Additive? |
|---|---|---|---|
| RLS enablement | G-02 | All organisation-scoped tables (~30 tables) | Yes |
| `login_attempts` table | G-04 | New table | Yes |
| `password_reset_tokens` table | G-08 | New table | Yes |
| Email verification column/table | G-09 | `users` or new table | Yes |
| MFA/SSO columns/tables | G-10 | `users` or new tables | Yes |
| `invitations` table | G-11 | New table | Yes |
| `resource_flows` FKs | G-22, G-23 | `resource_flows` | Yes |
| `industrial_processes` FK | G-24 | `industrial_processes` | Yes |
| Float→Numeric migration | G-25 | `material_property_observations`, `resource_flows` | Yes (data conversion) |
| `updated_at` trigger | G-26 | All TimestampMixin tables | Yes |
| `graph_review_events` trigger | G-27 | `graph_review_events` | Yes |
| `material_families` removal | G-28 | `material_families` | Yes (destructive — avoid if possible) |
| `audit_events` composite index | G-32 | `audit_events` | Yes |

**Rule:** No modifications to existing migrations. All new migrations must be additive. Avoid destructive changes (e.g., G-28 dropping `material_families` should be carefully considered).

---

## 8. Recommended Implementation Sequence

### Phase 0 — Complete (this audit)
- Repository audit, baseline tests, security review, connection matrix

### Phase 0.5 — Stabilisation (before any new features)
1. **G-07** Fix backend lint and format (ruff check --fix, ruff format)
2. **G-06** Fix `alembic check` drift (align model Index names)
3. **G-01** Add API rate limiting (critical security)
4. **G-02** Add PostgreSQL RLS (critical security, defence-in-depth)
5. **G-14** Fix frontend `use-api.ts` error parsing and refetch

### Phase 1 — Authentication & Account Security
6. **G-08** Password reset flow
7. **G-09** Email verification
8. **G-04** Failed-login tracking / lockout
9. **G-10** MFA / SSO (if required)
10. **G-11** User invitations

### Phase 1.5 — Frontend Backfill
11. **G-16** Organisation creation in frontend
12. **G-17** User management endpoints + UI
13. **G-18** Missing frontend service methods
14. **G-19** Connect Knowledge Graph Explorer

### Phase 2 — Data Integrity
15. **G-22** `resource_flows.source_material_id` FK
16. **G-23** `resource_flows.evidence_reference` FK
17. **G-24** `industrial_processes.evidence_reference` FK
18. **G-25** Float→Numeric for scientific measurements
19. **G-26** `updated_at` DB trigger
20. **G-27** `graph_review_events` append-only trigger
21. **G-32** `audit_events` composite index

### Phase 3 — Operational
22. **G-12** Multi-application comparison
23. **G-13** Real dashboard metrics
24. **G-05** Virus scanning
25. **G-15** Placeholder modules (when business requirements defined)

---

## 9. Files That Can Be Reused (No Modification)

All of the following are structurally sound and reusable as-is:

**Backend:**
- `backend/app/core/` (config, security, exceptions, middleware, logging)
- `backend/app/db/` (base, session)
- `backend/app/api/` (router, dependencies, all 11 endpoint modules)
- `backend/app/repositories/` (all 4 repositories)
- `backend/app/services/` (all 4 services)
- `backend/app/models/` (all 14 model files)
- `backend/app/modules/` (all 5 modules)
- `backend/alembic/versions/` (all 11 migrations)

**Frontend:**
- `src/services/api.ts` (Axios client with auth interceptor)
- `src/services/auth.service.ts`
- `src/services/ingestion.service.ts`
- `src/services/health.service.ts`
- `src/services/audit.service.ts`
- `src/services/organisation.service.ts`
- `src/services/user.service.ts`
- `src/stores/authStore.ts`
- `src/stores/uiStore.ts`
- `src/types/*.ts` (all 12 type contract files)
- `src/app/router.tsx`
- `src/components/layout/*`
- `src/components/ui/*`
- `src/components/common/*`
- `src/components/workspace/*`
- `src/components/workflow/*`

---

## 10. Files That Require Modification

**Backend (lint/format):**
- `backend/app/models/material_profile.py`
- `backend/app/models/measurement_condition.py`
- `backend/app/models/observation_version.py`
- `backend/app/schemas/__init__.py`
- `backend/app/modules/material_intelligence/services/material_intelligence_service.py`
- `backend/app/modules/material_intelligence/services/property_comparability.py`
- `backend/app/modules/material_intelligence/services/property_validation.py`
- `backend/app/modules/material_intelligence/repositories/*.py` (3 files)
- `backend/app/modules/material_intelligence/services/__init__.py`
- `backend/app/modules/knowledge_graph/models/*.py` (6 files)
- `backend/alembic/env.py`
- 39 backend test files (formatting only)

**Backend (functional):**
- `backend/app/api/v1/endpoints/application_suitability.py` — extract duplicated standard detail logic, fix 403→404 consistency
- `backend/app/api/v1/endpoints/material_intelligence.py` — duplicated `_iso` helper
- `backend/app/services/auth_service.py` — add failed-login tracking
- `backend/app/core/config.py` — add rate limiting config

**Frontend:**
- `src/hooks/use-api.ts` — fix error parsing, implement refetch
- `src/services/material-intelligence/api.service.ts` — add validateObservation, createMeasurementCondition, getMeasurementConditions
- `src/services/knowledge-graph/api.service.ts` — add pathwayStatuses, relationshipStatuses
- `src/services/organisation.service.ts` — add createOrganisation

**Frontend (new files):**
- New service methods for organisation creation, user management

**Migrations (new, additive only):**
- RLS enablement migration
- login_attempts table
- password_reset_tokens table
- email verification columns
- MFA/SSO columns
- invitations table
- resource_flows FKs
- industrial_processes FK
- Float→Numeric migration
- updated_at trigger
- graph_review_events trigger
- audit_events composite index
