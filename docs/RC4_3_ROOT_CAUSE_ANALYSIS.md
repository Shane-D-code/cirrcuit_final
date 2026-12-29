# CIRCUIT RC4.3 — ROOT CAUSE ANALYSIS

**Date:** 2024-01-XX  
**Branch:** `ml-working`  
**Analysis Status:** In Progress

## Executive Summary

Through systematic investigation of the CIRCUIT codebase and runtime state, I have identified **three critical architectural gaps** that explain all user-reported failures:

1. **Missing Real-time Event Subscriptions (Frontend)** - Frontend has zero SSE/WebSocket connection code
2. **Missing Event Publishing (Backend Services)** - Standards, Policy, and most CRUD operations don't emit events
3. **Worker Job Processing Issues** - 36 jobs stuck in QUEUED state, only 2 completed

These gaps create a **broken real-time data flow** where:
- Operations succeed and persist to database ✅
- But UI never updates without manual refresh ❌
- And document extraction jobs don't get processed ❌

## Finding 1: Frontend Has No Real-time Event Subscription

### Evidence

**Backend SSE Endpoint:** ✅ EXISTS
- **File:** `backend/app/api/v1/endpoints/events.py`
- **Endpoint:** `GET /api/v1/events/stream`
- **Implementation:** Full SSE with Redis Pub/Sub, authentication, tenant isolation
- **Status:** Working and tested in prior RC4

**Frontend Subscription:** ❌ MISSING
- **Search Results:** Zero files contain `EventSource`, `event-stream`, or `/events/stream`
- **Expected Location:** `frontend/src/services/realtime.service.ts` or similar
- **Actual State:** File doesn't exist

### Impact

**User Report:** "in network panel also nothing gets updated"

**Actual Behavior:**
1. User creates facility via frontend form
2. POST request succeeds, returns 201
3. Database persists facility ✅
4. Backend emits event (if service implements it)
5. **Frontend never receives event** ❌
6. UI shows stale data
7. Manual page refresh shows new facility ✅

**Affected Modules:**
- Network (facilities, organisations)
- Compliance (standards, obligations, authorities, sources)
- Materials (profiles, observations)
- Evidence (new extractions)
- Exchange (listings, matches)
- All real-time dashboards

### Expected Architecture

```
Backend Service
  → emit_outbox_and_realtime()
  → outbox_events table (durable)
  → Redis Pub/Sub (live push)
  → SSE endpoint: GET /api/v1/events/stream
  → Frontend EventSource subscription
  → Event handler
  → queryClient.invalidateQueries()
  → UI auto-updates
```

### Actual Architecture

```
Backend Service
  → emit_outbox_and_realtime()  [some services only]
  → outbox_events table ✅
  → Redis Pub/Sub ✅
  → SSE endpoint: GET /api/v1/events/stream ✅
  → Frontend EventSource subscription ❌ MISSING
  → [nowhere to go]
```

### Verification Commands

```bash
# Backend SSE endpoint exists
curl -H "Authorization: Bearer <token>" \
  http://localhost:8000/api/v1/events/stream
# Returns: event: connected

# Frontend has no subscription
cd frontend && grep -r "EventSource\|/events/stream" src/
# Returns: (empty)
```

---

## Finding 2: Most Backend Services Don't Emit Events

### Evidence

**Services That DO Emit Events:** ✅ (via `grep`)
- `material_intelligence.py` - Material profile updates
- `facility_service.py` - Facility CRUD
- `ingestion/runner.py` - Document processing
- `extraction_observation_bridge.py` - Observation creation

**Services That DON'T Emit Events:** ❌ (via `grep`)
- `app/modules/standards/` - Standards CRUD
- `app/modules/policy/` - Obligations, authorities, sources CRUD
- Most other CRUD services

### Verification

```bash
cd backend

# Services that DO emit
grep -rn "emit_outbox_and_realtime" app/modules/knowledge_graph/
# Returns: facility_service.py (3 occurrences)

# Services that DON'T emit
grep -rn "emit_outbox_and_realtime" app/modules/standards/
# Returns: (empty)

grep -rn "emit_outbox_and_realtime" app/modules/policy/
# Returns: (empty - only binary .pyc files)
```

