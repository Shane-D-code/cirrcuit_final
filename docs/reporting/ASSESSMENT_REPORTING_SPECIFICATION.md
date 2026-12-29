# CIRCUIT Assessment Reporting Specification

**Module:** Reporting (Phase 6)  
**Status:** IMPLEMENTED / TESTED  
**Backend tests:** `app/tests/test_reporting.py` (6 tests, all passing)  
**Frontend:** Reports page (`/reports`) — list, generate, download  
**API:** 5 endpoints under `/api/v1/reports`

---

## 1. Purpose

CIRCUIT generates professional, evidence-based assessment PDF reports from **real suitability assessment records**. No report is ever generated from hardcoded or demonstration values. Every report is organisation-scoped and preserves the exact inputs and rule versions used, so it remains reproducible.

This specification does **not** claim certification, formal regulatory approval, or production readiness without deployment evidence.

---

## 2. Data model: `assessment_reports`

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| material_profile_id | UUID FK | assessed material profile |
| application_id | UUID FK | assessed application |
| suitability_assessment_id | UUID FK | the assessment the report is based on |
| organisation_id | UUID FK | owning organisation |
| report_version | Integer | version (default 1) |
| title | String(255) | report title |
| status | String(32) | `PENDING` / `GENERATED` / `FAILED` |
| storage_key | String(512) | object-storage key for the PDF |
| sha256_checksum | String(64) | PDF integrity checksum |
| input_snapshot | JSONB | exact assessment inputs + rule versions |
| generated_at | DateTime | when generated |
| generated_by_user_id | UUID FK | who generated it |
| created_at / updated_at | DateTime | audit timestamps |

---

## 3. API endpoints

| Method | Path | Purpose | Auth |
|---|---|---|---|
| POST | /reports | Generate a report PDF for a profile + application | authenticated |
| GET | /reports | List the organisation's reports (paginated, filterable) | authenticated |
| GET | /reports/{id} | Get report metadata | authenticated (org-scoped) |
| PATCH | /reports/{id} | Update report title | authenticated (org-scoped) |
| GET | /reports/{id}/download | Download the PDF | authenticated (org-scoped) |

Cross-organisation access returns 404.

## 4. Report generation flow

1. User selects a material profile and an industrial application for which a suitability assessment has been run.
2. The service loads the most recent suitability assessment and its per-requirement assessments.
3. For each requirement it resolves the linked standard clause (standard → edition → clause) and the supporting observation + evidence record.
4. It builds an `input_snapshot` containing the profile, application, assessment result, and every requirement with its standard detail, outcome, observed value and evidence reference.
5. It renders a PDF with reportlab:
   - CIRCUIT header, assessment summary (outcome, score, sector, assessed at)
   - Summary / recommendation / further testing required
   - Requirement-level results table: requirement, standard / clause, outcome, comparability, observed value, evidence reference
   - Evidence and limitations section
   - Generated timestamp and "No automatic certification" notice
6. The PDF is stored (organisation-scoped key, SHA-256 checksummed) and an `assessment_reports` row is created with status `GENERATED`.

## 5. Reproducibility (Requirement 9.4)

A report remains reproducible after observation updates, observation supersession, standard edition changes, requirement changes and material ontology updates because:

- The `input_snapshot` JSONB stores the exact assessment inputs and rule versions at generation time.
- Standard editions and clauses are versioned; a PUBLISHED edition that is later SUPERSEDED is retained, and historical reports reference the edition that was applied.
- The stored PDF bytes and checksum are retained, so the exact document can be re-delivered.

Historical assessments are **not** silently altered when a standard changes.

## 6. PDF contents

- **Assessment summary**: material profile, profile type, application (code + name), industrial sector, overall outcome, overall score, assessment status, assessed at.
- **Summary / recommendation / further testing required** (from the assessment).
- **Requirement-level results table**: requirement name, standard / clause (e.g. `ASTM C618 · 5.2.1`), outcome, comparability grade, observed value + unit, evidence reference.
- **Evidence and limitations**: traceability statement; unverified values are not presented as verified; missing evidence reported as evidence missing; no invented scientific thresholds; no formal regulatory or certification decision claimed.

## 7. Access and security

- Reports are organisation-scoped: a user can only list/get/download reports belonging to their organisation.
- Cross-organisation access returns 404.
- PDFs are stored outside the frontend tree and addressed by UUID key only; no static route exposes them.
- `Cache-Control: private, no-store` and `X-Content-Type-Options: nosniff` on download.

## 8. Frontend

- **Reports page** (`/reports`): list of reports with status, generated date, and PDF download; generate form (select material profile + application, optional title).
- **Generate report** from the Application Suitability page: after running an assessment, a "Generate report" button creates a report for the current profile + application.

## 9. Known gaps / deferred

- CSV or spreadsheet export of structured property data — deferred; PDF is the primary export.
- In-UI report version comparison — `input_snapshot` is preserved; the comparison UI is not yet built.
- Automated OpenAPI contract test for report endpoints — recommended addition.

## 10. Verification

- 6 backend tests in `app/tests/test_reporting.py` cover generate/list/get/download, input snapshot reproducibility, cross-tenant isolation (404), report-not-found (404), report-requires-assessment (404), and unauthenticated rejection (401).
- PDF download verified to start with `%PDF` and exceed 1000 bytes.
- Frontend typecheck, ESLint and production build pass.
