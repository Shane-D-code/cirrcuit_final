# CIRCUIT RC4.3 — API/Frontend Contract Map

**Date:** 2024-01-XX  
**Purpose:** Complete mapping of frontend → backend API contracts for all reported failures

## Overview

This document maps every frontend form/action to its backend API endpoint, including:
- Request URL and method
- Expected request payload schema
- Expected response schema
- Authentication requirements
- Database persistence layer
- Real-time event propagation

## API Base Configuration

| Component | Base URL | Configured In |
|-----------|----------|---------------|
| Backend | `http://localhost:8000` | `app/core/config.py` |
| API Prefix | `/api/v1` | `app/core/config.py` |
| Full API Base | `http://localhost:8000/api/v1` | - |
| Frontend Config | `VITE_API_BASE_URL=http://localhost:8000/api/v1` | `frontend/.env` |

✅ **Configuration Status:** Correct and aligned

---

## 1. Document Upload & Extraction Pipeline

### Frontend: Document Upload
**Component:** `frontend/src/features/resources/DocumentUploadZone.tsx`  
**Service:** `frontend/src/services/ingestion.service.ts`  
**Route:** `/resources/documents`

**API Call:**
```typescript
POST /api/v1/ingestion/documents
Content-Type: multipart/form-data
Authorization: Bearer <token>

FormData:
  file: File
  organisation_id: UUID (from user session)
  upload_source: "web_upload"
  document_category?: string
  description?: string
```

**Backend Handler:**
- **File:** `backend/app/api/v1/endpoints/ingestion.py`
- **Function:** `upload_document()`
- **Service:** `IngestionService.upload_document()`
- **Repository:** `IndustrialDocumentRepository`

**Database Persistence:**
1. `industrial_documents` - document record
2. `ingestion_jobs` - processing job

**Response:**
```json
{
  "document_id": "uuid",
  "job_id": "uuid",
  "status": "PENDING"
}
```

**Frontend Action After Response:**
- Invalidates `['ingestion', 'documents']` query
- Polls job status via `GET /api/v1/ingestion/jobs/{job_id}`

### Backend: Processing Pipeline

**Worker:** `backend/app/modules/ingestion/workers/runner.py`  
**Stages:**
1. `MALWARE_SCAN` - ClamAV scan (skipped if unavailable)
2. `OCR` - Text extraction via `ExtractionPipeline`
3. `TABLE_EXTRACTION` - Table detection
4. `MATERIAL_DETECTION` - Semantic extraction
5. `PERSIST_EXTRACTION` - Save extraction results
6. `MATERIALIZE_OBSERVATIONS` - Create material observations

**Critical Services:**
- `ExtractionService._persist_package()` - Creates:
  - `extraction_results`
  - `evidence_records`
  - `extracted_materials`
  - `extracted_properties`
- `ExtractionObservationBridge.materialize_extraction()` - Creates:
  - `material_concepts` (if new)
  - `material_profiles` (if new)
  - `material_property_observations` (PENDING_REVIEW status)

**Known Issue:** Bridge errors are caught and logged but don't fail the job. Worker marks job as COMPLETED even if bridge fails.

### Frontend: Job Status Polling
**API Call:**
```typescript
GET /api/v1/ingestion/jobs/{job_id}
Authorization: Bearer <token>
```

**Response:**
```json
{
  "id": "uuid",
  "document_id": "uuid",
  "status": "PROCESSING" | "COMPLETED" | "FAILED",
  "progress_percentage": 0-100,
  "current_stage": "OCR" | "TABLE_EXTRACTION" | ...,
  "created_at": "timestamp",
  "completed_at": "timestamp"
}
```

**Frontend Polling:** Every 2 seconds until status is COMPLETED or FAILED

### Frontend: Evidence Page
**Component:** `frontend/src/features/resources/EvidenceLibraryPage.tsx`  
**Route:** `/resources/evidence`

**API Call:**
```typescript
GET /api/v1/evidence?limit=50&offset=0&status=&material_id=
Authorization: Bearer <token>
```

**Expected Data Source:**
- Primary: `material_property_observations` (approved/reviewed)
- Secondary: `evidence_records` (raw extraction evidence)

**Expected Behavior:**
- Shows newly extracted evidence after job completes
- Real-time updates when new evidence arrives
- Filters by material, status, source

**Contract Gap:** Need to verify which table the Evidence page actually queries

### Frontend: Materials Page
**Component:** `frontend/src/features/materials/MaterialsOverviewPage.tsx`  
**Route:** `/materials`

**API Call:**
```typescript
GET /api/v1/materials?limit=50&verification_status=
Authorization: Bearer <token>
```

