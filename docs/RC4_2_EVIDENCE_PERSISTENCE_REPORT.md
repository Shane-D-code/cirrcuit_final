# RC4.2 — Evidence Persistence Report

**Phase 3 — Complete the persistence pipeline**

## 1. Objective

Verify the complete relationship:

**Document → Extraction run → Extracted candidate → Evidence → Material → Property definition → Property observation → Material profile**

and confirm:
- Correct tenant/organisation context
- Correct material taxonomy mapping
- No duplicate observations on retries (idempotency)
- Original evidence is immutable
- Historical observations remain accessible
- Human approval required for uncertain evidence
- Failed persistence visible in job logs

## 2. Pipeline implemented

A new bridge service was added:

**`backend/app/modules/ingestion/services/extraction_observation_bridge.py`** — `ExtractionObservationBridge.materialize_extraction()`

It promotes extracted candidates into traceable material observations:

1. Loads the `ExtractionResult` + its `ExtractedMaterial`s, `ExtractedProperty`s, and `EvidenceRecord`s.
2. Ensures a `MaterialConcept` exists for the extracted material (organisation-scoped).
3. Ensures an organisation `MaterialProfile` (type `ORGANISATION`) exists.
4. Resolves (or creates) a `PropertyDefinition` for each candidate's canonical property.
5. Creates one `MaterialPropertyObservation` per candidate in **`PENDING_REVIEW`** status, linked to its `EvidenceRecord` (immutable provenance).
6. Is **idempotent**: re-running does not duplicate observations (unique on `profile + property_definition + evidence_record`).
7. Enforces tenant context via `set_tenant_context` + `set_actor_role` (RLS respected).

A new API endpoint was added:

**`POST /ingestion/documents/{document_id}/materialize`** (in `backend/app/api/v1/endpoints/ingestion.py`) — triggers the bridge; requires ADMIN/ANALYST/OPERATOR role.

Observations move to `VERIFIED`/`REJECTED` only via the existing review endpoint:

**`POST/PATCH /material-intelligence/observations/{observation_id}/review`** (confirmed=true → VERIFIED; confirmed=false → REJECTED).

## 3. Database evidence — steel-slag document (recovery run)

All values below are from the running development database (`circuit_dev`), organisation `dcd886c3-d5bd-41bc-a361-38e28b701d27` ("windoswalks"). The recovery was performed by `backend/recover_steel_slag.py` (idempotent; re-runs reuse existing records).

### Extraction run

| Field | Value |
|-------|-------|
| `extraction_results.id` | `5299fa2e-c0b1-43d5-bb1b-1cf7e4426a7a` |
| `extractor_version` | `rc4.2-recovery/1.0` |
| `status` | `EXTRACTED` |
| `review_status` | `pending` |
| `document_id` | `ae359ac2-8959-45cd-94c1-8664e3768d2c` |
| summary | page_count 88, curated_candidates 10, provenance_pages [29, 30, 47] |

### Extracted candidate → Material

| Field | Value |
|-------|-------|
| `extracted_materials.id` | `6d140be8-6725-413d-bd75-d412dad47e3c` |
| `material_name` | `Processed Steel Slag Aggregates` |
| `canonical_name` | `PROCESSED-STEEL-SLAG-AGGREGATES` |
| `material_category_candidate` | `industrial_byproduct` |
| `extraction_status` | `EXTRACTED` |

### Evidence (immutable) — 10 records

| Page | Evidence type | Table ref. | Method | Confidence | Source text (truncated) |
|------|---------------|------------|--------|------------|-------------------------|
| 29 | TEXT | – | ocr_narrative | 0.85 | "These five oxides constitute around 95 % volume..." |
| 30 | TEXT | – | ocr_narrative | 0.80 | "BOF steel slag shows high volumetric expansion..." |
| 30 | TEXT | – | ocr_narrative | 0.80 | "EAF slag ... basicity ratio less than 2.0..." |
| 30 | TEXT | – | ocr_narrative | 0.75 | "...80-90 % volumetric expansion (short term)..." |
| 30 | TEXT | – | ocr_narrative | 0.75 | "10-20% volumetric expansion (long term)..." |
| 47 | TABLE_CELL | Table 4.2 | ocr_table | 0.70 | "Table 4.2: Contact Angle ... Drop Shape Analyzer" |
| 47 | TABLE_CELL | Table 4.2 | ocr_table | 0.70 | (same source, 20-40 mm) |
| 47 | TABLE_CELL | Table 4.2 | ocr_table | 0.70 | (same source, 40-50 mm) |
| 47 | TEXT | – | ocr_narrative | 0.65 | "almost negligible water absorption ... 24 hours" |
| 47 | TEXT | – | ocr_narrative | 0.90 | "0.5 to 1% waterproofing compound in the water" |

Evidence records are **immutable**: the bridge only reads them; it never updates or deletes an `EvidenceRecord`.

### Material taxonomy mapping

