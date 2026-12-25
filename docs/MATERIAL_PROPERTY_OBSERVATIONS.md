# Scientific Property Observations

## Overview

`MaterialPropertyObservation` is the core entity for preserving evidence-backed scientific observations of material properties. It is the first-class model that captures a single, traceable measurement of a material property.

## Design Principles

Key design principles for the `MaterialPropertyObservation` model:

1. **Raw values are preserved separately from normalised/numeric values.** The `raw_value` field stores the original reported value exactly as extracted from the source document. The `numeric_value` and `normalised_value` fields may store converted values, but `raw_value` is never overwritten during normalisation.

2. **Full support for qualitative and quantitative properties.** The model supports:
   - Numeric properties via `numeric_value` / `normalised_value`.
   - Textual properties via `text_value` (e.g., colour, physical state).
   - Boolean properties via `boolean_value` (e.g., pass/fail, presence/absence).

3. **Full provenance linkage.** Each observation links to:
   - `material_profile` — the parent material profile.
   - `material_concept` — the canonical material identity.
   - `property_definition` — the registered property definition.
   - `evidence_record` — the source document evidence.
   - `extraction_version` — the extraction job version.
   - `measurement_condition` — the experimental conditions.

4. **Observation status tracking.** Status flows through: `UNVERIFIED` → `PENDING_REVIEW` → `VERIFIED` / `REJECTED`. Superseded observations are marked and preserved via `observation_versions`.

5. **Never replace raw values with normalised values.** The original source value is always preserved.

6. **Measurement conditions are first-class.** Each observation may have zero or one `MeasurementCondition` record. Missing conditions are represented by NULL values; conditions are never inferred or assumed.

## Model Fields

### Core Identification

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key. |
| `material_profile_id` | UUID | Foreign key to `material_profiles`. Links the observation to its parent profile. |
| `material_concept_id` | UUID | Foreign key to `material_concepts`. The canonical material identity. |
| `property_definition_id` | UUID | Foreign key to `material_property_definitions`. The registered property definition. |
| `property_name` | String (255) | The property name as extracted or defined. |
| `canonical_property` | String (255) (nullable) | The canonical property name from the property registry, if available. |

### Value Fields

| Field | Type | Description |
|---|---|---|
| `raw_value` | Text | **The original reported value**, preserved exactly as extracted from the source. Never overwritten during normalisation. |
| `numeric_value` | Float (nullable) | A normalised numeric value, where the property is quantitative and a conversion to a numeric form is possible. May be `NULL` for qualitative properties. |
| `text_value` | String (nullable) | A qualitative value for non-numeric properties (e.g., "red", "granular", "plastic"). May be `NULL` for numeric properties. |
| `boolean_value` | Boolean (nullable) | A binary true/false value, where applicable. May be `NULL` for numeric or text properties. |
| `raw_unit` | String (64) (nullable) | The unit as reported in the source document. Preserved exactly. |
| `canonical_unit` | String (64) (nullable) | The canonical unit from the `property_definition`, if one is defined. |
| `normalised_value` | Float (nullable) | A value converted to the `canonical_unit`, if conversion was performed and is appropriate. **Must not replace `raw_value`.** |

### Measurement and Context

| Field | Type | Description |
|---|---|---|
| `measurement_basis` | String (255) (nullable) | The basis of the measurement: `dry`, `wet`, `as-received`, or `other`. Distinguishes between measurements on different bases is essential for comparability. |
| `measurement_method` | String (255) (nullable) | The test method or procedure followed during measurement. |
| `test_standard` | String (255) (nullable) | The standard against which the test was performed (e.g., `IS 3812 Part 1:2013`, `ASTM C618`). |
| `sample_identifier` | String (255) (nullable) | A unique identifier for the sample from which the observation was made. |
| `sample_date` | DateTime (nullable) | The date the sample was taken. |
| `measurement_date` | DateTime (nullable) | The date the measurement was taken. |
| `observed_at` | DateTime | The timestamp of when the observation was recorded in the system. |

### Provenance and Status

