# Material Variability Intelligence

## Overview

Descriptive statistical summaries over eligible observations provide material variability intelligence. This enables users to understand the range and distribution of property values for a given material profile, answering the question "How variable are those properties?".

## Statistical Summary Components

For quantitative properties, the following descriptive statistics are supported:

| Statistic | Description | Minimum Sample Size |
|---|---|---|
| `Observation count` | Number of eligible observations included in the summary. | N/A (always available) |
| `Minimum` | The smallest value among included observations. | n ≥ 1 |
| `Maximum` | The largest value among included observations. | n ≥ 1 |
| `Mean` | Arithmetic average of the values. | n ≥ 2 |
| `Median` | The middle value when sorted. | n ≥ 2 |
| `Standard deviation` | Sample standard deviation (n-1 denominator). | n ≥ 3 |
| `Interquartile range (IQR)` | Q3 - Q1, the spread of the middle 50%. | n ≥ 4 |
| `Percentiles` | 10th, 25th, 50th (median), 75th, 90th. | n ≥ 5 per percentile |

## Eligibility Filtering

Statistical summaries include **only eligible observations**. The following filters are supported:

- **Observation status**: Only `VERIFIED` observations are included by default. Users may include `UNVERIFIED` observations with an explicit note.
- **Organisation filter**: Observations are scoped to the organisation's profiles. Cross-organisation summaries are prohibited.
- **Facility filter**: Observations are filtered by `facility_reference` where available.
- **Time-window filter**: Observations within a date range (`sample_date`, `measurement_date`).
- **Property filter**: Specific property definitions may be targeted.

**Exclusion reasons** must be disclosed in every summary. Common exclusion reasons include:
- Observation status filter (e.g., unverified observations excluded).
- Organisation isolation (cross-organisation observations excluded).
- Facility filter (observations from other facilities excluded).
- Time window (observations outside the specified window excluded).
- Incompatible units (observations with units that cannot be normalized to the summary unit).
- Incompatible measurement bases (observations with different `measurement_basis` that cannot be explicitly converted).

## Summary Disclosure Requirements

Every statistical summary must disclose the following:

| Disclosure | Description |
|---|---|
| `Number of observations included` | Count of observations meeting eligibility criteria. |
| `Number excluded` | Count of observations not included. |
| `Exclusion reasons` | List of reasons why observations were excluded. |
| `Unit` | The unit used for the summary (canonical unit or specified unit). |
| `Measurement basis` | The measurement basis applied (e.g., `dry`, `wet`, `as-received`). |
| `Applicable filters` | Description of filters applied (organisation, facility, time window, status). |
| `Time window` | The date range covered by the summary. |
| `Statistical method` | Description of the method used (e.g., "sample mean and standard deviation"). |

**Do not present a mean as a representative universal property of the material.** The mean is a descriptive statistic of the included observations, not a universal property claim.

**Do not produce misleading statistics from insufficient samples.** If the sample count is below the minimum for a statistic, the statistic is omitted and the summary discloses "insufficient sample count".

## Insufficient Sample Handling

When the number of eligible observations is below the minimum required for a statistic:

| Statistic | Minimum n | Action if n < minimum |
|---|---|---|
| `Mean` | 2 | Omit mean; disclose insufficient sample. |
| `Median` | 2 | Omit median; disclose insufficient sample. |
| `Standard deviation` | 3 | Omit std dev; disclose insufficient sample. |
| `Interquartile range` | 4 | Omit IQR; disclose insufficient sample. |
| `Percentiles` | 5 per percentile | Omit percentile; disclose insufficient sample. |

**The summary must disclose** the actual sample count and the fact that the statistic was omitted due to insufficient samples.

**Do not fabricate or interpolate values** to reach the minimum sample size.

## Unit and Basis Handling

