# Scientific Material Profiles

## Overview

Material profiles in CIRCUIT are structured, evidence-backed scientific representations of industrial materials. A material profile is **not** a generic collection of numbers — it is a traceable scientific representation of a particular material, observed under particular conditions, supported by identifiable evidence and explicit uncertainty.

Profiles distinguish between eight categories of information:

1. **Canonical material definition** — linked to a `MaterialConcept` with a preferred name and family classification.
2. **Material-specific measured observations** — first-class `MaterialPropertyObservation` records with raw and normalised values.
3. **Facility-specific material characteristics** — profiles scoped to a specific facility reference.
4. **Batch-specific measurements** — profiles retaining batch identity and measurement period.
5. **Historical measurements** — preserved via `observation_versions` audit trail, never overwritten.
6. **Generic reference information** — `GLOBAL_REFERENCE` profiles that provide general material information without facility scoping.
7. **Derived or calculated properties** — properties computed from raw observations with explicit provenance.
8. **Unverified information** — observations pending human review with `UNVERIFIED` or `PENDING_REVIEW` status.

## Profile Types

| Profile Type | Description | Key Constraints |
|---|---|---|
| `GLOBAL_REFERENCE` | Global reference profile, not tied to a specific facility or organisation. | Must not be treated as a measured profile of a specific facility. Read-only for ordinary tenant users. |
| `ORGANISATION` | Profile specific to an organisation's materials. | Must not expose confidential observations to another organisation. |
| `FACILITY` | Profile specific to a facility's material characteristics. | Scoped to facility_reference where permitted. |
| `BATCH` | Profile representing material from a specific batch/lot. | Must retain its batch identity and measurement period. |
| `HISTORICAL` | Profile representing historical material data. | Preserved immutably; corrections create new versions. |

## MaterialProfile Model

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `material_concept_id` | UUID | Foreign key to `material_concepts`. Links to the canonical material definition. |
| `organisation_id` | UUID (nullable) | Organisation scope. `NULL` for `GLOBAL_REFERENCE` profiles. |
| `profile_type` | String (64) | One of: `GLOBAL_REFERENCE`, `ORGANISATION`, `FACILITY`, `BATCH`, `HISTORICAL`. |
| `profile_name` | String (255) | Human-readable profile name. |
| `description` | Text (nullable) | Free-text description. |
| `geographic_scope` | String (255) (nullable) | Geographic region or location scope. |
| `industrial_sector` | String (255) (nullable) | Industrial sector the material belongs to. |
| `facility_reference` | String (255) (nullable) | Facility name or identifier where measurements were taken. |
| `source_classification` | String (100) (nullable) | Classification of the source (e.g., `PRIMARY_LAB_REPORT`, `TECHNICAL_SPECIFICATION`). |
| `profile_status` | String (64) | One of: `ACTIVE`, `ARCHIVED`, `SUPERSEDED`. |
| `created_at` | DateTime | Timestamp of profile creation. |
| `updated_at` | DateTime | Timestamp of last update. |

## MaterialPropertyObservation Model

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `material_profile_id` | UUID | Foreign key to `material_profiles`. |
| `material_concept_id` | UUID | Foreign key to `material_concepts`. |
| `property_definition_id` | UUID | Foreign key to `material_property_definitions`. |
| `property_name` | String (255) | The property name as extracted or defined. |
| `canonical_property` | String (255) (nullable) | Canonical property name from the property registry. |
| `raw_value` | Text | The original reported value, preserved exactly as extracted. |
| `numeric_value` | Float (nullable) | Normalised numeric value, where applicable. |
| `text_value` | String (nullable) | Qualitative value for non-numeric properties (e.g., colour, physical state). |
| `boolean_value` | Boolean (nullable) | Binary true/false property value. |
| `raw_unit` | String (64) (nullable) | The unit as reported in the source. |
| `canonical_unit` | String (64) (nullable) | The canonical unit from the property definition. |
| `normalised_value` | Float (nullable) | Value converted to canonical unit, if applicable. |
| `measurement_basis` | String (255) (nullable) | Dry, wet, as-received, or other basis. |
| `measurement_method` | String (255) (nullable) | The test method used. |
| `test_standard` | String (255) (nullable) | The standard against which the test was performed. |
| `sample_identifier` | String (255) (nullable) | Unique sample identifier. |
| `sample_date` | DateTime (nullable) | Date the sample was taken. |
| `measurement_date` | DateTime (nullable) | Date the measurement was taken. |
| `observed_at` | DateTime | Timestamp of when the observation was recorded. |
| `source_type` | String (100) (nullable) | Type of source (e.g., `PRIMARY_LAB_REPORT`, `EXTRACTION`, `MANUAL_ENTRY`). |
| `evidence_record_id` | UUID (nullable) | Foreign key to `evidence_records`. Links to the source document. |
| `extraction_version_id` | UUID (nullable) | Foreign key to `extraction_versions`. Links to the extraction job version. |
| `organisation_id` | UUID | The organisation that provided the observation. |
| `facility_reference` | String (255) (nullable) | Facility where the measurement was taken. |
| `observation_status` | String (64) | One of: `VERIFIED`, `UNVERIFIED`, `PENDING_REVIEW`, `REJECTED`, `SUPERSEDED`. |
| `confidence_score` | Float (nullable) | Extraction confidence score, separate from scientific uncertainty. |
| `is_superseded` | Boolean | True if this observation has been superseded by a newer version. |
| `superseded_by_version_id` | UUID (nullable) | Links to the `observation_versions` record that supersedes this one. |
| `created_at` | DateTime | Timestamp of creation. |
| `updated_at` | DateTime | Timestamp of last update. |