**Expected Data Source:**
- `material_profiles` - canonical material records
- Joined with `material_property_observations` for property counts

**Expected Update Trigger:**
- After `ExtractionObservationBridge.materialize_extraction()` creates new profile
- After evidence is reviewed and approved

---

## 2. Compliance Module: Standards

### Frontend: Create Standard
**Component:** `frontend/src/features/standards/StandardsCreatePage.tsx`  
**Service:** `frontend/src/features/standards/api.service.ts`  
**Route:** `/compliance/standards/create`

**API Call:**
```typescript
POST /api/v1/standards
Content-Type: application/json
Authorization: Bearer <token>

{
  "standard_id": "string",           // Required
  "title": "string",                 // Required
  "publisher": "string | null",
  "jurisdiction": "string | null",
  "industry": "string | null",
  "material_category": "string | null",
  "application_category": "string | null",
  "source_reference": "string | null",
  "verification_status": "unverified" | "UNVERIFIED" | "VERIFIED",
  "status": "DRAFT" | "PUBLISHED",
  "is_global_reference": boolean
}
```

**Backend Handler:**
- **File:** `backend/app/api/v1/endpoints/standards.py`
- **Function:** `create_standard()`
- **Service:** `StandardService.create_standard()`
- **Repository:** `StandardRepository.create()`

**Database Persistence:**
- Table: `standards`
- Requires: `organisation_id` (from authenticated user)

**Critical Fix Applied (RC4):**
- Repository now calls `db.commit()` instead of just `flush()`
- Prevents 201 response with rolled-back data

**Response:**
```json
{
  "id": "uuid",
  "standard_id": "string",
  "title": "string",
  "organisation_id": "uuid",
  "verification_status": "UNVERIFIED",
  "status": "DRAFT",
  "created_at": "timestamp"
}
```

**Frontend Action After Response:**
- Invalidates `['standards']` query
- Navigates to `/compliance/standards/{id}`

**Expected Real-time Behavior:**
- Standards library page updates with new standard
- Dashboard metrics update

### Frontend: Standards Library
**Component:** `frontend/src/features/standards/StandardsLibraryPage.tsx`  
**Route:** `/compliance/standards/library`

**API Call:**
```typescript
GET /api/v1/standards?limit=50&verification_status=&publisher=&jurisdiction=
Authorization: Bearer <token>
```

**Expected Behavior:**
- Shows all standards for authenticated user's organisation
- Shows global reference standards (organisation_id IS NULL)
- Real-time updates when new standards created
- Filter and search work

---

## 3. Compliance Module: Obligations

### Frontend: Create Obligation
**Component:** `frontend/src/features/policy/ObligationExplorerPage.tsx`  
**Service:** `frontend/src/features/policy/api.service.ts`  
**Route:** `/compliance/obligations/new`

**API Call:**
```typescript
POST /api/v1/policy/obligations
Content-Type: application/json
Authorization: Bearer <token>

{
  "obligation_id": "string",          // Required
  "title": "string",                  // Required
  "description": "string",            // Required
  "category": "STORAGE" | "DISPOSAL" | "TRANSPORT" | ...,  // Required
  "severity": "CRITICAL" | "HIGH" | "MEDIUM" | "LOW",      // Required
  "authority_id": "uuid",             // Required - FK to regulatory_authorities
  "source_id": "uuid | null",
  "effective_date": "YYYY-MM-DD | null",
  "expiry_date": "YYYY-MM-DD | null",
  "geographic_scope": "string | null",
  "intended_application": "string | null"
}
```

**Backend Handler:**
- **File:** `backend/app/api/v1/endpoints/policy.py`
- **Function:** `create_obligation()`
- **Service:** `PolicyService.create_obligation()`
- **Repository:** `PolicyObligationRepository.create()`

**Database Persistence:**
- Table: `policy_obligations`
- FK: `authority_id` → `regulatory_authorities.id`
- FK: `source_id` → `regulatory_sources.id`

**Critical Fix Applied (RC4):**
- Schema uses `Literal[]` types for enums, returns 422 for invalid values
- UUID serialization fixed for profile links

**Response:**
```json
{
  "id": "uuid",
  "obligation_id": "string",
  "title": "string",
  "category": "REPORTING",
  "severity": "MEDIUM",
  "authority_id": "uuid",
  "created_at": "timestamp"
}
```

**Frontend Action After Response:**
- Invalidates `['policy', 'obligations']` query
- Closes create form
- Shows new obligation in list

---

## 4. Compliance Module: Authorities

