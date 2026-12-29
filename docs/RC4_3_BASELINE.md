# CIRCUIT RC4.3 — BASELINE REPORT

**Date:** 2024-01-XX  
**Branch:** `ml-working`  
**Commit:** `3d4fed8` - Complete ML intelligence validation and reference governance  
**Environment:** Development (macOS)

## Executive Summary

CIRCUIT is a multi-module industrial circular economy platform spanning document intelligence, compliance, materials, network, exchange, transactions and machine learning. The user reports systematic failures across document upload → extraction → evidence → assessment propagation, compliance CRUD operations (standards, obligations, authorities, sources), and network pages not updating with real-time data.

This baseline establishes the current state before comprehensive repair.

## System State

### Git Status
- Branch: `ml-working`
- HEAD: `3d4fed8`
- Working tree: 108 modified files, 15 untracked files
- Status: **Uncommitted changes from prior RC4 work**

### Services Running

| Service | Status | PID | Details |
|---------|--------|-----|---------|
| Backend (FastAPI) | ✅ Running | 30125 | uvicorn on 127.0.0.1:8000 |
| Redis | ✅ Running | 58087 | Port 6379 |
| Workers | ✅ Running | Multiple | Background job processing |
| Frontend (Vite) | ✅ Running | 41125 | Dev server |
| PostgreSQL | ✅ Running | - | Local instance, database: circuit_dev |

### Database State

**Database:** `circuit_dev`  
**User:** `circuit_app` / `circuit_app_dev`  
**Migration User:** `circuit_migrator`

**Key Counts (baseline snapshot):**
```sql
industrial_documents: 38 rows
ingestion_jobs: TBD
extraction_results: TBD
evidence_records: TBD
material_profiles: TBD
material_property_observations: TBD
standards: TBD
standard_editions: TBD
standard_clauses: TBD
regulatory_authorities: TBD
regulatory_sources: TBD
policy_obligations: TBD
organisations: TBD
facilities: TBD
supply_listings: TBD
demand_listings: TBD
orders: TBD
```

### Prior RC4 Work Completed

According to `RC4_MODULE_EVIDENCE_REPORT.md`:

**WORKING (verified):**
1. Organisation verification workflow
2. Standards/clauses CRUD with commit() fixes
3. Compliance/Policy full workflow (authorities, sources, documents, clauses, obligations, applicability rules, profiles)
4. Knowledge Graph (facilities, processes, resource flows) with commit() fixes
5. Exchange/Matching (supply/demand listings, match runs, decisions)
6. Commercial (quotes, orders, fulfilment, transporters, vehicles, shipments, loads, buyer receipts)
7. Intelligence (forecasts, recommendations, quality profiles, predictions, suitability)
8. Frontend test suite (55 tests passing)
9. API enum validation (422 for invalid enums)

**PARTIALLY WORKING:**
1. Document ingestion - job completes but zero downstream records persisted (materials, properties, evidence)

**NOT VERIFIED:**
1. Browser E2E (Playwright) - no tests exist

**NOT WORKING (per user report):**
- Document → material detection → property extraction → evidence → assessment propagation
- Standards creation
- Obligation creation
- Authority registration
- Source registration
- Assessment creation
- Network pages not updating

## Database Schema Overview

### Document & Ingestion
- `industrial_documents` - uploaded files (38 existing)
- `ingestion_jobs` - processing jobs
- `extraction_results` - OCR and extraction output
- `evidence_records` - extracted evidence
- `extracted_materials` - detected materials
- `material_property_observations` - extracted properties

### Materials & Evidence
- `material_profiles` - canonical material definitions
- `material_property_definitions` - property schemas
- `material_property_observations` - actual measurements
- `evidence_records` - source evidence with provenance

### Compliance
- `standards` - regulatory standards
- `standard_editions` - versions
- `standard_clauses` - clauses
- `regulatory_authorities` - issuing bodies
- `regulatory_sources` - regulatory documents
- `policy_documents` - policy documents
- `policy_obligations` - requirements
- `applicability_rules` - applicability logic
- `compliance_assessments` - assessment results

### Network
- `organisations` - registered entities
- `facilities` - industrial sites
- `industrial_processes` - facility processes
- `resource_flows` - material flows
- `graph_nodes` - knowledge graph nodes
- `graph_relationships` - knowledge graph edges

### Exchange & Commercial
- `supply_listings` - available supply
- `demand_listings` - demand requests
- `match_results` - matching engine output
- `quote_requests` - RFQs
- `offer_revisions` - offers
- `orders` - confirmed orders
- `order_status_history` - state transitions

### Fulfilment
- `transporters` - logistics providers
- `vehicles` - transport vehicles
- `shipments` - shipment records
- `loads` - shipment loads
- `custody_events` - custody chain
- `buyer_receipts` - delivery confirmations

### Intelligence
- `material_quality_anomalies` - detected anomalies
- `prediction_records` - ML predictions
- `material_application_suitability` - suitability assessments
- `data_drift_records` - model drift tracking
- `resource_recovery_opportunities` - circular economy opportunities

## Known Issues from Prior RC4 Work

### Document Extraction Pipeline
**Issue:** Job reaches COMPLETED state but zero downstream records persisted.

