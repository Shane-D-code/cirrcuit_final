# Property Comparability Engine

## Overview

The property comparability engine determines whether two `MaterialPropertyObservation` records can be meaningfully compared. This is essential for answering the question "Are two reported values genuinely comparable?" as required by the product objective.

## Comparability Outcomes

| Outcome | Meaning |
|---|---|
| `DIRECTLY_COMPARABLE` | Same property, same units, compatible measurement conditions. The values can be directly compared or subtracted. |
| `COMPARABLE_AFTER_CONVERSION` | Same property, different but convertible units. A conversion factor exists to translate one unit to the other. |
| `CONDITIONALLY_COMPARABLE` | Same property, requires condition matching (e.g., same measurement basis, temperature, pressure). Comparability depends on satisfying the missing condition. |
| `NOT_COMPARABLE` | Different properties or fundamentally incompatible dimensions. No common basis for comparison. |
| `INSUFFICIENT_INFORMATION` | Not enough data to determine comparability (e.g., missing property names, missing values). |

## Comparison Logic

The engine performs the following checks in order:

### 1. Property Identity Check

If the two observations have different `property_name` or `canonical_property`, the result is `NOT_COMPARABLE` with the reason "Different properties: '{prop_a}' vs '{prop_b}'".

### 2. Dimensional Compatibility Check

Checks whether the units of both observations have compatible dimensions. Uses a lookup of known dimension pairs per property type (e.g., `moisture_content` can be `percentage`, `g/100g`, `g/kg`, `wt%`). If dimensions are incompatible, the result is `NOT_COMPARABLE`.

### 3. Unit Compatibility Check

If units differ, checks whether a conversion factor is available. Known conversions include:
- Percentage ↔ g/100g ↔ g/kg ↔ wt%
- g/cm³ ↔ kg/m³ ↔ g/mL
- W/(m·K) ↔ W/cm·K

If units are not compatible (no conversion factor), the result is `NOT_COMPARABLE`. If units are identical or convertible, continues to basis check.

### 4. Measurement Basis Compatibility Check

Compares the `measurement_basis` field (dry/wet/as-received/other). If bases differ and `require_same_basis` is true, the result is `CONDITIONALLY_COMPARABLE` with a note that conditions must be accounted for. If bases match or `allow_different_conditions` is true, continues.

### 5. Observation Status Check

If either observation has `observation_status = REJECTED` or `observation_status = SUPERSEDED`, the result may be `NOT_COMPARABLE` or `INSUFFICIENT_INFORMATION` depending on the use case.

### 6. Numeric Value Check

If either observation lacks a `numeric_value` or `normalised_value`, the result is `INSUFFICIENT_INFORMATION` for quantitative comparison.

### 7. Final Outcome

If all checks pass: `DIRECTLY_COMPARABLE`. If unit conversion is needed but conditions are met: `COMPARABLE_AFTER_CONVERSION`. If conditions need matching: `CONDITIONALLY_COMPARABLE`.

## Output Detail

Each comparison returns a `PropertyComparison` object with:

| Field | Type | Description |
|---|---|---|
| `result` | ComparabilityResult | The comparability outcome. |
| `reason` | String | Human-readable explanation of the result. |
| `property_a` | String | Property name from observation A. |
| `property_b` | String | Property name from observation B. |
| `unit_a` | String (nullable) | Raw unit from observation A. |
| `unit_b` | String (nullable) | Raw unit from observation B. |
| `dimension_compat` | DimensionCompatibility | How the dimensions compare: `IDENTICAL`, `CONVERTIBLE`, `INCOMPATIBLE`, `UNKNOWN`. |
| `conversion_factor` | Float (nullable) | Factor to convert unit_a to unit_b (1.0 for identical units). |
| `conditions_match` | Boolean | Whether the measurement bases match. |
| `notes` | list[String] | Detailed breakdown of the comparison steps and findings. |

## Comparison Context

The `ComparisonContext` controls comparison constraints:

| Field | Type | Default | Description |
|---|---|---|---|
| `allow_unit_conversion` | Boolean | `True` | Whether to allow unit conversion for comparability. |
| `require_same_basis` | Boolean | `True` | Whether the measurement basis must be the same. |
| `allow_different_conditions` | Boolean | `False` | Whether different measurement conditions are allowed. |
| `minimum_confidence` | Float | `0.0` | Minimum extraction confidence required for comparison. |

## API Endpoint

`POST /api/v1/material-intelligence/observations/compare`

Request body:
```json
{
  "obs_a_id": "uuid-of-observation-a",
  "obs_b_id": "uuid-of-observation-b",
  "allow_unit_conversion": true,
  "require_same_basis": true
}
```

Response:
```json
{
  "result": "DIRECTLY_COMPARABLE|COMPARABLE_AFTER_CONVERSION|CONDITIONALLY_COMPARABLE|NOT_COMPARABLE|INSUFFICIENT_INFORMATION",
  "reason": "Human-readable explanation",
  "property_a": "SiO2",
  "property_b": "SiO2",
  "unit_a": "%",
  "unit_b": "g/100g",
  "dimension_compat": "CONVERTIBLE",
  "conversion_factor": 10.0,
  "conditions_match": true,
  "notes": ["Properties are the same.", "Units are convertible: % to g/100g factor is 10.0.", "Measurement bases match."]
}
```

**Do not silently convert incompatible measurements.** The engine explicitly checks unit compatibility and returns `NOT_COMPARABLE` if no conversion factor exists.

**Do not assume identical property names imply identical measurement methods.** The engine checks `measurement_method` and `test_standard` as part of the comparison.

## Measurement Condition Handling

Two observations with different `measurement_basis` values are `CONDITIONALLY_COMPARABLE`, not `DIRECTLY_COMPARABLE`. The engine returns a `conditions_match=False` flag and notes the difference. Users must account for the different bases when interpreting the comparison.

If `require_same_basis` is false in the comparison context, the engine may return `DIRECTLY_COMPARABLE` even with different bases, but will still flag the difference in notes.

## Borderline and Margin Notes

When observations are directly comparable (same units, same basis), the engine can also report:

- Whether the values are within a configured borderline threshold.
- The margin (distance from a limit).
- Whether a `RETEST_RECOMMENDED` warning is appropriate.

**However**: Borderline warnings are separate from the comparability result. An observation may be `DIRECTLY_COMPARABLE` but still have a `RETEST_RECOMMENDED` borderline warning. The underlying pass/fail calculation is preserved, and the borderline warning is displayed separately.

## Known Limitations

- Conversion factors are defined for common material property units; less common units may return `None` for conversion factor, resulting in `CONDITIONALLY_COMPARABLE` or `NOT_COMPARABLE`.
- Property-specific dimension compatibility is based on a known lookup; entirely new property types may return `UNKNOWN` for dimension compatibility.
- The engine does not perform unit conversion itself; it only provides the conversion factor. The caller is responsible for applying the factor.
- Borderline thresholds are not universally applied; property-specific configuration is required.
- Observations with `SUPERSEDED` status may still be comparable, but the engine flags this in notes.