## MeasurementCondition Model

Captures the environmental and experimental conditions under which a property measurement was taken.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `material_property_observation_id` | UUID | Foreign key to `material_property_observations`. |
| `temperature_celsius` | Float (nullable) | Measurement temperature in Celsius. |
| `pressure_pa` | Float (nullable) | Measurement pressure in Pascals. |
| `moisture_basis` | String (50) (nullable) | Basis for moisture reporting. |
| `dry_wet_basis` | String (10) (nullable) | `dry` or `wet` basis indicator. |
| `sample_preparation` | Text (nullable) | Description of sample preparation procedure. |
| `particle_size_fraction` | String (100) (nullable) | Particle-size fraction of the sample. |
| `test_method` | String (255) (nullable) | The test method or procedure followed. |
| `testing_standard` | String (255) (nullable) | The testing standard referenced. |
| `instrument_or_laboratory` | String (255) (nullable) | The instrument or laboratory where measurement was taken. |
| `measurement_duration_minutes` | Integer (nullable) | Duration of the measurement. |
| `environmental_conditions` | Text (nullable) | Additional environmental conditions. |
| `created_at` | DateTime | Timestamp of creation. |
| `updated_at` | DateTime | Timestamp of last update. |

**Key principle:** Missing conditions are represented by NULL values; conditions are never inferred or assumed.

## ObservationVersion Model (Audit Trail)

When a measurement is corrected or superseded, a new version record is created rather than overwriting the previous one. This preserves the complete audit trail of all changes to a measurement.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `observation_id` | UUID | Foreign key to `material_property_observations`. |
| `version_number` | Integer | Sequential version number. |
| `raw_value` | Text | The raw value at this version. |
| `numeric_value` | Float (nullable) | The numeric value at this version. |
| `raw_unit` | String (64) (nullable) | The raw unit at this version. |
| `canonical_unit` | String (64) (nullable) | The canonical unit at this version. |
| `measurement_basis` | String (255) (nullable) | The measurement basis at this version. |
| `measurement_method` | String (255) (nullable) | The measurement method at this version. |
| `test_standard` | String (255) (nullable) | The test standard at this version. |
| `sample_identifier` | String (255) (nullable) | The sample identifier at this version. |
| `sample_date` | DateTime (nullable) | The sample date at this version. |
| `measurement_date` | DateTime (nullable) | The measurement date at this version. |
| `observed_at` | DateTime | The observed-at timestamp. |
| `source_type` | String (100) (nullable) | The source type at this version. |
| `evidence_id` | UUID (nullable) | Foreign key to `evidence_records`. |
| `extraction_version_id` | UUID (nullable) | Foreign key to `extraction_versions`. |
| `organisation_id` | UUID | The organisation at this version. |
| `facility_reference` | String (255) (nullable) | The facility reference at this version. |
| `review_status` | String (64) | The review status at this version. |
| `confidence_score` | Float (nullable) | The confidence score at this version. |
| `correction_reason` | Text (nullable) | The reason for the correction. |
| `corrected_by_user_id` | UUID | The user who made the correction. |
| `created_at` | DateTime | Timestamp of version creation. |

**Key principle:** Original observations remain accessible. Corrections create new version records. Historical results retain their original rule version.