### Frontend: Register Authority
**Component:** `frontend/src/features/policy/*` (need to locate)  
**Service:** `frontend/src/features/policy/api.service.ts`  
**Route:** TBD (need to find in frontend)

**API Call:**
```typescript
POST /api/v1/policy/authorities
Content-Type: application/json
Authorization: Bearer <token>

{
  "authority_id": "string",           // Required
  "name": "string",                   // Required
  "authority_type": "REGULATORY" | "ADVISORY" | "INDUSTRY",  // Required
  "jurisdiction": "string",           // Required
  "parent_authority_id": "uuid | null",
  "website_url": "string | null",
  "description": "string | null",
  "verification_status": "UNVERIFIED" | "VERIFIED"
}
```

**Backend Handler:**
- **File:** `backend/app/api/v1/endpoints/policy.py`
- **Function:** `create_authority()`
- **Service:** `PolicyService.create_authority()`
- **Repository:** `RegulatoryAuthorityRepository.create()`

**Database Persistence:**
- Table: `regulatory_authorities`

**Response:**
```json
{
  "id": "uuid",
  "authority_id": "string",
  "name": "string",
  "authority_type": "REGULATORY",
  "jurisdiction": "string",
  "created_at": "timestamp"
}
```

---

## 5. Compliance Module: Regulatory Sources

### Frontend: Register Source
**Component:** TBD  
**Service:** `frontend/src/features/policy/api.service.ts`  
**Route:** TBD

**API Call:**
```typescript
POST /api/v1/policy/sources
Content-Type: application/json
Authorization: Bearer <token>

{
  "source_id": "string",              // Required
  "title": "string",                  // Required
  "source_type": "REGULATION" | "STANDARD" | "GUIDELINE" | ...,
  "authority_id": "uuid",             // Required
  "publication_date": "YYYY-MM-DD",
  "effective_date": "YYYY-MM-DD | null",
  "url": "string | null",
  "description": "string | null"
}
```

**Backend Handler:**
- **File:** `backend/app/api/v1/endpoints/policy.py`
- **Function:** `create_source()`
- **Service:** `PolicyService.create_source()`
- **Repository:** `RegulatorySourceRepository.create()`

**Database Persistence:**
- Table: `regulatory_sources`
- FK: `authority_id` → `regulatory_authorities.id`

**Response:**
```json
{
  "id": "uuid",
  "source_id": "string",
  "title": "string",
  "source_type": "REGULATION",
  "authority_id": "uuid",
  "created_at": "timestamp"
}
```

---

## 6. Compliance Module: Assessments

### Frontend: Create Assessment
**Component:** TBD  
**Route:** `/assessments` or similar

**API Call:**
```typescript
POST /api/v1/policy/compliance-profiles/organisation
Content-Type: application/json
Authorization: Bearer <token>

{
  "profile_name": "string",
  "jurisdiction": "string",
  "regulatory_authority_ids": ["uuid", ...],
  "obligation_ids": ["uuid", ...],
  "material_ids": ["uuid", ...],
  "facility_ids": ["uuid", ...]
}
```

**Backend Handler:**
- **File:** `backend/app/api/v1/endpoints/policy.py`
- **Function:** `create_organisation_compliance_profile()`
- **Service:** `ComplianceProfileService.create_organisation_profile()`

**Database Persistence:**
- Table: `compliance_profiles`
- Multiple join tables for obligations, materials, facilities

**Response:**
```json
{
  "id": "uuid",
  "organisation_id": "uuid",
  "profile_name": "string",
  "created_at": "timestamp"
}
```

---

## 7. Network Module

### Frontend: Create Facility
**Component:** `frontend/src/features/network/FacilitiesPage.tsx`  
**Service:** TBD  
**Route:** `/network/facilities`

**API Call:**
```typescript
POST /api/v1/knowledge-graph/facilities
Content-Type: application/json
Authorization: Bearer <token>

{
  "facility_name": "string",          // Required
  "facility_type": "PRODUCTION" | "PROCESSING" | "STORAGE" | ...,
  "organisation_id": "uuid",          // From auth context
  "location": {
    "latitude": number,
    "longitude": number,
    "address": "string"
  },
  "operational_status": "OPERATIONAL" | "PLANNED" | "CLOSED",
  "capacity": {
    "unit": "string",
    "value": number
  }
}
```

**Backend Handler:**
- **File:** `backend/app/api/v1/endpoints/knowledge_graph.py`
- **Function:** `create_facility()`
- **Service:** `FacilityService.create_facility()`
- **Repository:** `FacilityRepository.create()`