**Never mix incompatible units.** All observations included in a summary must use the same unit or convertible units. If observations use different but convertible units, the summary should:
- Normalise all values to the canonical unit (using the property definition's `canonical_unit`).
- Report the unit used for the summary.
- Document the conversion factor(s) applied.

**Never combine measurements with incompatible bases without an explicit conversion.** If observations have different `measurement_basis` values (e.g., some `dry`, some `wet`), the summary must either:
- Exclude observations with non-matching bases (with disclosure).
- Normalise all values to a common basis using an explicit conversion formula (if available).
- Disclose that the summary combines measurements with different bases and flag the result as conditional.

## Applicable Filters

The summary must disclose which filters were applied, including:

- **Organisation**: Which organisation's profiles are included.
- **Facility**: Which facility references are included (if any).
- **Time window**: The start and end dates for `sample_date` or `measurement_date`.
- **Observation status**: Which statuses are included (e.g., "VERIFIED only").
- **Property definition**: Which property definitions are targeted (if restricted).

## Time Window

The summary must disclose the time window applied, defined by:
- Start date: `sample_date` or `measurement_date` (whichever is earlier or as configured).
- End date: `sample_date` or `measurement_date` (whichever is later or as configured).
- If no time window is specified, the summary discloses "full historical range".

## Examples

### Example 1: Variability Summary for SiO2 in Fly Ash

```json
{
  "property": "SiO2",
  "unit": "%",
  "measurement_basis": "dry",
  "observation_count": 24,
  "excluded_count": 3,
  "exclusion_reasons": [
    "2 observations excluded: unverified status",
    "1 observation excluded: incompatible measurement basis"
  ],
  "min": 18.2,
  "max": 24.5,
  "mean": 21.3,
  "median": 21.0,
  "std_dev": 1.8,
  "iqr": 2.1,
  "percentiles": {
    "10": 19.5,
    "25": 20.1,
    "50": 21.0,
    "75": 22.4,
    "90": 23.8
  },
  "applicable_filters": {
    "organisation": "ACME Power Ltd.",
    "measurement_basis": "dry"
  },
  "time_window": "2018-01-01 to 2024-12-31",
  "statistical_method": "sample mean, median, std dev, IQR, and percentiles calculated from VERIFIED observations with dry basis"
}
```

### Example 2: Insufficient Sample Summary

```json
{
  "property": "Compressive strength",
  "unit": "MPa",
  "measurement_basis": "as-received",
  "observation_count": 2,
  "excluded_count": 0,
  "exclusion_reasons": "None",
  "min": 15.2,
  "max": 28.7,
  "mean": null,
  "median": null,
  "std_dev": null,
  "iqr": null,
  "percentiles": {
    "10": null,
    "25": null,
    "50": null,
    "75": null,
    "90": null
  },
  "applicable_filters": {
    "organisation": "ACME Power Ltd."
  },
  "time_window": "2018-01-01 to 2024-12-31",
  "statistical_method": "Mean, median, std dev, and percentiles omitted due to insufficient sample count (n=2). Minimum required: n≥3 for std dev, n≥5 per percentile.",
  "note": "Only minimum and maximum are reported from the 2 eligible observations."
}
```

## API Endpoint

`GET /api/v1/material-intelligence/profiles/{profile_id}/statistics`

Query parameters:
- `status`: Filter by observation status (e.g., `VERIFIED`).
- `organisation_id`: Filter by organisation.
- `facility_reference`: Filter by facility.
- `start_date`: Start of time window (ISO 8601).
- `end_date`: End of time window (ISO 8601).
- `property_definition_id`: Filter by specific property definition.

Response includes:
- Observation count, min, max, mean, median, std_dev, IQR, percentiles.
- Exclusion reasons.
- Unit, measurement basis.
- Applicable filters.
- Time window.
- Statistical method.

## Known Limitations

- Statistical summaries require minimum sample counts; results with insufficient samples are flagged transparently.
- Incompatible units or bases may cause observations to be excluded; the summary discloses exclusions.
- Mean/median are descriptive statistics of the included sample, not universal property claims.
- Cross-organisation summaries are prohibited by tenant isolation.
- Time-window filters apply to both `sample_date` and `measurement_date`.
- Percentiles require sufficient sample count per percentile.