## Evidence-Provenance Integration

Every `MaterialPropertyObservation` must preserve its provenance:

- **Source evidence**: Linkable to an `EvidenceRecord` (document, page, table, cell).
- **Extraction version**: Traceable to the `ExtractionVersion` that produced it.
- **Original extracted text**: Preserved for audit and review.
- **Measurement method**: If reported, linked via `test_standard` and `measurement_method`.
- **Organisation**: The reporting organisation is recorded via `organisation_id`.
- **Uploading/reviewing actor**: `corrected_by_user_id` in `observation_versions` tracks who made changes.

A property observation should be traceable to:
1. Source document (via `evidence_record_id`).
2. Extraction version (via `extraction_version_id`).
3. Page, sheet, row, table, or cell within the source document.
4. Original extracted text.
5. Extraction method.
6. Measurement method, if reported.
7. Organisation.
8. Uploading or reviewing actor where available.

Multiple evidence records may link to a single observation if the use case requires corroboration.

**Separate concepts** (must not be collapsed):
- Source evidence
- Extraction confidence (`confidence_score`)
- Scientific measurement uncertainty (preserved in original values)
- Human verification (`observation_status`)

## Property Validation

Validation uses existing `material_property_definitions` and unit dimensions. Outcomes:

| Outcome | Meaning |
|---|---|
| `VALID` | Correct data type, correct unit dimension, valid numeric representation. |
| `VALID_WITH_WARNINGS` | Data is valid but anomalies are flagged. |
| `INCOMPLETE` | Missing values or conditions. |
| `INVALID` | Incorrect data type, invalid units, conflicting values. |
| `REQUIRES_REVIEW` | Anomaly detected; does not automatically reject. |

**Important**:
- Do not invent universal scientific thresholds.
- Do not automatically reject a measurement simply because it is unusual.
- Where domain-specific limits are supported by authoritative references, record the reference and its applicability.
- Otherwise, flag anomalies without declaring them scientifically invalid.

## Evidence Reliability Classifications

Source reliability is assessed through separate dimensions, not collapsed into a single confidence value:

| Classification | Description |
|---|---|
| `PRIMARY_LAB_REPORT` | Original laboratory report from the testing facility. |
| `CERTIFIED_TEST_REPORT` | Certified test report from an accredited laboratory. |
| `INDUSTRIAL_PROCESS_RECORD` | Record from an industrial process monitoring system. |
| `REGULATORY_REPORT` | Report submitted to a regulatory body. |
| `PEER_REVIEWED_PUBLICATION` | Peer-reviewed scientific publication. |
| `TECHNICAL_SPECIFICATION` | Technical specification or datasheet. |
| `ORGANISATION_DECLARATION` | Declaration or statement by the organisation. |
| `SECONDARY_SOURCE` | Secondary source referencing primary data. |
| `UNKNOWN` | Reliability cannot be determined. |

**These are provenance categories, not automatic rankings of truth.** Reliability assessment must be explainable. Do not claim statistical calibration unless calibration experiments have actually been conducted.

## Material Variability Intelligence

For quantitative properties, descriptive statistical summaries are supported over eligible observations:

| Statistic | Description |
|---|---|
| `Observation count` | Number of eligible observations included. |
| `Minimum` | Minimum value. |
| `Maximum` | Maximum value. |
| `Mean` | Arithmetic mean. |
| `Median` | Median value. |
| `Standard deviation` | Sample standard deviation. |
| `Interquartile range (IQR)` | Q3 - Q1. |
| `Percentiles` | 10th, 25th, 50th, 75th, 90th percentiles. |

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

**Minimum sample requirements** (documented per statistic):
- Mean/Median: n ≥ 2
- Standard deviation: n ≥ 3
- IQR: n ≥ 4
- Percentiles: n ≥ 5 (per percentile)

## Profile Completeness Assessment

A transparent completeness assessment evaluates whether a profile contains useful information about:

- **Chemical composition** - Presence of chemical property observations.
- **Physical properties** - Presence of physical property observations.
- **Functional properties** - Presence of functional/ mechanical property observations.
- **Operational characteristics** - Presence of operational or environmental property observations.
- **Measurement methods** - Presence of documented measurement methods.
- **Provenance** - Evidence linkage via `evidence_record_id`.
- **Measurement conditions** - Presence of `measurement_condition` records.

**Display missing property categories** so users can see what information is absent.

**Do not present completeness as scientific quality.** A profile with many unverified values must not be treated as scientifically superior to a profile with fewer well-supported measurements.

