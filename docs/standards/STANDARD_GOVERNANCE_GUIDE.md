# CIRCUIT Standard Governance Guide

**Module:** Standards Intelligence (Phase 5)  
**Status:** IMPLEMENTED / TESTED  
**Audience:** Organisation administrators, analysts, technical reviewers

---

## 1. Purpose

This guide explains how standards, editions and clauses are governed in CIRCUIT so that every suitability-assessment conclusion remains traceable to a source standard and clause, and so that historical assessments stay reproducible when a standard changes.

No standard limits or clause references are invented. Where the authoritative source is unavailable, the rule is recorded as `verification_status = "unverified"` and must not be treated as an authoritative limit.

---

## 2. Governance states

| State | Meaning |
|---|---|
| **DRAFT** | Initial state; visible but not authoritative. |
| **UNDER_REVIEW** | Submitted for review by an authorised reviewer. |
| **VERIFIED** | Reviewed; content checked but not yet published for use. |
| **PUBLISHED** | Authoritative; may be linked to requirements and used in assessments. |
| **SUPERSEDED** | Replaced by a newer edition; retained so historical assessments stay reproducible. |
| **WITHDRAWN** | Removed from use; retained for audit history. |

## 3. Allowed transitions

| From | Allowed to |
|---|---|
| DRAFT | UNDER_REVIEW, WITHDRAWN |
| UNDER_REVIEW | VERIFIED, DRAFT, WITHDRAWN |
| VERIFIED | PUBLISHED, UNDER_REVIEW, WITHDRAWN |
| PUBLISHED | SUPERSEDED, WITHDRAWN, UNDER_REVIEW |
| SUPERSEDED | (none — terminal) |
| WITHDRAWN | (none — terminal) |

Transitions that skip a state (for example DRAFT → PUBLISHED) are rejected.

## 4. Who may do what

| Action | Allowed roles |
|---|---|
| Create a standard / edition / clause | ADMIN, ANALYST, OPERATOR |
| Review / publish (advance to VERIFIED / PUBLISHED) | ADMIN, ANALYST only |
| Read global reference standards | All authenticated users |
| Read organisation-scoped standards | Members of that organisation only |
| Update / delete | ADMIN, ANALYST, OPERATOR (owner organisation) |

## 5. Verification status vs governance status

Two independent attributes:

- **Governance status** (`status`): the lifecycle state above.
- **Verification status** (`verification_status`): `unverified` or `verified`. Records whether the source document has been checked against the authoritative standard.

A clause may be PUBLISHED but still `unverified` if the source has not been checked. Such clauses must not be presented as authoritative limits.

## 6. Standard versioning and supersession

- Multiple editions of a standard are supported (e.g. `ASTM C618` editions `2021`, `2021a`).
- Each edition has publication, effective and withdrawal dates.
- An edition may `supersede` a previous edition, recorded via `supersedes_edition_id`.
- When a standard changes, historical assessments are **not** silently altered: each assessment report stores its `input_snapshot` (the exact standard, edition and clause versions applied at generation time).

## 7. Linking standards to suitability

1. Create or select a standard.
2. Create an edition (with effective/withdrawal dates).
3. Create clauses within the edition, each carrying the structured requirement (property, unit, min/max, test method, conditions).
4. When creating or updating an application requirement, set `standard_clause_id` to the chosen clause.
5. Run a suitability assessment — each requirement assessment reports the standard, edition and clause.
6. Generate a report — the PDF lists standard + clause per requirement, and the report's `input_snapshot` preserves them for reproducibility.

## 8. Source verification

Do not copy copyrighted standards content without appropriate rights. The `source_reference` field should record where the clause text was obtained. Where the actual standard is unavailable, mark the clause `verification_status = "unverified"` and create a review requirement.

## 9. API reference

Governance transitions: `POST /standards/{id}/review` and `POST /standards/{standard_id}/editions/{edition_id}/review`, with body `{ "status": "PUBLISHED", "review_notes": "..." }`. Only ADMIN / ANALYST may call these.

Reference data: `GET /standards/reference/governance-states` and `GET /standards/reference/verification-statuses`.

## 10. Known gaps

- Standards review (verify/publish) UI form — available via API; the Standards detail page documents the restriction.
- Bulk import of clauses from a source document — deferred; clauses are created individually via the API.