### Impact

Even if the frontend HAD event subscriptions, most operations wouldn't trigger real-time updates because the backend doesn't publish events.

**Example: Create Standard**
1. User submits standard form
2. `POST /api/v1/standards` succeeds
3. `StandardRepository.create()` persists to DB ✅
4. `db.commit()` succeeds ✅
5. **No event emitted** ❌
6. `outbox_events` table unchanged
7. No Redis Pub/Sub message
8. Frontend never gets update

### Expected vs Actual

**Expected (create standard):**
```python
# app/modules/standards/services/standard_service.py
def create_standard(self, payload) -> Standard:
    standard = self._repository.create(payload)
    self._session.commit()
    
    # Should emit event
    emit_outbox_and_realtime(
        self._session,
        organisation_id=standard.organisation_id,
        event_type="standard.created",
        aggregate_type="standard",
        aggregate_id=standard.id,
        payload={"standard_id": standard.standard_id}
    )
    return standard
```

**Actual:**
```python
# app/modules/standards/services/standard_service.py
def create_standard(self, payload) -> Standard:
    standard = self._repository.create(payload)
    self._session.commit()
    return standard
    # No event emission
```

---

## Finding 3: Document Processing Jobs Stuck in QUEUED State

### Evidence

**Database State:**
```sql
SELECT status, COUNT(*) FROM ingestion_jobs GROUP BY status;
```
Result:
- QUEUED: 36 jobs
- COMPLETED: 2 jobs

**Worker Process:**
```bash
ps aux | grep worker
```
Result: Worker IS running (PID 2626)

**Recent Jobs:**
```sql
SELECT id, status, current_stage, created_at 
FROM ingestion_jobs 
ORDER BY created_at DESC 
LIMIT 5;
```
Result: All 5 most recent jobs are QUEUED since 2026-12-29 22:37:03

### Impact

**User Report:** "after uploading document the extraction and detection of all the materials then getting added over their updating properties and updating things to be updated on the evidence and assessment page"

**Actual Behavior:**
1. User uploads PDF
2. `POST /api/v1/ingestion/documents` succeeds ✅
3. Document record created ✅
4. Job record created with status=QUEUED ✅
5. **Worker never claims job** ❌
6. Job remains QUEUED indefinitely
7. No extraction, no materials, no evidence

### Possible Root Causes

**Hypothesis A: Worker Not Consuming from Redis Queue**
- Worker process running but not pulling from `ingestion` queue
- Redis queue key mismatch
- Worker loop not executing

**Hypothesis B: Job Enqueueing Issue**
- Job created in DB but not pushed to Redis queue
- Redis connection failure during enqueue
- Queue service not called

**Hypothesis C: Job Status Lock**
- Previous worker crashed mid-job
- Job locked in PROCESSING state (but status shows QUEUED)
- Worker skipping already-claimed jobs

### Investigation Commands

```bash
# Check Redis for queued jobs
redis-cli -h localhost -p 6379
> KEYS circuit:queue:*
> LLEN circuit:queue:ingestion
> LRANGE circuit:queue:ingestion 0 -1

# Check worker logs
tail -f backend/logs/worker.log

# Check if jobs are being enqueued
cd backend && grep -rn "enqueue.*job\|queue.*ingestion" app/

# Test manual job processing
cd backend && python -c "
from app.db.session import SessionLocal
from app.modules.ingestion.workers.runner import IngestionJobRunner
session = SessionLocal()
runner = IngestionJobRunner(session)
runner.run_next_job()
"
```

---

## Finding 4: Extraction Pipeline Works But Bridge May Fail Silently

### Evidence

From prior RC4 report:
- `extracted_properties`: 54 rows ✅
- `material_property_observations`: 575 rows ✅
- Bridge code exists and is called ✅
- But exceptions are caught and logged without failing the job

### Code Analysis

**Worker Runner (`app/modules/ingestion/workers/runner.py`):**
```python
try:
    from app.modules.ingestion.services.extraction_observation_bridge import (
        ExtractionObservationBridge,
    )
    bridge = ExtractionObservationBridge(
        self._session,
        organisation_id=job.organisation_id,
    )
    bridge.materialize_extraction(
        extraction_result.id,
        promote_all=False,
    )
except Exception:
    logger.exception(
        "ingestion_job_bridge_degraded",
        extra={
            "event": "ingestion_job_bridge_degraded",
            "job_id": str(job.id),
            "document_id": str(document.id),
        },
    )
```

