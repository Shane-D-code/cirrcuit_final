# CIRCUIT Standards Intelligence Report

**Module:** Standards Intelligence (Phase 5)  
**Status:** IMPLEMENTED / TESTED  
**Backend tests:** `app/tests/test_standards.py` (11 tests, all passing)  
**Frontend:** Standards Library page, Standard detail page, Standards create page  
**API:** 16 endpoints under `/api/v1/standards` and `/api/v1/reports`

---

## 1. Overview

CIRCUIT now includes a governed, traceable standards intelligence foundation. Every application requirement used in a suitability assessment can be linked to a specific standard, edition and clause, so every standards-backed conclusion remains traceable to its source and reproducible over time.

No standard limits or clause references are invented. Where the authoritative source document is unavailable, the clause is recorded with `verification_status = "unverified"` and must not be treated as an authoritative limit.

---

## 2. Data model

Three tables, all organisation-scoped (global reference records have `organisation_id = NULL` and are visible to every organisation):

### `standards` — the normative document

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| standard_id | String(64) unique | e.g. `ASTM C618`, `EN 13285` |
| title | String(255) | |
| publisher | String(255) | |
| jurisdiction | String(100) | |
| industry | String(100) | |
| material_category | String(100) | |
| application_category | String(100) | |
| source_reference | Text | URL or document reference |
| verification_status | String(32) | `unverified` / `verified` |
| status | String(32) | Governance state (DRAFT … WITHDRAWN) |
| is_global_reference | Boolean | `true` = visible to all organisations |
| organisation_id | UUID FK | NULL = global reference |

### `standard_editions` — a published edition of a standard

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| standard_id | UUID FK | parent standard |
| edition | String(64) | e.g. `2021`, `2021a` |
| publication_date | Date | |
| effective_date | Date | |
| withdrawal_date | Date | |
| status | String(32) | Governance state |
| supersedes_edition_id | UUID FK | self-referential; edition this replaces |
| source_reference | Text | |

### `standard_clauses` — a clause / subclause within an edition

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| edition_id | UUID FK | parent edition |
| clause_number | String(64) | e.g. `5.2` |
| subclause_number | String(64) | e.g. `5.2.1` |
| clause_title | String(255) | |
| requirement_id | String(64) | requirement identifier within clause |
| requirement_description | Text | |
| applicable_material | String(100) | |
| applicable_application | String(100) | |
| required_property_id | UUID FK | `material_property_definitions` |
| unit | String(64) | |
| min_value / max_value | Float | structured limits |
| test_method | String(255) | |
| test_conditions | Text | |
| applicability | Text | |
| source_reference | Text | |
| verification_status | String(32) | `unverified` / `verified` |

### `application_requirements.standard_clause_id`

A nullable foreign key from `application_requirements` to `standard_clauses` traces each suitability requirement back to standard → edition → clause.

---

## 3. API endpoints

All endpoints are organisation-scoped; the organisation is derived from the authenticated user, never from client input. Global reference standards (`organisation_id = NULL`) are readable by every organisation.

| Method | Path | Purpose |
|---|---|---|
| POST | /standards | Create a standard |
| GET | /standards | List standards (search, status, verification, industry, category filters) |
| GET | /standards/{id} | Get a standard |
| PATCH | /standards/{id} | Update a standard |
| DELETE | /standards/{id} | Delete a standard |
| POST | /standards/{id}/review | Governance state transition |
| GET | /standards/{standard_id}/editions | List editions |
| POST | /standards/{standard_id}/editions | Create an edition |
| GET | /standards/{standard_id}/editions/{edition_id} | Get an edition |
| PATCH | /standards/{standard_id}/editions/{edition_id} | Update an edition |
| POST | /standards/{standard_id}/editions/{edition_id}/review | Governance state transition |
| GET | /standards/{standard_id}/editions/{edition_id}/clauses | List clauses |
| POST | /standards/{standard_id}/editions/{edition_id}/clauses | Create a clause |
| GET | /standards/clauses/{clause_id} | Get a clause |
| GET | /standards/reference/governance-states | Supported governance states |
| GET | /standards/reference/verification-statuses | Supported verification statuses |

Write/create/review roles: ADMIN, ANALYST, OPERATOR can create; only ADMIN/ANALYST may review/publish.

---

## 4. Governance lifecycle

States: **DRAFT → UNDER_REVIEW → VERIFIED → PUBLISHED → SUPERSEDED / WITHDRAWN**

Allowed transitions:

| From | To |
|---|---|
| DRAFT | UNDER_REVIEW, WITHDRAWN |
| UNDER_REVIEW | VERIFIED, DRAFT, WITHDRAWN |
| VERIFIED | PUBLISHED, UNDER_REVIEW, WITHDRAWN |
| PUBLISHED | SUPERSEDED, WITHDRAWN, UNDER_REVIEW |
| SUPERSEDED | (none) |
| WITHDRAWN | (none) |

Only authorised reviewers (ADMIN / ANALYST) may advance a standard or edition to VERIFIED / PUBLISHED. Direct transitions that skip a state (e.g. DRAFT → PUBLISHED) are rejected with 422.

`verification_status` (`unverified` / `verified`) is recorded separately from governance status and records whether the source document has been source-checked. An unverified clause must not be presented as an authoritative limit.

---

## 5. Connection to suitability

`ApplicationRequirement` carries an optional `standard_clause_id`. When set:

- The requirement is traceable to standard → edition → clause.
- Suitability assessment output includes `standard_id`, `standard_edition`, `standard_clause` for each requirement assessment.
- Assessment reports (PDF) list the standard and clause next to each requirement result.
- Report `input_snapshot` stores the full standard detail per requirement for reproducibility.

Existing free-text `test_standard` on requirements is preserved for backward compatibility; the structured clause link takes precedence when present.

---

## 6. Frontend

- **Standards Library** (`/standards`): searchable, filterable list of standards with governance status and source verification.
- **Standard detail** (`/standards/{id}`): standard metadata, editions table, governance status.
- **Create standard** (`/standards/new`): form to register a new standard.

The governance review UI form (verify/publish buttons) is deferred; transitions are available through the API.

---

## 7. Verification

- 11 backend tests in `app/tests/test_standards.py` cover CRUD, duplication (409), organisation scoping, cross-tenant isolation (404), role-based access (VIEWER rejected → 403), governance transitions, invalid transitions (422), and reference metadata.
- All 16 standards endpoints classified PASS in `docs/product/MASTER_API_VERIFICATION_REPORT.md`.
- Frontend typecheck, ESLint and production build pass.

---

## 8. Known gaps / deferred

- Standards review (verify/publish) UI form — available via API; UI deferred.
- Clause edit UI — available via API; UI deferred.
- Linking an existing requirement to a clause from the suitability UI — available via API; UI deferred.
- Automated OpenAPI contract test — recommended addition.