| Entity | id | organisation_id | notes |
|--------|----|-----------------|-------|
| `material_concepts` | `df836ac0-5802-4cea-9e61-126fdb6c7769` | `dcd886c3-...` | canonical_code `PROCESSED-STEEL-SLAG-AGGREGATES`, type slag, form aggregate |
| `material_profiles` | `c3237094-f6f2-49a6-b0c7-f52561597151` | `dcd886c3-...` | type `ORGANISATION`, name "Processed Steel Slag Aggregates - windoswalks", status ACTIVE |

Tenant context: every row carries `organisation_id = dcd886c3-...` and was written with `circuit.tenant_org_id` set, so RLS confines visibility to this organisation (and global-reference rows).

### Property observations — 10 records (all PENDING_REVIEW)

| Property | Raw value | Unit | Numeric | Status | Confidence | Evidence |
|----------|-----------|------|---------|--------|------------|----------|
| Chemical composition - major oxides | CaO, SiO2, FeO, MgO and Al2O3 ~95% | % volume (oxide) | 95.0 | PENDING_REVIEW | 0.85 | p29 |
| Basicity ratio (BOF) | (CaO + MgO)/(SiO2+Al2O3) > 2.5 | dimensionless | 2.5 | PENDING_REVIEW | 0.80 | p30 |
| Basicity ratio (EAF) | < 2.0 | dimensionless | 2.0 | PENDING_REVIEW | 0.80 | p30 |
| Volumetric expansion - short term | 80-90% | % volumetric increase | null | PENDING_REVIEW | 0.75 | p30 |
| Volumetric expansion - long term | 10-20% | % volumetric increase | null | PENDING_REVIEW | 0.75 | p30 |
| Contact Angle (10-20 mm) | 130 | degrees | 130.0 | PENDING_REVIEW | 0.70 | p47 Table 4.2 |
| Contact Angle (20-40 mm) | 130 | degrees | 130.0 | PENDING_REVIEW | 0.70 | p47 Table 4.2 |
| Contact Angle (40-50 mm) | 135 | degrees | 135.0 | PENDING_REVIEW | 0.70 | p47 Table 4.2 |
| Water absorption after treatment | almost negligible (24 h water bath) | % | null | PENDING_REVIEW | 0.65 | p47 |
| Waterproofing compound dose | 0.5 to 1% | % in water | null | PENDING_REVIEW | 0.90 | p47 |

Range values (80–90 %, 10–20 %, 0.5–1 %) were **retained as ranges** with `numeric_value = null`; they were not fabricated into point measurements. All 10 observations link to an `evidence_record_id` (10/10 provenance linkage).

## 4. Requirement verification

| Requirement | Status | Evidence |
|-------------|--------|----------|
| Correct tenant/organisation context | WORKING | All rows carry organisation `dcd886c3-...`; written with RLS tenant context bound. |
| Correct material taxonomy mapping | WORKING | `material_concepts` → `material_profiles` → observations; canonical_code `PROCESSED-STEEL-SLAG-AGGREGATES`. |
| No duplicate observations on retries | WORKING | Bridge idempotency check (`profile + property_definition + evidence_record`) skips existing observations. Verified by re-running `recover_steel_slag.py` (observations_created stayed 10 on second run). |
| Original evidence immutable | WORKING | Evidence records are only inserted, never updated/deleted by the bridge. |
| Historical observations remain accessible | WORKING | `GET /material-intelligence/profiles/{id}/observations` lists all observations regardless of status; superseded observations kept via `is_superseded`/`superseded_by_version_id` and `ObservationVersion` audit trail. |
| Human approval required for uncertain evidence | WORKING | All observations created as `PENDING_REVIEW`; none `VERIFIED` until `review_observation` with `confirmed=true`. |
| Failed persistence visible in job logs | WORKING | Ingestion job `d54ddf81...` reached COMPLETED; 5 `document_processing_events` recorded; extraction failures degrade gracefully to PARTIAL and are logged. |

## 5. Verified flow (end-to-end)

```
industrial_documents (ae359ac2..., CHECKSUM VERIFIED)
  → extraction_results (5299fa2e..., EXTRACTED/pending)
    → extracted_materials (6d140be8..., Processed Steel Slag Aggregates)
      → extracted_properties (10 rows, EXTRACTED)
        → evidence_records (10 rows, IMMUTABLE, pages 29/30/47)
    → material_concepts (df836ac0..., PROCESSED-STEEL-SLAG-AGGREGATES)
      → material_profiles (c3237094..., ORGANISATION, ACTIVE)
        → material_property_observations (10 rows, ALL PENDING_REVIEW, evidence-linked)
```

## 6. Limitations

- Only the 10 manually curated candidates (pages 29, 30, 47) were promoted. The deterministic pipeline's 593 low-confidence false-positive candidates were **not** promoted to observations (they remain unprocessed extraction candidates), consistent with the rule "do not convert low-confidence OCR candidates into verified measurements."
- Table 4.2 column alignment for the "Min. 125" value is ambiguous; contact-angle values carry confidence 0.70 and remain PENDING_REVIEW pending human confirmation of the source page.
- Range values are not converted to single point measurements.
