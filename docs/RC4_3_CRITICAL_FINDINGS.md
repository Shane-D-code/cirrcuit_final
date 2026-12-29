# CIRCUIT RC4.3 — CRITICAL FINDINGS & IMMEDIATE FIXES

**Date:** 2024-01-XX  
**Status:** ACTIVE DEBUGGING

## 🔴 CRITICAL ISSUE FOUND: Worker Running Without Dependencies

### Discovery

Worker process (PID 2626) is running with **system Python 3.14** instead of **venv Python 3.12**.

```bash
ps aux | grep worker
# Shows: /opt/homebrew/Cellar/python@3.14/...

python3 -c "from app.core.worker import Worker"
# Error: ModuleNotFoundError: No module named 'sqlalchemy'
```

### Impact

- Worker cannot import any app modules
- Worker crashes immediately on startup
- No jobs are processed
- 36 jobs stuck in PENDING/QUEUED state
- Document extraction completely broken for new uploads

### Root Cause

Worker started with wrong Python interpreter:
- `python worker.py` uses system Python 3.14
- Should use `.venv/bin/python worker.py` with Python 3.12

### Immediate Fix Required

```bash
# Kill broken worker
kill 2626

# Start correct worker
cd /Users/shantanu/Circuit/backend
.venv/bin/python worker.py --worker-id circuit-worker-1 \
  --queue default --queue ingestion --concurrency 2 &
```

---

## 🟡 ISSUE: Frontend Missing Real-time Event Subscription

### Discovery

- Backend SSE endpoint exists: `GET /api/v1/events/stream` ✅
- Backend emits events (some services) ✅
- Frontend has ZERO EventSource code ❌

```bash
cd frontend && grep -r "EventSource\|/events/stream" src/
# Returns: (empty)
```

### Impact

- UI never updates automatically
- Manual refresh required to see new data
- User perceives operations as "not working"

### Services Missing Event Emission

Standards, Policy (obligations, authorities, sources), and other CRUD operations don't emit real-time events.

### Fix Required

1. Create `frontend/src/services/realtime.service.ts`
2. Implement EventSource subscription
3. Wire to TanStack Query invalidation
4. Add event emission to backend services

---

## ✅ VERIFIED WORKING

### Database Persistence

All CRUD operations persist correctly:
- Standards: 17 rows ✅
- Obligations: 2 rows ✅
- Authorities: 1 row ✅
- Sources: 2 rows ✅
- Facilities: 3 rows ✅
- Documents: 38 rows ✅

### API Endpoints

All reported endpoints exist and return correct responses:
- `POST /api/v1/standards` → 201 ✅
- `POST /api/v1/policy/obligations` → 201 ✅
- `POST /api/v1/policy/authorities` → 201 ✅
- `POST /api/v1/policy/sources` → 201 ✅
- `POST /api/v1/knowledge-graph/facilities` → 201 ✅
- `POST /api/v1/ingestion/documents` → 201 ✅

### Real-time Infrastructure

Backend infrastructure exists and works:
- SSE endpoint: `GET /api/v1/events/stream` ✅
- Transactional outbox: `outbox_events` table ✅
- Redis Pub/Sub: working ✅
- Event emission (facility service): working ✅

---

## 📊 Diagnosis Summary

| User Report | Actual Issue | Status |
|-------------|--------------|--------|
| "document extraction doesn't work" | Worker not running (wrong Python) | 🔴 CRITICAL |
| "create standard doesn't work" | Persists OK, UI stale (no events) | 🟡 UI only |
| "create obligation doesn't work" | Persists OK, UI stale (no events) | 🟡 UI only |
| "register authority doesn't work" | Persists OK, UI stale (no events) | 🟡 UI only |
| "register source doesn't work" | Persists OK, UI stale (no events) | 🟡 UI only |
| "network pages don't update" | No frontend subscription | 🟡 UI only |

**Key Insight:** Operations ARE working. Data persists correctly. Issues are:
1. 🔴 Worker broken → document processing halted
2. 🟡 Frontend missing real-time → stale UI

---

## 🔧 Repair Priority

### Priority 1: Fix Worker (CRITICAL)
**Impact:** Unblocks all document processing

**Actions:**
1. Kill broken worker process
2. Start worker with correct Python
3. Verify jobs begin processing
4. Monitor job status transitions

**Success Criteria:**
- Jobs move from PENDING → RUNNING → COMPLETED
- Extracted materials appear in database
- Evidence records created

### Priority 2: Implement Frontend Real-time
**Impact:** Fixes all "doesn't work" UI complaints

**Actions:**
1. Create EventSource subscription service
2. Wire to TanStack Query
3. Test facility updates (already emit events)
4. Verify automatic UI updates

**Success Criteria:**
- Browser DevTools shows SSE connection
- Facility update triggers UI refresh
- No manual page reload needed

### Priority 3: Add Missing Event Emission
**Impact:** Extends real-time to all modules

**Actions:**
1. Add `emit_outbox_and_realtime()` to StandardService
2. Add to PolicyService methods
3. Add to other CRUD services
4. Test end-to-end

**Success Criteria:**
- Create standard → event in outbox_events
- Event published to Redis
- Frontend receives and processes event

---

## 🧪 Testing Protocol

### Test 1: Worker Functionality
```bash
# After restarting worker
cd backend
PGPASSWORD=circuit_app_dev psql -h localhost -U circuit_app -d circuit_dev \
  -c "SELECT status, COUNT(*) FROM ingestion_jobs GROUP BY status;"

# Should show:
# PENDING  → decreasing
# RUNNING  → 1-2 (concurrency limit)
# COMPLETED → increasing
```

### Test 2: Document Upload End-to-End
```bash
# Upload test PDF via UI
# Monitor job status every 5s
# Expected: QUEUED → PROCESSING → COMPLETED within 60s
# Check database:
SELECT COUNT(*) FROM extracted_materials;
SELECT COUNT(*) FROM extracted_properties;
SELECT COUNT(*) FROM material_property_observations;
# All should increase
```

### Test 3: Real-time Events (after frontend implementation)
```bash
# Open two browser windows
# Window 1: Create facility
# Window 2: Network page
# Expected: Window 2 updates automatically
```

---

## 📝 Configuration Issues Found

### Worker Startup

**Current (broken):**
```bash
python worker.py
# Uses system Python 3.14 without dependencies
```

**Correct:**
```bash
.venv/bin/python worker.py
# Uses venv Python 3.12 with all dependencies
```

### Recommendation

Create a proper systemd service or supervisor config that uses the venv Python explicitly.

---

**Next Step:** Restart worker with correct Python and verify job processing resumes.
