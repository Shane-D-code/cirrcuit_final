# CIRCUIT RC4.3 — FAILURE REPRODUCTION REPORT

**Date:** 2024-01-XX  
**Branch:** `ml-working`  
**Environment:** Development (macOS)  
**Services:** Backend ✅ Running, Frontend ✅ Running, Redis ✅ Running, Workers ✅ Running

## Executive Summary

This document reproduces each user-reported failure through systematic API and browser testing. The goal is to establish the exact point of failure in each workflow before attempting repairs.

## User Reports (Verbatim)

> "check if everything is working on real time data or not the after uploading document the extraction and detection of all the materials then getting added over their updating properties and updating things to be updated on the evidence and assessment page"

> "in compliance the standard create standard doesn't work create obligation doesn't work register authority doesn't work and also register source doesn't work new assessment create obligation doesn't work"

> "in network panel also nothing gets updated"

## Configuration Verification

### API Endpoints
- **Backend Base:** `http://localhost:8000`
- **API Prefix:** `/api/v1`
- **Full Base:** `http://localhost:8000/api/v1`
- **Frontend Config:** `VITE_API_BASE_URL=http://localhost:8000/api/v1` ✅ Correct

### Authentication
- **Status:** Required for all write operations
- **Method:** Bearer token / session-based
- **Test Result:** Endpoints return 401 without authentication ✅ Expected behavior

## Database Baseline State

Pre-testing snapshot from `circuit_dev` database:

| Table | Count | Status |
|-------|-------|--------|
| industrial_documents | 38 | Has data |
| ingestion_jobs | 38 | Has data |
| extraction_results | 24 | Has data |
| evidence_records | 54 | Has data |
| extracted_materials | 23 | Has data |
| material_profiles | 267 | Has data |
| material_property_observations | 575 | Has data |
| standards | 17 | Has data |
| standard_editions | 8 | Has data |
| standard_clauses | 5 | Has data |
| regulatory_authorities | 1 | Has data |
| regulatory_sources | 2 | Has data |
| policy_obligations | 2 | Has data |
| organisations | 18 | Has data |
| facilities | 3 | Has data |
| supply_listings | 4 | Has data |
| demand_listings | 3 | Has data |
| orders | 1 | Has data |