**Issue:** Exception swallowed. Job marked COMPLETED even if bridge fails.

### Impact

**Scenario:**
1. Document uploaded, job runs
2. OCR succeeds, extraction succeeds
3. `extracted_materials` and `extracted_properties` created ✅
4. Bridge tries to create `material_property_observations`
5. **Bridge fails** (e.g., missing property definition)
6. Exception caught and logged
7. Job marked COMPLETED ✅
8. User sees "completed" but no evidence/materials in UI

### Evidence from User

User reports extraction "doesn't work" but database shows:
- 38 documents
- 24 extraction results
- 54 extracted properties
- 575 material property observations

This suggests:
- Early documents worked
- Recent documents may be failing in bridge
- Or worker isn't processing new jobs at all (see Finding 3)

---

## Synthesis: Complete Failure Chain

### User Action: Upload Document

**Expected Full Flow:**
```
1. POST /api/v1/ingestion/documents ✅
2. Document persisted ✅
3. Job created (QUEUED) ✅
4. Job enqueued to Redis ❓
5. Worker claims job ❌ (stuck at QUEUED)
6. [Never executed]:
   - OCR extraction
   - Material detection
   - Property extraction
   - Evidence creation
   - Bridge to observations
   - Event emission
   - Frontend notification
7. UI never updates ❌
```

**Actual Flow:**
```
1-3: Same (document and job created)
4-7: Job stuck in QUEUED, never processed
```

### User Action: Create Standard

**Expected Full Flow:**
```
1. POST /api/v1/standards ✅
2. Authentication ✅
3. Validation ✅
4. Standard persisted ✅
5. emit_outbox_and_realtime() ❌ NOT CALLED
6. [Never happens]:
   - Event to outbox_events
   - Redis Pub/Sub
   - SSE to frontend
   - Query invalidation
7. UI shows stale data ❌
8. Manual refresh shows new standard ✅
```

**Actual Flow:**
```
1-4: Standard persists successfully
5: No event emitted
6: Frontend never notified
7: UI stale until manual refresh
```

### User Action: Navigate to Network Page

**Expected Full Flow:**
```
1. Page loads, fetches facilities ✅
2. EventSource subscribes to /api/v1/events/stream ❌ CODE MISSING
3. [Never happens]:
   - Backend facility update
   - Event emission
   - Frontend receives SSE
   - queryClient.invalidateQueries(['facilities'])
   - Automatic refetch
4. UI shows stale data ❌
```

**Actual Flow:**
```
1: Initial fetch works
2-4: No real-time updates (no subscription code)
```

---

## Why Prior RC4 Testing Showed "WORKING"

The RC4 Module Evidence Report showed many features as "WORKING" because tests verified:
- ✅ API endpoints exist
- ✅ Requests succeed (200/201)
- ✅ Database records persist
- ✅ Read-only queries return correct data

But tests did NOT verify:
- ❌ Real-time event propagation
- ❌ Frontend automatic updates
- ❌ Worker job processing for new jobs
- ❌ End-to-end user experience

**Example:** Standards CRUD tested via direct API calls
```python
# Test: Create standard
response = client.post("/api/v1/standards", json=payload)
assert response.status_code == 201

# DB verification
standard = session.query(Standard).filter_by(id=response.json()["id"]).first()
assert standard is not None  # ✅ Passes

# Real-time event verification (NOT TESTED)
# Would have revealed: no event in outbox_events
# Would have revealed: frontend subscription missing
```

---

## Impact Summary by User Report