**If a completeness score is used**, document its calculation and display its dimensions. The score reflects information coverage, not scientific validity.

## Property Comparability Engine

Given two observations, the service determines whether they can be compared:

| Outcome | Meaning |
|---|---|
| `DIRECTLY_COMPARABLE` | Same property, same units, compatible conditions. |
| `COMPARABLE_AFTER_CONVERSION` | Same property, different but convertible units. |
| `CONDITIONALLY_COMPARABLE` | Same property, requires condition matching (e.g., basis). |
| `NOT_COMPARABLE` | Different properties or fundamentally incompatible dimensions. |
| `INSUFFICIENT_INFORMATION` | Not enough data to determine comparability. |

**Checks performed**:
- Same canonical property definition.
- Compatible dimensions.
- Unit conversion availability.
- Measurement basis.
- Test method.
- Temperature and pressure conditions where relevant.
- Sample preparation.
- Observation status.
- Evidence availability.

**Explicit reasons** are returned for each outcome. Do not silently convert incompatible measurements. Do not assume identical property names imply identical measurement methods.

## Historical and Version Management

- **New observations** are created with `observation_status = UNVERIFIED`.
- **Corrected observations**: The original is preserved, a new observation version is created, the actor and reason are recorded, and an audit trail is maintained.
- **Superseded observations**: Marked via `is_superseded = True` and `superseded_by_version_id`, the original remains accessible.
- **Profile updates**: `updated_at` timestamp is refreshed. Profile status can be changed to `ARCHIVED` or `SUPERSEDED`.
- **Reprocessing**: Must not silently overwrite manually verified observations. New assessments against new standard editions create new records, preserving historical results.

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `GET /api/v1/material-intelligence/profiles` | List material profiles with filtering. |
| `POST /api/v1/material-intelligence/profiles` | Create a new material profile. |
| `GET /api/v1/material-intelligence/profiles/{profile_id}` | Retrieve a specific profile. |
| `PATCH /api/v1/material-intelligence/profiles/{profile_id}` | Update a material profile. |
| `GET /api/v1/material-intelligence/profiles/{profile_id}/observations` | List observations for a profile. |
| `POST /api/v1/material-intelligence/profiles/{profile_id}/observations` | Create a new observation for a profile. |
| `GET /api/v1/material-intelligence/observations/{observation_id}` | Retrieve a specific observation. |
| `PATCH /api/v1/material-intelligence/observations/{observation_id}/review` | Review and confirm/reject an observation. |
| `POST /api/v1/material-intelligence/observations/{observation_id}/supersede` | Supersede an observation with a new version. |
| `GET /api/v1/material-intelligence/profiles/{profile_id}/statistics` | Get variability statistics for a profile. |
| `GET /api/v1/material-intelligence/profiles/{profile_id}/completeness` | Get profile completeness assessment. |
| `POST /api/v1/material-intelligence/observations/compare` | Compare two observations for comparability. |

**All APIs enforce**:
- Organisation isolation.
- Role-based permissions.
- Input validation.
- Provenance preservation.
- Pagination where needed.
- Consistent error envelopes.

**Global reference profiles** are read-only for ordinary tenant users.

## Security and Tenant Isolation

- Tenant ID is derived from the authenticated principal, never trusted from the request body.
- Every database query is scoped by organisation.
- Cross-organisation document access is prevented.
- Cross-organisation assessment access is prevented.
- File ownership is validated before download.
- Existing audit event mechanisms are applied.
- Standard and assessment records are protected against unauthorised modification.
- Cross-organisation access returns the existing secure not-found response pattern.

## Known Limitations

- Extraction confidence and scientific measurement uncertainty are separate dimensions that are not automatically combined.
- Borderline thresholds are not universally applied; property-specific configuration is required.
- Statistical summaries require minimum sample counts; results with insufficient samples are flagged as `insufficient_data`.
- Global reference profiles are read-only for ordinary users; writing requires appropriate roles.
- Property validation uses defined thresholds; where no authoritative reference exists, anomalies are flagged but not rejected.

## References

- Linked to: `DATABASE_SCHEMA.md`, `API_CONTRACTS.md`, `SECURITY.md`, `MATERIAL_ONTOLOGY.md`
- Supports: `EVIDENCE_AND_PROVENANCE_INTEGRATION.md` (conceptual), `MATERIAL_VARIABILITY_ANALYSIS.md` (conceptual)