**Database Persistence:**
- Table: `facilities`
- Table: `graph_nodes` (facility represented as node)
- Table: `graph_relationships` (connections to other entities)

**Critical Fix Applied (RC4):**
- All KG services now call `db.commit()`

**Response:**
```json
{
  "id": "uuid",
  "facility_name": "string",
  "facility_type": "PRODUCTION",
  "organisation_id": "uuid",
  "created_at": "timestamp"
}
```

**Frontend Action After Response:**
- Invalidates `['facilities']` query
- Updates network map/graph

**Known Gap:**
- `PATCH /api/v1/knowledge-graph/facilities/{id}` returns 405 (not implemented)
- Facility updates require direct DB manipulation or alternative endpoint

### Frontend: Update Facility
**Component:** `frontend/src/features/network/FacilityDetailPage.tsx`  
**Route:** `/network/facilities/{id}`

**Expected API Call:**
```typescript
PATCH /api/v1/knowledge-graph/facilities/{id}
Content-Type: application/json
Authorization: Bearer <token>

{
  "operational_status": "OPERATIONAL",
  "capacity": {
    "unit": "tonnes/month",
    "value": 5000
  }
}
```

**Current Status:** ❌ Endpoint returns 405 (Method Not Allowed)

**Workaround:** None - requires backend implementation

---

## 8. Real-time Event Propagation

### Architecture
```
Backend Service
  → OutboxService.publish()
  → outbox_events table
  → Redis Queue
  → Worker consumes event
  → WebSocket/SSE publisher
  → Frontend subscriber
  → TanStack Query invalidation
```

### Backend: Event Publishing

**Service:** `backend/app/services/outbox_service.py`

**Tables:**
- `outbox_events` - transactional outbox pattern
- Ensures events are published atomically with data changes

**Event Types:**
- `document.uploaded`
- `document.extraction.completed`
- `evidence.created`
- `material.profile.updated`
- `standard.created`
- `obligation.created`
- `facility.created`
- `facility.updated`

**Current Implementation:**
```python
def publish(
    self,
    event_type: str,
    entity_type: str,
    entity_id: UUID,
    organisation_id: UUID,
    payload: dict
):
    event = OutboxEvent(
        event_type=event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        organisation_id=organisation_id,
        payload=payload,
        status="PENDING"
    )
    self._session.add(event)
    self._session.commit()
```

**Critical Questions:**
1. Are all CRUD operations publishing events?
2. Is the outbox worker processing events?
3. Are events being delivered to Redis?

### Backend: Event Stream Endpoint

**Expected Endpoint:**
```
GET /api/v1/events/stream
Authorization: Bearer <token>
Accept: text/event-stream
```

**File:** `backend/app/api/v1/endpoints/events.py` (exists as untracked file)

**Expected Response:**
```
event: document.extraction.completed
data: {"document_id": "uuid", "job_id": "uuid", ...}

event: material.profile.updated
data: {"material_id": "uuid", ...}
```

### Frontend: Event Subscription

**Expected Location:** `frontend/src/services/realtime.service.ts` or similar

**Expected Implementation:**
```typescript
const eventSource = new EventSource('/api/v1/events/stream', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
});

eventSource.addEventListener('document.extraction.completed', (event) => {
  const data = JSON.parse(event.data);
  queryClient.invalidateQueries(['ingestion', 'documents']);
  queryClient.invalidateQueries(['evidence']);
  queryClient.invalidateQueries(['materials']);
});
```

**Current Status:** ⏳ Need to verify if this exists and is connected

### Frontend: TanStack Query Invalidation

**Current Implementation (verified in components):**

**After Mutation Success:**
```typescript
onSuccess: () => {
  queryClient.invalidateQueries({ queryKey: ['standards'] });
  queryClient.invalidateQueries({ queryKey: ['policy', 'obligations'] });
}
```

**Expected Behavior:**
- Mutations invalidate relevant queries
- Queries refetch automatically
- UI updates without manual refresh

**Potential Issues:**
1. Query keys don't match between queries and invalidations
2. Invalidation called but query has long `staleTime`
3. Event-based invalidation not hooked up

---

## Common Failure Modes & Diagnosis

### Issue: "Create X doesn't work"

**Possible Causes:**

1. **Authentication Failure**
   - Symptom: 401 response in network tab
   - Diagnosis: Check if user is logged in, check token in localStorage
   - Fix: Ensure auth token is included in request headers

2. **Validation Error**
   - Symptom: 422 response in network tab
   - Diagnosis: Check response body for validation errors
   - Fix: Adjust frontend payload to match backend schema

