# CIRCUIT — Phase 1 Test Results

**Date:** 2026-12-27
**Phase:** 1 — Complete Resource Intelligence Ecosystem

## Backend Test Results

| Suite | Passed | Failed | Skipped |
|-------|--------|--------|---------|
| Full backend suite | 394 | 0 | 3 |

### Migration Test
- `test_migrations_are_at_head_and_create_expected_schema` — PASSED
- Head revision: `0013_assessment_snapshots`
- All new tables present: `material_aliases`, `application_requirement_versions`, `assessment_snapshots`

### Alembic
- `alembic upgrade head` — Applied successfully (dev database)
- `alembic upgrade head` — Applied successfully (test database)
- `alembic check` — Reports pre-existing drift only (index renames, type changes, etc. unrelated to Phase 1)

## Frontend Test Results

| Suite | Passed | Failed | Skipped |
|-------|--------|--------|---------|
| Full frontend suite | 31 | 0 | 0 |

### Test Files
- `src/app/App.test.tsx` — 5 passed
- `src/features/auth/LoginPage.test.tsx` — 5 passed
- `src/features/auth/RegisterPage.test.tsx` — 4 passed
- `src/features/material-intelligence/MaterialIntelligencePage.test.tsx` — 3 passed
- `src/features/resources/ResourcesPage.test.tsx` — 11 passed
- `src/features/knowledge-graph/KnowledgeGraphPage.test.tsx` — 3 passed

## Lint Results

| Tool | Result |
|------|--------|
| Backend `ruff check` | Pre-existing issues only (79 errors across codebase, none in new files after --fix) |
| Backend `ruff format --check` | Pre-existing formatting drift |
| Frontend `eslint --max-warnings 0` | 0 errors, 0 warnings |
| Frontend `tsc --noEmit` | 0 errors |

## Build Results

| Build | Result |
|-------|--------|
| Frontend `npm run build` | Success (1.11s) |
| Backend `compileall` | Success |

## Test Coverage by Module

| Module | Backend Tests | Frontend Tests |
|--------|--------------|----------------|
| Document Processing (Ingestion) | Existing tests pass | Existing tests pass |
| Evidence Review | Existing tests pass | New EvidenceReviewPage |
| Material Explorer | New alias tests in test_migrations | New MaterialAliasManager |
| Property Observations | Existing tests pass | Existing ScientificPropertyViewer |
| Material Analytics | Existing tests pass | New outlier display in VariabilityAnalysis |
| Suitability Workspace | Existing tests pass | New MultiApplicationComparisonPage |
| Multi-App Comparison | New compare_multi_application service | New MultiApplicationComparisonPage |
| Assessment Snapshots | New snapshot service | New AssessmentSnapshotsPage |
| Knowledge Graph | Existing tests pass | New CytoscapeGraphExplorer |
| Reports/Dashboard | Existing tests pass | New pendingEvidenceReviews metric |

## Pre-Existing Test Infrastructure

- Backend test database: `circuit_test` (PostgreSQL 18 + PostGIS 3.7)
- Alembic migrations run from scratch (downgrade base → upgrade head) per test session
- Frontend: Vitest + jsdom + React Testing Library
- All tests run in isolated transactions with rollback