| Field | Type | Description |
|---|---|---|
| `source_type` | String (100) (nullable) | The type of source: `PRIMARY_LAB_REPORT`, `CERTIFIED_TEST_REPORT`, `INDUSTRIAL_PROCESS_RECORD`, `REGULATORY_REPORT`, `PEER_REVIEWED_PUBLICATION`, `TECHNICAL_SPECIFICATION`, `ORGANISATION_DECLARATION`, `SECONDARY_SOURCE`, `UNKNOWN`. |
| `evidence_record_id` | UUID (nullable) | Foreign key to `evidence_records`. Links to the source document, page, table, or cell providing the evidence. |
| `extraction_version_id` | UUID (nullable) | Foreign key to `extraction_versions`. Links to the extraction job version that produced this observation. |
| `organisation_id` | UUID | The organisation that provided or confirmed the observation. |
| `facility_reference` | String (255) (nullable) | The facility or plant where the measurement was taken, where permitted. |
| `observation_status` | String (64) | One of: `VERIFIED`, `UNVERIFIED`, `PENDING_REVIEW`, `REJECTED`, `SUPERSEDED`. |
| `confidence_score` | Float (nullable) | Extraction confidence score (0.0–1.0), separate from scientific measurement uncertainty. |
| `is_superseded` | Boolean | True if this observation has been superseded by a newer version via the `observation_versions` audit trail. |
| `superseded_by_version_id` | UUID (nullable) | Links to the `observation_versions` record that supersedes this observation, if applicable. |

### Timestamps

| Field | Type | Description |
|---|---|---|
| `created_at` | DateTime | Timestamp of observation creation. |
| `updated_at` | DateTime | Timestamp of last update. |

## Observation Status Lifecycle

| Status | Meaning | Transition |
|---|---|---|
| `UNVERIFIED` | Initial status after extraction. Awaiting human review. | → `PENDING_REVIEW` (human review initiated) or → `REJECTED` (extraction error identified). |
| `PENDING_REVIEW` | Under human review. The reviewer is inspecting the value. | → `VERIFIED` (confirmed correct) or → `REJECTED` (found to be incorrect). |
| `VERIFIED` | Human has confirmed the value is correct and appropriate. | Terminal status for confirmed observations. |
| `REJECTED` | Human has determined the value is incorrect or unreliable. | Terminal status; may be superseded by a new observation. |
| `SUPERSEDED` | Observation has been replaced by a newer version (via `observation_versions`). | Preserved for audit; original remains accessible. |

**Key principle**: The status reflects the human verification state, not the scientific validity of the measurement. A `VERIFIED` observation may still be scientifically unusual but has passed human review.

## Measurement Conditions

Material properties can depend heavily on how and under what conditions they were measured. The `MeasurementCondition` model captures where available:

| Condition | Type | Description |
|---|---|---|
| `temperature_celsius` | Float (nullable) | Measurement temperature in Celsius. |
| `pressure_pa` | Float (nullable) | Measurement pressure in Pascals. |
| `moisture_basis` | String (50) (nullable) | Basis for moisture reporting (e.g., `air-dry`, `oven-dry`). |
| `dry_wet_basis` | String (10) (nullable) | `dry` or `wet` — distinguishes measurements on different moisture bases. |
| `sample_preparation` | Text (nullable) | Description of sample preparation procedure. |
| `particle_size_fraction` | String (100) (nullable) | Particle-size fraction of the sample (e.g., `<45µm`, `<2mm`). |
| `test_method` | String (255) (nullable) | The test method or procedure followed. |
| `testing_standard` | String (255) (nullable) | The testing standard referenced (e.g., `IS 3812`, `ASTM C593`). |
| `instrument_or_laboratory` | String (255) (nullable) | The instrument or laboratory where the measurement was taken. |
| `measurement_duration_minutes` | Integer (nullable) | Duration of the measurement. |
| `environmental_conditions` | Text (nullable) | Additional environmental conditions (e.g., `ambient pressure`, `controlled humidity`). |

**Key principle**: Missing conditions are represented by NULL values; conditions are never inferred or assumed. Two measurements with different measurement bases or test methods are not considered directly comparable without an explicit conversion.

## Evidence Provenance Integration

Every `MaterialPropertyObservation` preserves its provenance through linkage to evidence records:

### EvidenceRecord Integration