3. **Database Rollback**
   - Symptom: 200/201 response but data not persisted
   - Diagnosis: Check if repository calls `commit()`
   - Fix: Add `db.commit()` after mutations (should be fixed in RC4)

4. **Frontend Form Not Submitting**
   - Symptom: No network request in browser DevTools
   - Diagnosis: Check form submit handler, check for JS errors
   - Fix: Verify form `onSubmit` is wired up

5. **Stale Cache**
   - Symptom: Data persists but UI doesn't update without refresh
   - Diagnosis: Check TanStack Query invalidation
   - Fix: Ensure mutation `onSuccess` calls `invalidateQueries()`

### Issue: "Network pages don't update"

**Possible Causes:**

1. **Missing Real-time Events**
   - Symptom: Data persists, manual refresh shows changes, no auto-update
   - Diagnosis: Check WebSocket/SSE connection in DevTools
   - Fix: Implement or repair event publishing and subscription

2. **Missing Event Publishing**
   - Symptom: Data persists but no events in `outbox_events` table
   - Diagnosis: Check if service calls `outbox_service.publish()`
   - Fix: Add event publishing to CRUD operations

3. **Frontend Not Subscribing**
   - Symptom: Events published but frontend doesn't receive
   - Diagnosis: Check if EventSource/WebSocket is connected
   - Fix: Implement or repair frontend subscription

4. **Query Invalidation Not Triggered**
   - Symptom: Events received but queries don't refetch
   - Diagnosis: Check event handler calls `invalidateQueries()`
   - Fix: Wire up event handlers to query invalidation

### Issue: "Document extraction doesn't create evidence"

**Possible Causes:**

1. **Bridge Failure**
   - Symptom: Job completes but no `material_property_observations`
   - Diagnosis: Check worker logs for `ingestion_job_bridge_degraded`
   - Fix: Inspect and repair `ExtractionObservationBridge`

2. **Property Definition Mapping**
   - Symptom: Extracted properties exist but not promoted to observations
   - Diagnosis: Check if extracted `canonical_property` maps to known `property_definition`
   - Fix: Add property definitions or set `promote_all=True` in bridge

3. **Material Concept Missing**
   - Symptom: Bridge fails to create material concept
   - Diagnosis: Check for FK constraint violations
   - Fix: Ensure material taxonomy is seeded

---

## Testing Checklist

For each reported failure:

- [ ] API endpoint exists (check router registration)
- [ ] API endpoint requires auth (check for 401 without token)
- [ ] Frontend sends correct payload structure
- [ ] Backend validates payload (check for 422 responses)
- [ ] Repository calls `db.commit()`
- [ ] Database record persists (check with SQL query)
- [ ] Service publishes event to outbox
- [ ] Event is consumed and published to Redis
- [ ] Frontend receives event (check SSE/WebSocket)
- [ ] Frontend invalidates relevant queries
- [ ] Query refetches data
- [ ] UI updates automatically

---

## Status Summary

| Module | Frontend | API Endpoint | Auth | Validation | Persistence | Event Pub | Event Sub | Query Inv | Status |
|--------|----------|--------------|------|------------|-------------|-----------|-----------|-----------|--------|
| Document Upload | ✅ | ✅ | ✅ | ✅ | ✅ | ⏳ | ⏳ | ✅ | ⚠️ Bridge |
| Material Extraction | ✅ | - | - | - | ⚠️ Bridge | ⏳ | ⏳ | ⏳ | ❌ |
| Create Standard | ✅ | ✅ | ✅ | ✅ | ✅ | ⏳ | ⏳ | ✅ | ⏳ |
| Create Obligation | ✅ | ✅ | ✅ | ✅ | ✅ | ⏳ | ⏳ | ✅ | ⏳ |
| Register Authority | ⏳ | ✅ | ✅ | ✅ | ✅ | ⏳ | ⏳ | ⏳ | ⏳ |
| Register Source | ⏳ | ✅ | ✅ | ✅ | ✅ | ⏳ | ⏳ | ⏳ | ⏳ |
| Create Assessment | ⏳ | ✅ | ✅ | ✅ | ✅ | ⏳ | ⏳ | ⏳ | ⏳ |
| Create Facility | ✅ | ✅ | ✅ | ✅ | ✅ | ⏳ | ⏳ | ⏳ | ⏳ |
| Update Facility | ✅ | ❌ 405 | - | - | - | - | - | - | ❌ |

Legend:
- ✅ Verified working
- ❌ Known broken
- ⚠️ Partially working
- ⏳ Needs testing
- - Not applicable

---

**Next Phase:** Browser-based testing to verify real-time behavior and complete the ⏳ items.
