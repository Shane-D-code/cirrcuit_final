# Material Ontology

## Overview

The material ontology in CIRCUIT provides a structured classification of industrial materials and their properties. It supports the material intelligence features introduced in Batch 03 Prompt 02, enabling standardised property definitions, profile types, and evidence-calibrated characterisation.

## Material Concepts

### `MaterialConcept`

A canonical representation of a material type. Each `MaterialConcept` has:

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key. |
| `canonical_code` | String (64) | Short code identifying the material type (e.g., `FLY_ASH`, `BFS_SLAG`). |
| `preferred_name` | String (255) | Human-readable preferred name (e.g., "Fly Ash". |
| `description` | Text (nullable) | Free-text description of the material. |
| `family_id` | UUID (nullable) | Foreign key to `material_families`. Groups related materials. |
| `material_type` | String (100) (nullable) | The material type category (e.g., "Combustion Residue", "Metallurgical Slag"). |
| `resource_classification` | String (100) (nullable) | Resource classification (e.g., "By-product", "Waste", "Secondary material"). |
| `physical_form` | String (100) (nullable) | Physical form at room temperature (e.g., "Powder", "Granular", "Pellet"). |
| `canonical_unit_category` | String (100) (nullable) | Category of units typically used (e.g., "Percentage", "Density", "Strength"). |
| `ontology_version` | String (64) (nullable) | Version of the ontology this concept belongs to. |
| `lifecycle_status` | String (64) | One of: `ACTIVE`, `RETIRED`, `DEPRECATED`. |
| `created_at` | DateTime | Timestamp of creation. |
| `updated_at` | DateTime | Timestamp of last update. |

### `MaterialFamily`

A hierarchical category group for material concepts.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key. |
| `name` | String (255) | Family name (e.g., "Combustion Residues", "Metallurgical Slags"). |
| `description` | Text (nullable) | Family description. |
| `parent_family_id` | UUID (nullable) | Foreign key to itself for sub-families. |
| `lifecycle_status` | String (64) | One of: `ACTIVE`, `RETIRED`. |
| `created_at` | DateTime | Timestamp of creation. |

### `MaterialAlias`

An alternative name or terminology for a `MaterialConcept`, supporting legacy or site-specific labels.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key. |
| `material_concept_id` | UUID | Foreign key to `material_concepts`. |
| `alias_name` | String (255) | The alias name. |
| `source_organisation` | String (255) (nullable) | The organisation that uses this alias. |
| `is_primary` | Boolean | Whether this is the primary alias for the concept. |
| `created_at` | DateTime | Timestamp of creation. |

### `MaterialRelationship`

A relationship between two material concepts, supporting hierarchical or compositional links.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key. |
| `source_material_id` | UUID | Foreign key to `material_concepts`. The source concept. |
| `target_material_id` | UUID | Foreign key to `material_concepts`. The target concept. |
| `relationship_type` | String (100) | Type of relationship (e.g., "composition_of", "alternative_for", "improves"). |
| `description` | Text (nullable) | Free-text description of the relationship. |
| `strength_or_ratio` | Float (nullable) | Strength proportion or ratio, if applicable. |
| `lifecycle_status` | String (64) | One of: `ACTIVE`, `RETIRED`. |
| `created_at` | DateTime | Timestamp of creation. |

## Property Definitions

### `MaterialPropertyDefinition`

The registry of scientifically defined material properties. Each property definition supports standardised observation and comparison.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key. |
| `property_code` | String (64) | Short code identifying the property (e.g., `SIO2`, `CAO`, `COMPRESSIVE_STRENGTH`). |
| `preferred_name` | String (255) | Human-readable preferred name (e.g., "Silica dioxide (SiO2)"). |
| `description` | Text (nullable) | Free-text description of the property. |
| `property_category` | String (100) | Category of the property (e.g., "Chemical", "Physical", "Mechanical", "Functional", "Operational"). |
| `data_type` | String (50) | One of: `NUMERIC`, `TEXT`, `BOOLEAN`. Determines how values are stored. |
| `measurement_dimension` | String (64) | The physical dimension (e.g., `percentage`, `g/cm3`, `MPa`, `W/(m·K)`). |
| `canonical_unit` | String (64) (nullable) | The canonical unit for numeric properties (e.g., `%`, `g/cm3`, `MPa`). |
| `is_quantitative` | Boolean | Whether the property supports numeric measurement and statistics. |
| `is_condition_dependent` | Boolean | Whether the property value depends on measurement conditions (e.g., temperature, basis). |
| `is_identity_defining` | Boolean | Whether the property is essential for material identification. |
| `applicable_material_types` | String[] (nullable) | Array of material codes this property applies to. |
| `valid_measurement_units` | String[] (nullable) | List of units known to be valid for this property. |
| `min_value` | Float (nullable) | Minimum observed or permitted value, if defined. |
| `max_value` | Float (nullable) | Maximum observed or permitted value, if defined. |
| `ontology_version` | String (64) (nullable) | Version of the ontology this property belongs to. |
| `is_active` | Boolean | Whether the property definition is active and available for observation. |
| `created_at` | DateTime | Timestamp of creation. |
| `updated_at` | DateTime | Timestamp of last update. |

**Index**: `ix_material_property_definitions_measurement_dimension` on `measurement_dimension`.
**Unique constraint**: `uq_material_property_definitions_code` on `property_code`.

## Profile Types and Scoping

### Profile Type hierarchy

| Profile Type | organisation_id | facility_reference | batch identity | Scope |
|---|---|---|---|---|
| `GLOBAL_REFERENCE` | NULL | any (informational only) | N/A | Global, not facility-specific. Read-only for ordinary users. |
| `ORGANISATION` | Set (own org) | NULL | N/A | Organisation-specific. Isolated from other organisations. |
| `FACILITY` | NULL | Set (specific facility) | N/A | Facility-specific. Scoped to `facility_reference`. |
| `BATCH` | NULL | NULL | Set (specific batch/lot) | Batch-specific. Retains batch identity and measurement period. |
| `HISTORICAL` | NULL | NULL | N/A | Historical. Preserved immutably; corrections create new versions. |

### Important Distinctions

1. **Global reference profiles must not be treated as measured profiles of a specific facility.**
   - `organisation_id` is `NULL`.
   - `profile_type = 'GLOBAL_REFERENCE'`.
   - Read-only for VIEWER role users.

2. **Organisation profiles must not expose confidential observations to another organisation.**
   - Each organisation can only observe its own profiles.
   - Cross-organisation queries are scoped by the authenticated user's organisation.
   - A profile's `organisation_id` matches the authenticated user's organisation.

3. **Batch profiles must retain their batch identity and measurement period.**
   - `profile_type = 'BATCH'`.
   - `profile_name` includes batch identifier or lot number.
   - Observations linked to a batch profile retain the sample's batch identifier.
   - Measurement conditions are preserved and not overwritten.

## Evidence and Provenance in the Ontology

The ontology supports evidence-calibrated material characterisation through:

- **`EvidenceRecord` linkage**: Each `MaterialPropertyObservation` links to an `EvidenceRecord` providing the source document, page, table, and cell.
- **`ExtractionVersion` tracking**: Observations can be traced to the extraction job version that produced them.
- **`observation_versions` audit trail**: When observations are corrected, version records preserve the historical state.
- **`confidence_score`**: Extraction confidence, separate from scientific measurement uncertainty.
- **`source_type`**: Classification of the source reliability (e.g., `PRIMARY_LAB_REPORT`, `PEER_REVIEWED_PUBLICATION`).

These ontology entities ensure that every material property observation is traceable to its source and that the confidence and uncertainty dimensions are preserved separately.

## Material Property Categories

Property definitions are organised into categories:

### Chemical Properties

- `SiO2` (Silica dioxide) - percentage, g/100g
- `Al2O3` (Aluminium oxide) - percentage, g/100g
- `Fe2O3` (Iron oxide) - percentage, g/100g
- `CaO` (Calcium oxide) - percentage, g/100g
- `MgO` (Magnesium oxide) - percentage, g/100g
- `SO3` (Sulphur trioxide) - percentage, g/100g
- `Cl` (Chloride) - percentage, g/100g
- `pH` - pH units
- `Loss on ignition` - percentage
- `Heavy metal concentration` - ppm, mg/kg

### Physical Properties

- `Particle size` - mm, µm, %
- `Fineness` - m²/kg, cm²/g
- `Density` - g/cm³, kg/m³, lb/ft³
- `Specific gravity` - ratio (dimensionless)
- `Moisture content` - percentage, g/100g, g/kg
- `Water absorption` - percentage
- `Surface area` - m²/kg, cm²/g
- `Bulk density` - g/cm³, kg/m³

### Mechanical and Functional Properties

- `Compressive strength` - MPa, psi
- `Strength activity index` - percentage
- `Setting time` - minutes, hours
- `Flow characteristics` - mm (flow diameter)
- `Abrasion resistance` - Los Angeles value, % loss

### Operational and Environmental Properties

- `Leachability` - mg/L ( leachate concentration)
- `Solubility` - g/L, mg/L
- `Stability` - qualitative (pass/fail)
- `Contaminant concentration` - ppm, mg/kg

## Ontology Version Management

Each ontology entity has an `ontology_version` field. When the ontology is updated:

- A new version string is assigned (e.g., `ontology_v1.2.0`).
- Previous versions are preserved; historical observations retain their original version.
- New observations may reference the latest version.
- The `ontology_version` is included in audit events and report metadata.

**Do not silently change old evaluation results.** If a standard or ontology is amended, create a new version and preserve the previous one. Historical results retain their original ontology version.

## API Context

The material ontology is exposed through the backend API and consumed by the frontend as:

- `GET /material-property-definitions` — List all property definitions.
- `GET /material-concepts` — List all material concepts.
- `GET /material-property-definitions/{property_code}` — Get a specific property definition.
- `GET /material-concepts/{code}` — Get a specific material concept.

These endpoints support the material profile and property observation workflows introduced in Batch 03 Prompt 02.

## Known Limitations

- The ontology is extensible but initially populated from Batch 01 foundational material categories.
- New property definitions can be added without code changes to the observation model, via the property registry.
- Material concepts are extensible but must be explicitly created; the system does not auto-generate concepts from report terminology.
- Ontology versioning preserves historical integrity but requires manual version string management.
- Cross-organisation ontology access is restricted by tenant isolation.