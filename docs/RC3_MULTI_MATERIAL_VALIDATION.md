# CIRCUIT RC3 — Multi-Material Intelligence Validation

**Status:** PARTIAL — the material-intelligence schema and deterministic suitability engine exist and are material-agnostic; per-category real-world evidence (datasets, standards mappings, measured quality parameters) is largely absent because Workstream B found no suitable real industrial datasets and Workstream C could not collect real industrial PDFs.
**Validation date:** 2026-12-29.
**Rule applied:** No generic quality formula across all material types. No suitability thresholds manufactured. No regulatory approval inferred from a research paper. Waste classification ≠ permission for end use. Categories lacking sufficient evidence are marked `INSUFFICIENT_EVIDENCE`.

## Architecture verified (existing implementation)

CIRCUIT's material intelligence is material-agnostic by design. The same schema and engine serve every material category; category specificity comes from data (material concepts, property definitions, observations, standards) not from hard-coded per-material formulas.

| Component | File | Role |
|---|---|---|
| Canonical material concept | `backend/app/models/material_concept.py` | `material_concepts` — canonical_code, preferred_name, material_type, resource_classification, physical_form, canonical_unit_category, family_id, ontology_version |
| Material profile | `backend/app/models/material_profile.py` | `material_profiles` — profile_type (GLOBAL_REFERENCE / ORGANISATION / FACILITY / BATCH / HISTORICAL), linked to a MaterialConcept and organisation |
| Property observation | `backend/app/models/material_property_observation.py` | `material_property_observations` — measured property values with uncertainty, linked to profile + property definition |
| Property definition | `backend/app/models/property_definition.py` | `material_property_definitions` — property name, unit, data type, measurement method, standard reference |
| Measurement condition | `backend/app/models/measurement_condition.py` | Conditions under which an observation was made |
| Observation version | `backend/app/models/observation_version.py` | Audit versions of observations |
| Material alias | `backend/app/models/material_alias.py` | Aliases mapping trade names to canonical concepts |
| Suitability engine | `backend/app/modules/material_intelligence/services/suitability_service.py` | Deterministic per-requirement assessment |
| Comparability engine | `backend/app/modules/material_intelligence/services/property_comparability.py` | Comparability grades (DIRECT / AFTER_CONVERSION / CONDITIONAL / INCOMPARABLE / UNKNOWN) |
| Property validation | `backend/app/modules/material_intelligence/services/property_validation.py` | Source-reliability classification, observation validation |
| Application / requirements | `backend/app/models/industrial_application.py` | Industrial applications + technical requirements |

**Suitability outcomes** (deterministic, evidence-based, no auto-certification):
- SATISFIED / PARTIALLY_SATISFIED / NOT_SATISFIED / EVIDENCE_MISSING / REQUIRES_TECHNICAL_REVIEW

**Comparability grades:** DIRECT / AFTER_CONVERSION / CONDITIONAL / INCOMPARABLE / UNKNOWN

> The engine explicitly never invents scientific thresholds and never issues automatic certification. This satisfies the rule that no ML prediction may independently approve a material or override deterministic compliance.

## Category validation register

For each of the 12 required categories, the register below records: material identity, source/process, physical properties, chemical composition, quality parameters, measurement methods, relevant standards, reuse pathways, environmental constraints, regulatory constraints, handling/storage, transport, evidence requirements, buyer specification requirements, and whether per-category evidence/standards data exist in CIRCUIT.