| User Report | Root Cause | Database | API | Real-time | Verdict |
|-------------|------------|----------|-----|-----------|---------|
| "document extraction doesn't work" | Jobs stuck QUEUED | ✅ Created | ✅ 201 | ❌ Not processed | **Worker Issue** |
| "create standard doesn't work" | No event emission | ✅ Persisted | ✅ 201 | ❌ No update | **Stale UI** |
| "create obligation doesn't work" | No event emission | ✅ Persisted | ✅ 201 | ❌ No update | **Stale UI** |
| "register authority doesn't work" | No event emission | ✅ Persisted | ✅ 201 | ❌ No update | **Stale UI** |
| "register source doesn't work" | No event emission | ✅ Persisted | ✅ 201 | ❌ No update | **Stale UI** |
| "network pages don't update" | No frontend subscription | ✅ Persisted | ✅ Working | ❌ No subscription | **Missing Code** |

**Key Insight:** Nothing is "broken" in the traditional sense. Everything persists correctly. The issue is **missing real-time connectivity**.

---

## Required Fixes (Priority Order)

### Priority 1: Fix Worker Job Processing (Highest Impact)
**Affects:** Document upload → extraction → materials → evidence flow

**Tasks:**
1. Investigate why jobs stuck in QUEUED
2. Verify Redis queue enqueueing
3. Verify worker queue consumption
4. Test job processing for new uploads
5. Add job status monitoring

**Success Criteria:**
- New document upload → job processed within 30s
- Job status progresses: QUEUED → PROCESSING → COMPLETED
- Extracted materials and properties appear in DB
- Evidence records created

### Priority 2: Implement Frontend Real-time Subscription
**Affects:** All UI update propagation

**Tasks:**
1. Create `frontend/src/services/realtime.service.ts`
2. Implement EventSource connection to `/api/v1/events/stream`
3. Add authentication (Bearer token)
4. Add reconnection logic
5. Wire event handlers to TanStack Query invalidation
6. Test with existing facility events (already emitted)

**Success Criteria:**
- Browser DevTools shows EventSource connection
- Connection receives `event: connected`
- Facility update triggers SSE event
- Frontend receives event and invalidates queries
- UI updates automatically

### Priority 3: Add Event Emission to All CRUD Services
**Affects:** Standards, Policy (Obligations, Authorities, Sources), other modules

**Tasks:**
1. Add `emit_outbox_and_realtime()` to StandardService
2. Add to PolicyService (all CRUD methods)
3. Add to OrganisationService
4. Add to other missing services
5. Define event types and payloads
6. Test event emission

**Success Criteria:**
- Create standard → event in `outbox_events` table
- Event published to Redis Pub/Sub
- Frontend receives event (after Priority 2 complete)
- UI updates automatically

### Priority 4: Improve Bridge Error Visibility
**Affects:** Document extraction → observation creation

**Tasks:**
1. Add bridge success/failure metrics to job result
2. Surface bridge errors in job status API
3. Add retry mechanism for bridge failures
4. Add property definition fallback strategy

**Success Criteria:**
- Job status indicates bridge success/failure
- Bridge errors visible in UI
- Failed bridges can be retried

---

## Testing Plan

### Phase 1: Worker Job Processing
1. Upload test document
2. Monitor job status every 5s
3. Verify job progresses through stages
4. Verify extraction results persist
5. Verify evidence created

### Phase 2: Real-time Events (Backend)
1. Create facility via API
2. Query `outbox_events` table
3. Monitor Redis Pub/Sub
4. Verify event published

### Phase 3: Real-time Events (Frontend)
1. Implement EventSource subscription
2. Open browser DevTools
3. Create facility via UI
4. Verify SSE event received
5. Verify query invalidated
6. Verify UI updates

### Phase 4: End-to-End Real-time Flow
1. Open two browser windows (same user)
2. Create standard in Window 1
3. Verify Window 2 updates automatically
4. Repeat for obligations, authorities, facilities

---

## Questions for Further Investigation

1. **Why are 36 jobs stuck in QUEUED?**
   - Are they in Redis queue?
   - Is worker pulling from correct queue?
   - Are there worker errors in logs?

2. **Did event emission used to work?**
   - Check git history of standards/policy services
   - Were events removed in a refactor?

3. **Are there any worker health monitoring tools?**
   - Dashboard showing job queue depth?
   - Worker process health checks?

4. **Is there a frontend real-time service stub?**
   - Partial implementation?
   - Commented-out code?

---

**Status:** Root causes identified. Ready to proceed with Phase 1 repairs (worker job processing).