A `PropertyObservation` should be traceable to:

1. **Source document** — via `evidence_record_id` linking to an `EvidenceRecord`.
2. **Extraction version** — via `extraction_version_id` linking to the `ExtractionVersion` that produced the observation.
3. **Page, sheet, row, table, or cell** — recorded within the `EvidenceRecord` model.
4. **Original extracted text** — preserved in the evidence record's `extracted_text` or equivalent field.
5. **Extraction method** — recorded in the `EvidenceRecord` or via `source_type`.
6. **Measurement method, if reported** — via `test_standard` and `measurement_method` on the observation.
7. **Organisation** — via `organisation_id`.
8. **Uploading or reviewing actor** — via `corrected_by_user_id` in the `observation_versions` audit trail.

### Multiple Evidence Records

Multiple `EvidenceRecord` records may link to a single `MaterialPropertyObservation` if the use case requires corroboration. This supports scenarios where:
- The same property appears on multiple pages of a report.
- Multiple extraction methods were used.
- Different laboratories reported the same property.

**Do not treat OCR confidence as scientific measurement accuracy.** `confidence_score` reflects extraction confidence (e.g., OCR quality), not scientific measurement accuracy. These are separate concepts.

## Property Validation

Property-specific validation uses the existing `material_property_definitions` and unit dimensions. Validation outcomes:

| Outcome | Criteria |
|---|---|
| `VALID` | - Correct data type (numeric, text, or boolean as appropriate).
- Correct unit dimension (matches the property definition's `measurement_dimension`).
- Valid numeric representation (no NaN, no infinite values).
- Missing values are allowed (recorded as `NULL`).
- Invalid units are flagged.
- Conflicting values are flagged.
- Measurement basis is consistent with the property definition's expectations.
- Property applicability is checked against the material family.
- Reported measurement method is valid for the property. |
| `VALID_WITH_WARNINGS` | Data passes basic validation but anomalies are flagged (e.g., value outside expected range, but no authoritative threshold exists to reject it). |
| `INCOMPLETE` | Required values or conditions are missing. |
| `INVALID` | - Incorrect data type for the property category.
- Invalid unit dimension (e.g., reporting length as weight).
- Cannot parse the value as a valid numeric/string/boolean.
- Reported unit is not in the property's `valid_measurement_units` list and no conversion is available.
- Conflicting values from the same source.
- Measurement basis is missing for a condition-dependent property. |
| `REQUIRES_REVIEW` | An anomaly detected that does not automatically qualify as `INVALID` but requires human or technical review. Examples: unusual but valid value, value near a borderline threshold, missing measurement conditions. |

**Important**:
- Do not invent universal scientific thresholds.
- Do not automatically reject a measurement simply because it is unusual.
- Where domain-specific limits are supported by authoritative references, record the reference and its applicability.
- Otherwise, flag anomalies without declaring them scientifically invalid.

## Evidence Reliability Classifications

Source reliability is assessed through separate dimensions, not collapsed into a single scientific confidence value:

| Classification | Description |
|---|---|
| `PRIMARY_LAB_REPORT` | Original laboratory report from the testing facility. Most reliable for direct measurements. |
| `CERTIFIED_TEST_REPORT` | Certified test report from an accredited laboratory. Reliable with accreditation verification. |
| `INDUSTRIAL_PROCESS_RECORD` | Record from an industrial process monitoring system. Reliable for process-controlled measurements. |
| `REGULATORY_REPORT` | Report submitted to a regulatory body. Reliable for compliance-related measurements. |
| `PEER_REVIEWED_PUBLICATION` | Peer-reviewed scientific publication. Reliable for scientifically validated findings. |
| `TECHNICAL_SPECIFICATION` | Technical specification or datasheet. Reliable for manufacturer-declared values. |
| `ORGANISATION_DECLARATION` | Declaration or statement by the organisation. Reliable for self-reported data, subject to verification. |
| `SECONDARY_SOURCE` | Secondary source referencing primary data. Less reliable; provenance chain should be verified. |
| `UNKNOWN` | Reliability cannot be determined from available information. |

**These are provenance categories, not automatic rankings of truth.** Reliability assessment must be explainable. Each classification should be traceable to the specific source document or evidence record. Do not claim statistical calibration unless calibration experiments have actually been conducted.

## Observation Review Workflow

The property confirmation workflow allows reviewers to:

1. **View extracted property name**, extracted value, original unit, and source evidence.
2. **Correct the property mapping** if the automated extraction mapped to the wrong property definition.
3. **Correct the value** if the extracted value is erroneous.
4. **Correct the unit** if the wrong unit was extracted.
5. **Mark the observation as confirmed** → status changes to `VERIFIED`.
6. **Reject an incorrect extraction** → status changes to `REJECTED`.
7. **Mark the test as unreadable** → status changes to `REJECTED` with appropriate note.
8. **Mark a test as missing** → observation not created; noted as a gap.

**Record the original extracted value and every human correction.** The `raw_value` is always preserved, and the `observation_versions` audit trail records who made corrections and why.

**Do not silently replace extraction history.** Every correction creates a new `observation_version` record, preserving the previous state.

## Quantitative Property Statistics

For quantitative properties, descriptive statistical summaries support:

| Statistic | Requirement |
|---|---|
| `Observation count` | Include only eligible observations. |
| `Minimum` | Eligible observations only. |
| `Maximum` | Eligible observations only. |
| `Mean` | Eligible observations only; n ≥ 2. |
| `Median` | Eligible observations only; n ≥ 2. |
| `Standard deviation` | Eligible observations only; n ≥ 3. |
| `Interquartile range (IQR)` | Eligible observations only; n ≥ 4. |
| `Percentiles` | Eligible observations only; n ≥ 5 per percentile. |

**Requirements**:
- Include only eligible observations (typically `VERIFIED` status).
- Distinguish verified from unverified data.
- Allow organisation and facility filters.
- Support time-window filters.
- Never mix incompatible units.
- Never combine measurements with incompatible bases without an explicit conversion.
- Preserve individual observation references.

**A summary must disclose**:
- Number of observations included.
- Number excluded.
- Exclusion reasons.
- Unit.
- Measurement basis.
- Applicable filters.
- Time window.
- Statistical method.

**Do not**:
- Present a mean as a representative universal property of the material.
- Produce misleading statistics from insufficient samples.

**Define and document minimum sample requirements for each statistic** (see table above).

## Text and Boolean Properties

Properties such as colour and physical state may be qualitative. These are supported via:

- `text_value` for free-text descriptions (e.g., "grey", "granular", "plastic").
- `boolean_value` for true/false properties (e.g., "pass/fail", "present/absent").

**Do not force every property into numeric form.** The model explicitly supports `text_value` and `boolean_value` as first-class value types. A property is classified as quantitative or qualitative via the `property_definition`'s `data_type` field and `is_quantitative` flag.

**Preserve original source values and units.** Even when a text or boolean equivalent exists, the `raw_value` is always preserved exactly as extracted.

## API Endpoints (Property Observations)

| Endpoint | Method | Description |
|---|---|---|
| `GET /api/v1/material-intelligence/profiles/{profile_id}/observations` | List observations for a profile, optionally filtered by status. |
| `POST /api/v1/material-intelligence/profiles/{profile_id}/observations` | Create a new property observation for a profile. |
| `GET /api/v1/material-intelligence/observations/{observation_id}` | Retrieve a specific observation with full details. |
| `PATCH /api/v1/material-intelligence/observations/{observation_id}/review` | Review and confirm (`VERIFIED`) or reject (`REJECTED`) an observation. |
| `POST /api/v1/material-intelligence/observations/{observation_id}/supersede` | Supersede an observation with a new version, preserving the original in the audit trail. |

**All endpoints enforce**:
- Organisation isolation.
- Role-based permissions.
- Input validation.
- Provenance preservation.

## Known Limitations

- Raw values are always preserved, but normalised values may not exist for qualitative properties.
- Measurement conditions may be partially reported; missing fields are NULL and should not be inferred.
- Confidence scores reflect extraction quality, not scientific accuracy.
- Statistical summaries require minimum sample counts; insufficient samples are flagged.
- Text and boolean properties are supported but may have limited statistical analysis.
- Cross-organisation observation access is restricted by tenant isolation.