**Evidence from RC4_MODULE_EVIDENCE_REPORT.md:**
- Steel slag PDF (88 pages, 24.6 MB) processed successfully
- OCR completed: 87 non-empty pages
- Material detection: 2 candidates (STEEL SLAG conf 0.8, Lime conf 0.8)
- Property extraction: 593 measurement candidates
- **Result:** 0 evidence_records, 0 extracted_materials, 0 material_property_observations

**Root cause:** `_persist_package` in `extraction_service.py` sets `job_id=None` and persists only summary/candidates.

### Repository Commit Issues (FIXED in prior RC4)
Multiple services used `flush()` instead of `commit()`, causing 201/200 responses with rolled-back data:
- ✅ Fixed: `standard_repository.py`
- ✅ Fixed: 6 Knowledge Graph services
- ✅ Fixed: `order_service.py`

### Enum Validation Issues (FIXED in prior RC4)
Invalid enum values caused 500 errors instead of 422:
- ✅ Fixed: Policy schemas use `Literal[]` types
- ✅ Fixed: Vehicle schema uses `VehicleType` enum

## User-Reported Issues (RC4.3 Scope)

### 1. Document Upload Pipeline
**Report:** "After uploading document the extraction and detection of all the materials then getting added over their updating properties and updating things to be updated on the evidence and assessment page"

**Status:** Confirmed broken (see prior RC4 extraction pipeline issue)

### 2. Compliance Module CRUD
**Report:** "In compliance the standard create standard doesn't work, create obligation doesn't work, register authority doesn't work, register source doesn't work, new assessment create obligation doesn't work"

**Status:** Contradicts prior RC4 verification which showed these working. Requires reproduction.

### 3. Network Module Updates
**Report:** "In network panel also nothing gets updated"

**Status:** Real-time update propagation issue. Requires reproduction.

## API Endpoint Inventory

### Document Ingestion
- `POST /ingestion/documents` - Upload document
- `GET /ingestion/jobs/{id}` - Job status
- `GET /ingestion/jobs/{id}/stages` - Processing stages
- `POST /ingestion/jobs/{id}/start-extraction` - Start extraction
- `GET /extraction/results/{id}` - Extraction results

### Materials
- `GET /materials` - List materials
- `GET /materials/{id}` - Material detail
- `GET /materials/{id}/quality-profile` - Quality profile
- `GET /materials/{id}/quality-history` - Historical data

### Evidence
- `GET /evidence` - List evidence
- `GET /evidence/{id}` - Evidence detail
- `POST /evidence/{id}/review` - Review evidence

### Standards & Compliance
- `POST /standards` - Create standard
- `POST /standards/{id}/editions` - Create edition
- `POST /standards/{id}/editions/{ed}/clauses` - Create clause
- `POST /policy/authorities` - Register authority
- `POST /policy/sources` - Register source
- `POST /policy/obligations` - Create obligation
- `POST /policy/compliance-profiles/organisation` - Create assessment

### Network
- `POST /knowledge-graph/facilities` - Create facility
- `PATCH /knowledge-graph/facilities/{id}` - Update facility (405 - not implemented)
- `GET /knowledge-graph/nodes` - List nodes
- `POST /knowledge-graph/traverse` - Traverse graph

### Exchange
- `POST /listings/supply` - Create supply listing
- `POST /listings/demand` - Create demand listing
- `POST /matches/run` - Run matching
- `GET /matches/recommended` - Get matches

## Frontend Module Structure

**Workspace Structure:**
- `/overview` - Dashboard
- `/resources` - Documents & Evidence
- `/materials` - Material intelligence
- `/compliance` - Standards & compliance (NOTE: routes use `/policy` and `/standards` endpoints)
- `/network` - Organisations & facilities
- `/exchange` - Supply & demand
- `/transactions` - Orders & quotes
- `/fulfilment` - Logistics & shipments
- `/intelligence` - Analytics & ML

## Test Coverage

### Backend Tests
**Status:** Not run in baseline (requires investigation)

### Frontend Tests (Vitest)
**Status:** ✅ 55 tests passing (verified in prior RC4)
- 9 test files
- Component tests with mocked services
- No integration or E2E tests

### E2E Tests (Playwright)
**Status:** ❌ No tests exist
- Playwright 1.66.1 installed
- Chromium available
- No test suite implemented

## Configuration Files

### Backend
- `.env` - Environment variables (DATABASE_URL, Redis, etc.)
- `alembic.ini` - Database migrations
- `app/core/config.py` - Application config

### Frontend
- `package.json` - Dependencies and scripts
- `vite.config.ts` - Build configuration
- `tailwind.config.js` - Styling
- `tsconfig.json` - TypeScript config

## Next Steps (Phase 0 Continuation)

1. ✅ Establish baseline (this document)
2. ⏭️ Reproduce each reported failure with exact API calls
3. ⏭️ Capture browser network requests for frontend failures
4. ⏭️ Inspect database state before/after each operation
5. ⏭️ Create RC4_3_FAILURE_REPRODUCTION.md
6. ⏭️ Create RC4_3_API_FRONTEND_CONTRACT_MAP.md

## Preservation Commitments

As per mission requirements:
- ✅ No commits or pushes
- ✅ No database dropping or resetting
- ✅ Preserve all existing modified and untracked files
- ✅ All prior RC4 working functionality to be preserved

---

**Baseline established:** Ready for failure reproduction phase.