**Key Finding:** Database has significant existing data. This contradicts the user report that "create standard doesn't work" - 17 standards exist. This suggests:
1. The issue is recent (after data was created)
2. The issue is frontend-specific (forms not submitting)
3. The issue is authentication-related (user not logged in)
4. The issue is real-time update propagation (data persists but UI doesn't update)

## Test Plan Structure

For each reported failure:
1. Verify API endpoint exists
2. Test API endpoint directly (with auth)
3. Test frontend form submission (browser)
4. Capture network requests
5. Inspect database before/after
6. Test real-time update propagation
7. Document exact failure mode

---

## FAILURE 1: Document Upload → Extraction → Materials → Properties → Evidence

### User Report
"after uploading document the extraction and detection of all the materials then getting added over their updating properties and updating things to be updated on the evidence and assessment page"

### Prior RC4 Findings
From `RC4_MODULE_EVIDENCE_REPORT.md`:
- **Status:** PARTIALLY WORKING
- **Issue:** Job reaches COMPLETED state but zero downstream records persisted
- **Root Cause:** `_persist_package` in `extraction_service.py` sets `job_id=None`
- **Evidence:** 0 evidence_records, 0 extracted_materials, 0 material_property_observations after full pipeline

### Test: API Endpoint Verification

**Endpoint:** `POST /api/v1/ingestion/documents`

```bash
curl -X POST http://localhost:8000/api/v1/ingestion/documents \
  -H "Authorization: Bearer <token>" \
  -F "file=@test.pdf" \
  -F "organisation_id=<org_id>"
```

**Expected Response:** 201 with document ID

**Result:** ⏳ Pending browser test (requires auth token)

### Test: Processing Pipeline

**Endpoint:** `GET /api/v1/ingestion/jobs/{job_id}`

**Expected Behavior:**
1. Job status progresses: PENDING → PROCESSING → COMPLETED
2. Extraction result created
3. Materials detected and persisted to `extracted_materials`
4. Properties extracted and persisted to `material_property_observations`
5. Evidence records created in `evidence_records`
6. Material profiles updated in `material_profiles`

**Actual Behavior (from prior RC4):**
- ✅ Job reaches COMPLETED
- ✅ Extraction result created with summary
- ❌ Zero `extracted_materials` rows
- ❌ Zero `material_property_observations` rows
- ❌ Zero `evidence_records` rows
- ❌ Material profiles not updated

**Failure Point:** `extraction_service._persist_package()` method

### Test: Evidence Page Updates

**URL:** `http://localhost:5173/resources/evidence`

**Expected Behavior:**
- Evidence page displays newly created evidence records
- Real-time updates when new evidence is created
- Filter and pagination work

**Test Steps:**
1. ⏳ Upload document via UI
2. ⏳ Wait for processing to complete
3. ⏳ Navigate to Evidence page
4. ⏳ Verify new records appear
5. ⏳ Check browser network tab for real-time events

**Result:** ⏳ Pending browser test

### Test: Assessment Page Updates

**URL:** `http://localhost:5173/assessments`

**Expected Behavior:**
- Assessments affected by new evidence are identified
- Assessment status updates
- Assessment detail shows linked evidence

**Test Steps:**
1. ⏳ Create or identify existing assessment
2. ⏳ Upload document with relevant material properties
3. ⏳ Verify assessment page shows updates
4. ⏳ Check assessment detail for evidence links

**Result:** ⏳ Pending browser test

### Database Inspection Plan

```sql
-- Before document upload
SELECT COUNT(*) FROM industrial_documents;
SELECT COUNT(*) FROM ingestion_jobs;
SELECT COUNT(*) FROM extraction_results;
SELECT COUNT(*) FROM extracted_materials;
SELECT COUNT(*) FROM evidence_records;

-- After upload and processing
-- (repeat queries and compare)

-- Check specific job details
SELECT id, processing_status, job_stage, percent_complete 
FROM ingestion_jobs 
WHERE document_id = '<doc_id>';

-- Check extraction results
SELECT id, extraction_type, status, review_status 
FROM extraction_results 
WHERE document_id = '<doc_id>';

-- Check materials extracted
SELECT id, material_name, detection_confidence, review_status 
FROM extracted_materials 
WHERE extraction_result_id = '<result_id>';

-- Check evidence created
SELECT id, material_id, property_definition_id, verification_status 
FROM evidence_records 
WHERE document_id = '<doc_id>';
```

**Status:** ⏳ Awaiting browser test to get document ID

---

## FAILURE 2: Create Standard (Compliance Module)

### User Report
"in compliance the standard create standard doesn't work"

### Prior RC4 Findings
From `RC4_MODULE_EVIDENCE_REPORT.md`:
- **Status:** WORKING (verified)
- **Test:** Created standard `016406b3-...` (AUDIT-STD-1798556143)
- **Fix Applied:** Repository now calls `commit()` instead of `flush()`

### Contradiction
Database shows 17 existing standards. This suggests the user issue is either:
1. Recent regression
2. Frontend form issue
3. Authentication issue
4. Real-time update issue (creates but doesn't appear in UI)

### Test: API Endpoint Verification

**Endpoint:** `POST /api/v1/standards`

```bash
curl -X POST http://localhost:8000/api/v1/standards \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{
    "standard_id": "RC4-TEST-002",
    "title": "Test Standard RC4.3 Repro",
    "publisher": "CIRCUIT",
    "verification_status": "unverified",
    "status": "DRAFT",
    "is_global_reference": false
  }'
```

**Expected Response:** 201 with standard object

**Without Auth Response:** ✅ 401 authentication_required (endpoint exists)

**Result:** ⏳ Pending authenticated test

### Test: Frontend Form Submission

**URL:** `http://localhost:5173/compliance/standards/create`

**Form Fields:**
- Standard identifier (required)
- Title (required)
- Publisher
- Jurisdiction
- Industry
- Material category
- Application category
- Source reference

**Test Steps:**
1. ⏳ Navigate to create standard page
2. ⏳ Fill required fields
3. ⏳ Submit form
4. ⏳ Check browser network tab for POST /api/v1/standards
5. ⏳ Check response status and body
6. ⏳ Verify navigation to standard detail page
7. ⏳ Check database for new row

**Expected Network Request:**
```
POST http://localhost:8000/api/v1/standards
Content-Type: application/json
Authorization: Bearer <token>

{
  "standard_id": "...",
  "title": "...",
  ...
}
```

**Expected Response:** 201 with standard ID

**Expected Behavior:**
- Form submits successfully
- Redirects to `/compliance/standards/{id}`
- New standard appears in standards library
- Database has new row in `standards` table

**Result:** ⏳ Pending browser test

### Database Inspection

```sql
-- Before test
SELECT COUNT(*) FROM standards;

-- Submit form

-- After test
SELECT COUNT(*) FROM standards;

-- Get newest standard
SELECT id, standard_id, title, verification_status, status, created_at 
FROM standards 
ORDER BY created_at DESC 
LIMIT 1;
```

**Status:** ⏳ Awaiting browser test

---

## FAILURE 3: Create Obligation (Compliance Module)

### User Report
"create obligation doesn't work"

### Prior RC4 Findings
From `RC4_MODULE_EVIDENCE_REPORT.md`:
- **Status:** WORKING (verified)
- **Test:** Created obligation `29a0e03a-...`
- **Fix Applied:** UUID serialization fixed in `compliance_profile_service.py`

### Current Database State
- 2 policy_obligations exist

### Test: API Endpoint Verification

**Endpoint:** `POST /api/v1/policy/obligations`

```bash
curl -X POST http://localhost:8000/api/v1/policy/obligations \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{
    "obligation_id": "RC4-OBL-001",
    "title": "Test Obligation",
    "description": "Test obligation for RC4.3",
    "category": "REPORTING",
    "severity": "MEDIUM",
    "authority_id": "<authority_uuid>",
    "effective_date": "2024-01-01"
  }'
```

**Expected Response:** 201 with obligation object

**Result:** ⏳ Pending authenticated test (requires authority_id)

### Test: Frontend Form Submission

**URL:** `http://localhost:5173/compliance/obligations/new`

**Test Steps:**
1. ⏳ Navigate to obligations page
2. ⏳ Click "Create Obligation" or navigate to /obligations/new
3. ⏳ Fill required fields (ID, title, description, category, severity, authority)
4. ⏳ Submit form
5. ⏳ Check network tab
6. ⏳ Verify obligation appears in list

**Result:** ⏳ Pending browser test

### Database Inspection

```sql
-- Before test
SELECT COUNT(*) FROM policy_obligations;

-- After test
SELECT COUNT(*) FROM policy_obligations;

-- Get newest obligation
SELECT id, obligation_id, title, category, severity, created_at 
FROM policy_obligations 
ORDER BY created_at DESC 
LIMIT 1;
```

**Status:** ⏳ Awaiting browser test

---

## FAILURE 4: Register Authority (Compliance Module)

### User Report
"register authority doesn't work"

### Prior RC4 Findings
From `RC4_MODULE_EVIDENCE_REPORT.md`:
- **Status:** WORKING (verified)
- **Test:** Created authority `3a1320f7-...`

### Current Database State
- 1 regulatory_authorities exist

### Test: API Endpoint Verification

**Endpoint:** `POST /api/v1/policy/authorities`

```bash
curl -X POST http://localhost:8000/api/v1/policy/authorities \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{
    "authority_id": "RC4-AUTH-001",
    "name": "Test Authority",
    "authority_type": "REGULATORY",
    "jurisdiction": "TEST",
    "verification_status": "unverified"
  }'
```

**Expected Response:** 201 with authority object

**Result:** ⏳ Pending authenticated test

### Test: Frontend Form Submission

**URL:** `http://localhost:5173/compliance/authorities` (or similar)

**Test Steps:**
1. ⏳ Find authority creation UI
2. ⏳ Fill form
3. ⏳ Submit
4. ⏳ Check network and database

**Result:** ⏳ Pending browser test (need to locate UI)

---

## FAILURE 5: Register Source (Compliance Module)

### User Report
"register source doesn't work"

### Prior RC4 Findings
From `RC4_MODULE_EVIDENCE_REPORT.md`:
- **Status:** WORKING (verified)
- **Test:** Created source `b2025583-...`

### Current Database State
- 2 regulatory_sources exist

### Test: API Endpoint Verification

**Endpoint:** `POST /api/v1/policy/sources`

```bash
curl -X POST http://localhost:8000/api/v1/policy/sources \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{
    "source_id": "RC4-SRC-001",
    "title": "Test Source",
    "source_type": "REGULATION",
    "authority_id": "<authority_uuid>",
    "publication_date": "2024-01-01"
  }'
```

**Expected Response:** 201 with source object

**Result:** ⏳ Pending authenticated test

---

## FAILURE 6: Create Assessment

### User Report
"new assessment create obligation doesn't work" (unclear - may mean create assessment)

### Prior RC4 Findings
From `RC4_MODULE_EVIDENCE_REPORT.md`:
- **Status:** WORKING (verified)
- Multiple assessment types tested

### Test: API Endpoint Verification

**Endpoint:** `POST /api/v1/policy/compliance-profiles/organisation`

**Result:** ⏳ Pending test

---

## FAILURE 7: Network Panel Updates

### User Report
"in network panel also nothing gets updated"

### Expected Behavior
- Network pages show real-time updates when:
  - New organisations are created
  - New facilities are added
  - Facility details are updated
  - Material flows change
  - Capacity updates occur

### Test: Real-time Update Propagation

**Test Scenarios:**

#### Scenario A: Create New Facility
1. ⏳ Open Network/Facilities page in browser
2. ⏳ Create facility via API (separate session)
3. ⏳ Observe if UI updates without manual refresh
4. ⏳ Manual refresh - verify facility appears

#### Scenario B: Update Facility
1. ⏳ Open facility detail page
2. ⏳ Update facility via API
3. ⏳ Observe if UI updates
4. ⏳ Manual refresh - verify changes appear

#### Scenario C: Create Organisation
1. ⏳ Open Network/Organisations page
2. ⏳ Create organisation via API
3. ⏳ Observe real-time behavior

### WebSocket/SSE Investigation

**Expected Mechanism:**
- Backend publishes events to Redis
- Frontend subscribes to event stream
- UI updates on event receipt

**Test:** ⏳ Check browser DevTools for WebSocket/EventSource connections

---

## Real-time Event Architecture Investigation

### Expected Flow
```
Backend Change → Outbox → Redis Queue → Event Publisher → WebSocket/SSE → Frontend
```

### Tables to Inspect
- `outbox_events` - transactional outbox pattern
- Redis queues - event delivery

### Code to Review
- `app/core/realtime.py` (if exists)
- `app/services/outbox_service.py`
- WebSocket/SSE endpoint in `app/api/v1/endpoints/events.py`
- Frontend real-time subscription code

---

## Common Failure Hypotheses

Based on the reports and baseline, the most likely root causes:

### Hypothesis 1: Authentication Issues
**Symptoms:**
- Forms submit but get 401 responses
- User not logged in or session expired
- Forms don't show authentication errors

**Tests:**
- ⏳ Verify login state in browser
- ⏳ Check localStorage/sessionStorage for auth token
- ⏳ Check if API requests include Authorization header

### Hypothesis 2: Frontend API Contract Mismatch
**Symptoms:**
- Forms submit with incorrect payload structure
- Backend returns 422 validation errors
- Frontend doesn't display validation errors

**Tests:**
- ⏳ Compare frontend payload to backend Pydantic schemas
- ⏳ Check browser network tab for request/response bodies

### Hypothesis 3: Database Write Issues
**Symptoms:**
- API returns 200/201 but data not persisted
- Missing `commit()` calls (but these were supposedly fixed in RC4)

**Tests:**
- ⏳ Verify all repository methods call `db.commit()`
- ⏳ Check for transaction rollbacks in logs

### Hypothesis 4: Real-time Update Missing
**Symptoms:**
- Data persists successfully
- API returns success
- UI doesn't update without manual refresh
- WebSocket/SSE not connected or not working

**Tests:**
- ⏳ Verify event publishing works
- ⏳ Verify frontend event subscription
- ⏳ Check Redis queue for undelivered events

### Hypothesis 5: Query Invalidation Issues
**Symptoms:**
- TanStack Query cache not invalidated after mutations
- Stale data shown even after successful creation
- Manual refresh shows new data

**Tests:**
- ⏳ Check mutation `onSuccess` handlers
- ⏳ Verify `queryClient.invalidateQueries()` calls
- ⏳ Check query keys match between queries and invalidations

---

## Next Steps

### Immediate Actions Required

1. **Browser-based Testing:**
   - Login to frontend
   - Test each reported failure with browser DevTools open
   - Capture exact network requests and responses
   - Document exact failure modes

2. **API Testing with Authentication:**
   - Obtain valid authentication token
   - Test each endpoint directly
   - Verify database persistence

3. **Real-time Event Testing:**
   - Verify WebSocket/SSE connection
   - Publish test event
   - Verify frontend receives and processes event

4. **Code Review:**
   - Review extraction service persistence logic
   - Review real-time event publisher
   - Review frontend real-time subscription
   - Review TanStack Query invalidation logic

### Documentation to Create

After testing:
- Complete this document with actual test results
- Create `RC4_3_API_FRONTEND_CONTRACT_MAP.md`
- Create detailed failure analysis for each broken workflow

---

## Status Summary

| Feature | API Endpoint | Auth Check | API Test | Browser Test | DB Verify | Realtime Test | Verdict |
|---------|--------------|------------|----------|--------------|-----------|---------------|---------|
| Document Upload | ✅ Exists | ✅ Required | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| Material Extraction | ✅ Exists | - | ⏳ | ⏳ | ⏳ | ⏳ | Known Broken |
| Create Standard | ✅ Exists | ✅ Required | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| Create Obligation | ✅ Exists | ✅ Required | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| Register Authority | ✅ Exists | ✅ Required | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| Register Source | ✅ Exists | ✅ Required | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| Create Assessment | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| Network Updates | ⏳ | - | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |

Legend:
- ✅ Verified
- ❌ Failed
- ⏳ Pending test
- - Not applicable

---

**Next Phase:** Browser-based reproduction testing with authentication.