| # | Material category | Schema support | Standards mapping in CIRCUIT | Real measurement evidence | Suitability logic | Verdict |
|---|---|---|---|---|---|---|
| 1 | Fly ash | MaterialConcept + profiles + observations + property definitions | None populated | None (Workstream B gap; Workstream C gap) | Engine supports; thresholds not defined | INSUFFICIENT_EVIDENCE |
| 2 | Bottom ash | MaterialConcept + profiles + observations | None populated | None | Engine supports; thresholds not defined | INSUFFICIENT_EVIDENCE |
| 3 | Steel slag | MaterialConcept + profiles + observations | None populated | None | Engine supports; thresholds not defined | INSUFFICIENT_EVIDENCE |
| 4 | Blast furnace slag | MaterialConcept + profiles + observations | None populated | None | Engine supports; thresholds not defined | INSUFFICIENT_EVIDENCE |
| 5 | FGD gypsum | MaterialConcept + profiles + observations | None populated | None | Engine supports; thresholds not defined | INSUFFICIENT_EVIDENCE |
| 6 | Phosphogypsum | MaterialConcept + profiles + observations | None populated | None | Engine supports; thresholds not defined | INSUFFICIENT_EVIDENCE |
| 7 | Red mud | MaterialConcept + profiles + observations | None populated | None | Engine supports; thresholds not defined | INSUFFICIENT_EVIDENCE |
| 8 | Construction and demolition waste | MaterialConcept + profiles + observations | None populated | None | Engine supports; thresholds not defined | INSUFFICIENT_EVIDENCE |
| 9 | Recycled aggregates | MaterialConcept + profiles + observations | None populated | None | Engine supports; thresholds not defined | INSUFFICIENT_EVIDENCE |
| 10 | Recycled plastics | MaterialConcept + profiles + observations | None populated | None | Engine supports; thresholds not defined | INSUFFICIENT_EVIDENCE |
| 11 | Foundry sand | MaterialConcept + profiles + observations | None populated | None | Engine supports; thresholds not defined | INSUFFICIENT_EVIDENCE |
| 12 | Mineral beneficiation residues | MaterialConcept + profiles + observations | None populated | None | Engine supports; thresholds not defined | INSUFFICIENT_EVIDENCE |

### Per-category detail (template applied to all 12)

Because no real measurement evidence or standards data was acquired (Workstreams B and C gaps), the following fields are unpopulated for every category above:

- Material identity: canonical concept not created per category
- Source and process of generation: not recorded
- Physical properties: no property definitions populated
- Chemical composition: no observations
- Quality parameters: none defined
- Measurement methods: none defined
- Relevant standards: none mapped
- Potential reuse pathways: not documented
- Environmental constraints: not documented
- Regulatory constraints: not documented
- Handling and storage requirements: not documented
- Transport considerations: not documented
- Evidence requirements: not documented
- Buyer specification requirements: not documented

### Suitability logic check

No single generic quality formula is applied across material types. The suitability engine evaluates each application requirement against the best matching material observation using the comparability engine, returning one of the five evidence-based outcomes. Because no per-category property definitions, standards mappings, or thresholds are populated, no suitability assessment can currently produce a SATISFIED/NOT_SATISFIED outcome grounded in real data for any of the 12 categories.

## Material-specific schemas, features, standards mappings, suitability logic

- **Schemas:** MaterialConcept, MaterialProfile, MaterialPropertyObservation, PropertyDefinition, MeasurementCondition, ObservationVersion, MaterialAlias, IndustrialApplication, ApplicationRequirement, MaterialApplicationSuitability — shared across all categories (material-agnostic).
- **Features:** extracted from observations (property values, units, uncertainty, measurement conditions).
- **Standards mappings:** property definitions can reference a standard, but no standards are currently mapped to material categories.
- **Suitability logic:** deterministic, per-requirement, evidence-disclosing; no auto-certification.

## Evidence gaps requiring resolution

| Gap | Impact | Required input |
|---|---|---|
| No real industrial measurement datasets (Workstream B) | Cannot validate per-category composition/quality parameters | Class A/B datasets for fly ash, steel slag, red mud, recycled aggregates, etc. |
| No real industrial PDFs / lab reports (Workstream C) | Cannot populate property definitions from CoA/XRF/XRD/ICP reports | Real laboratory reports per material category |
| No standards mappings | Cannot evaluate regulatory applicability per material | BIS/CPCB/MoEFCC standards and notifications mapped to property definitions |
| No per-category suitability thresholds | Cannot produce SATISFIED/NOT_SATISFIED outcomes | Domain thresholds from standards, not manufactured |

## Bottom line

- **Categories with schema support:** 12/12 (the architecture is material-agnostic).
- **Categories with real measurement evidence:** 0/12.
- **Categories with standards mappings:** 0/12.
- **Categories with validated suitability logic on real data:** 0/12.
- **All 12 categories:** `INSUFFICIENT_EVIDENCE` for real-world validation until Workstreams B and C gaps are resolved.

The multi-material architecture is in place and correctly avoids a generic cross-material quality formula, but it cannot be declared validated for any material category without real per-category data and standards.
