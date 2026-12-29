"""Property comparability engine for scientific material profiles.

Determines whether two material property observations are comparable
based on their properties, units, measurement conditions, and bases.

Comparability results:
- DIRECTLY_COMPARABLE: Same property, same units, compatible conditions
- COMPARABLE_AFTER_CONVERSION: Same property, different but convertible units
- CONDITIONALLY_COMPARABLE: Same property, requires condition matching
- NOT_COMPARABLE: Different properties or fundamentally incompatible dimensions
- INSUFFICIENT_INFORMATION: Not enough data to determine comparability
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any


class ComparabilityResult(Enum):
    """Result of a property comparability assessment."""

    DIRECTLY_COMPARABLE = auto()
    COMPARABLE_AFTER_CONVERSION = auto()
    CONDITIONALLY_COMPARABLE = auto()
    NOT_COMPARABLE = auto()
    INSUFFICIENT_INFORMATION = auto()


class DimensionCompatibility(Enum):
    """How measurement dimensions compare."""

    IDENTICAL = "identical"
    CONVERTIBLE = "convertible"
    INCOMPATIBLE = "incompatible"
    UNKNOWN = "unknown"


@dataclass
class PropertyComparison:
    """Result of comparing two property observations."""

    result: ComparabilityResult
    reason: str
    property_a: str
    property_b: str
    unit_a: str | None
    unit_b: str | None
    dimension_compat: DimensionCompatibility
    conversion_factor: float | None = None
    conditions_match: bool = False
    notes: list[str] = field(default_factory=list)


@dataclass
class ComparisonContext:
    """Context for property comparison, including measurement conditions."""

    allow_unit_conversion: bool = True
    require_same_basis: bool = True
    allow_different_conditions: bool = False
    minimum_confidence: float = 0.0


# Known compatible unit families used for dimension checks and conversion.
_UNIT_FAMILIES: tuple[tuple[str, ...], ...] = (
    ("percentage", "g/100g", "g/kg", "wt%", "ppm", "mg/kg"),
    ("g/cm3", "kg/m3", "lb/ft3", "g/ml"),
    ("w/(m·k)", "btu·in/(h·ft2·°f)", "w/cm·k"),
    ("ω·m", "ω·cm"),
    ("mpa", "kpa", "pa", "gpa"),
    ("minutes", "hours"),
)

# Common notation variants mapped to a canonical lower-case lookup key.
_UNIT_ALIASES: dict[str, str] = {
    "%": "percentage",
    "percent": "percentage",
    "pct": "percentage",
    "wt %": "wt%",
    "wt.%": "wt%",
    "g/ml": "g/ml",
    "g/cm³": "g/cm3",
    "kg/m³": "kg/m3",
    "lb/ft³": "lb/ft3",
    "w/m·k": "w/(m·k)",
    "w/(m.k)": "w/(m·k)",
    "w/mk": "w/(m·k)",
    "w/cm·k": "w/cm·k",
    "w/cmk": "w/cm·k",
    "ω·m": "ω·m",
    "ohm·m": "ω·m",
    "ω·cm": "ω·cm",
    "ohm·cm": "ω·cm",
}

_COMPATIBLE_PAIRS: dict[str, list[str]] = {
    "moisture_content": [
        "percentage",
        "g/100g",
        "g/kg",
        "wt%",
        "ppm",
        "mg/kg",
    ],
    "moisture": ["percentage", "g/100g", "g/kg", "wt%", "ppm", "mg/kg"],
    "density": ["g/cm3", "kg/m3", "lb/ft3", "g/ml"],
    "thermal_conductivity": ["w/(m·k)", "btu·in/(h·ft2·°f)", "w/cm·k"],
    "electrical_resistivity": ["ω·m", "ω·cm"],
    "hardness": ["mpa", "kpa", "pa", "gpa", "hb", "hrc", "hrb"],
    "compressive_strength": ["mpa", "kpa", "pa", "gpa", "psi"],
}


def _normalise_unit(unit: str | None) -> str | None:
    """Return a lower-case canonical lookup key for a unit symbol."""
    if unit is None:
        return None
    value = unit.strip()
    if not value:
        return value
    # Normalise unicode superscripts and whitespace before alias lookup.
    value = value.replace("³", "3").replace("²", "2").replace("·", "·").strip().lower()
    value = " ".join(value.split())
    return _UNIT_ALIASES.get(value, value)


def assess_comparability(
    obs_a: Any,
    obs_b: Any,
    context: ComparisonContext | None = None,
) -> PropertyComparison:
    """Assess comparability between two material property observations.

    Args:
        obs_a: First observation (MaterialPropertyObservation instance or dict-like)
        obs_b: Second observation (MaterialPropertyObservation instance or dict-like)
        context: Optional comparison context controlling constraints

    Returns:
        PropertyComparison with result, reason, and detailed information
    """
    if context is None:
        context = ComparisonContext()

    notes: list[str] = []

    prop_a = _extract_property(obs_a)
    prop_b = _extract_property(obs_b)

    unit_a = _extract_unit(obs_a)
    unit_b = _extract_unit(obs_b)

    num_a = _extract_numeric(obs_a)
    num_b = _extract_numeric(obs_b)

    measurement_basis_a = _extract_measurement_basis(obs_a)
    measurement_basis_b = _extract_measurement_basis(obs_b)
    method_a = _extract_method(obs_a)
    method_b = _extract_method(obs_b)
    standard_a = _extract_standard(obs_a)
    standard_b = _extract_standard(obs_b)
    status_a = _extract_status(obs_a)
    status_b = _extract_status(obs_b)
    superseded_a = _extract_superseded(obs_a)
    superseded_b = _extract_superseded(obs_b)

    # Historical or rejected observations are handled explicitly.
    if status_a == "REJECTED" or status_b == "REJECTED":
        rejected = "Observation A" if status_a == "REJECTED" else "Observation B"
        return PropertyComparison(
            result=ComparabilityResult.NOT_COMPARABLE,
            reason=f"{rejected} is rejected and cannot be used for scientific comparison",
            property_a=prop_a,
            property_b=prop_b,
            unit_a=unit_a,
            unit_b=unit_b,
            dimension_compat=DimensionCompatibility.UNKNOWN,
            notes=["Rejected observations are retained for audit but not compared."],
        )

    if (
        superseded_a
        or superseded_b
        or status_a == "SUPERSEDED"
        or status_b == "SUPERSEDED"
    ):
        if superseded_a or status_a == "SUPERSEDED":
            notes.append(
                "Observation A is superseded historical data; use the current replacement where available."
            )
        if superseded_b or status_b == "SUPERSEDED":
            notes.append(
                "Observation B is superseded historical data; use the current replacement where available."
            )

    # Step 1: Check if properties are the same
    if prop_a != prop_b:
        return PropertyComparison(
            result=ComparabilityResult.NOT_COMPARABLE,
            reason=f"Different properties: '{prop_a}' vs '{prop_b}'",
            property_a=prop_a,
            property_b=prop_b,
            unit_a=unit_a,
            unit_b=unit_b,
            dimension_compat=DimensionCompatibility.INCOMPATIBLE,
            notes=["Properties differ and are not comparable."],
        )

    # Step 2: Check dimensional compatibility
    dim_compat = _check_dimension_compatibility(prop_a, unit_a, unit_b)
    if dim_compat == DimensionCompatibility.INCOMPATIBLE:
        return PropertyComparison(
            result=ComparabilityResult.NOT_COMPARABLE,
            reason=f"Incompatible dimensions for property '{prop_a}': "
            f"'{unit_a}' vs '{unit_b}'",
            property_a=prop_a,
            property_b=prop_b,
            unit_a=unit_a,
            unit_b=unit_b,
            dimension_compat=dim_compat,
            notes=["Property dimensions are fundamentally incompatible."],
        )

    # Step 3: Check unit compatibility
    unit_compat = _check_unit_compatibility(unit_a, unit_b, dim_compat)
    if unit_compat is False:
        return PropertyComparison(
            result=ComparabilityResult.NOT_COMPARABLE,
            reason=f"Units cannot be converted: '{unit_a}' vs '{unit_b}'",
            property_a=prop_a,
            property_b=prop_b,
            unit_a=unit_a,
            unit_b=unit_b,
            dimension_compat=dim_compat,
            notes=["Units are not convertible to a common base."],
        )

    # Unit conversion required but not allowed by context
    if (
        dim_compat == DimensionCompatibility.CONVERTIBLE
        and not context.allow_unit_conversion
    ):
        return PropertyComparison(
            result=ComparabilityResult.NOT_COMPARABLE,
            reason=f"Units '{unit_a}' and '{unit_b}' require conversion "
            f"but unit conversion is not allowed",
            property_a=prop_a,
            property_b=prop_b,
            unit_a=unit_a,
            unit_b=unit_b,
            dimension_compat=dim_compat,
            notes=["Unit conversion is disabled for this comparison."],
        )

    # Step 4: Check measurement basis compatibility
    basis_match = _check_basis_compatibility(
        measurement_basis_a, measurement_basis_b, context
    )

    # Step 5: Different measurement bases require condition matching
    if not basis_match and context.require_same_basis:
        return PropertyComparison(
            result=ComparabilityResult.CONDITIONALLY_COMPARABLE,
            reason=f"Property '{prop_a}' with different measurement bases: "
            f"'{measurement_basis_a}' vs '{measurement_basis_b}'",
            property_a=prop_a,
            property_b=prop_b,
            unit_a=unit_a,
            unit_b=unit_b,
            dimension_compat=dim_compat,
            conversion_factor=_get_conversion_factor(unit_a, unit_b),
            conditions_match=False,
            notes=[
                (
                    f"Measurements have different bases: '{measurement_basis_a}' vs "
                    f"'{measurement_basis_b}'. Conversion may be possible but "
                    f"conditions must be accounted for."
                ),
            ],
        )

    # Extraction confidence threshold (separate from scientific uncertainty).
    if context.minimum_confidence and context.minimum_confidence > 0:
        confidence_a = _extract_confidence(obs_a)
        confidence_b = _extract_confidence(obs_b)
        below: list[str] = []
        if confidence_a is None or confidence_a < context.minimum_confidence:
            below.append(
                f"Observation A ({confidence_a if confidence_a is not None else 'unavailable'})"
            )
        if confidence_b is None or confidence_b < context.minimum_confidence:
            below.append(
                f"Observation B ({confidence_b if confidence_b is not None else 'unavailable'})"
            )
        if below:
            return PropertyComparison(
                result=ComparabilityResult.NOT_COMPARABLE,
                reason=(
                    "Extraction confidence is below the minimum required "
                    f"({context.minimum_confidence}): " + ", ".join(below)
                ),
                property_a=prop_a,
                property_b=prop_b,
                unit_a=unit_a,
                unit_b=unit_b,
                dimension_compat=dim_compat,
                conversion_factor=_get_conversion_factor(unit_a, unit_b),
                conditions_match=basis_match,
                notes=[
                    *notes,
                    "Confidence scores reflect extraction confidence, not scientific measurement accuracy.",
                ],
            )

    # Methods and standards are part of the measurement conditions. Do not assume
    # identical property names imply the same test procedure.
    condition_differences: list[str] = []
    if method_a != method_b:
        condition_differences.append(
            f"measurement_method '{method_a or 'unspecified'}' vs '{method_b or 'unspecified'}'"
        )
    if standard_a != standard_b:
        condition_differences.append(
            f"test_standard '{standard_a or 'unspecified'}' vs '{standard_b or 'unspecified'}'"
        )
    if condition_differences and not context.allow_different_conditions:
        return PropertyComparison(
            result=ComparabilityResult.CONDITIONALLY_COMPARABLE,
            reason=(
                f"Property '{prop_a}' requires condition matching: "
                + "; ".join(condition_differences)
            ),
            property_a=prop_a,
            property_b=prop_b,
            unit_a=unit_a,
            unit_b=unit_b,
            dimension_compat=dim_compat,
            conversion_factor=_get_conversion_factor(unit_a, unit_b),
            conditions_match=False,
            notes=[
                *notes,
                (
                    "Measurement methods or testing standards differ (or are unspecified); "
                    "comparability is conditional on verifying that the procedures are equivalent."
                ),
            ],
        )
    if condition_differences:
        notes.append(
            "Different measurement methods or standards were allowed explicitly: "
            + "; ".join(condition_differences)
        )

    # Step 6: Check if we have numeric values for both
    if num_a is None or num_b is None:
        return PropertyComparison(
            result=ComparabilityResult.INSUFFICIENT_INFORMATION,
            reason=f"Property '{prop_a}' lacks numeric values for comparison",
            property_a=prop_a,
            property_b=prop_b,
            unit_a=unit_a,
            unit_b=unit_b,
            dimension_compat=dim_compat,
            notes=[
                (
                    "One or both observations lack numeric values. "
                    "Comparability is possible in principle but not for "
                    "quantitative analysis."
                ),
            ],
        )

    conversion_factor = _get_conversion_factor(unit_a, unit_b)

    # Step 7: Convertible units require conversion before comparison
    if dim_compat == DimensionCompatibility.CONVERTIBLE:
        return PropertyComparison(
            result=ComparabilityResult.COMPARABLE_AFTER_CONVERSION,
            reason=f"Property '{prop_a}' comparable after unit conversion: "
            f"'{unit_a}' -> '{unit_b}'",
            property_a=prop_a,
            property_b=prop_b,
            unit_a=unit_a,
            unit_b=unit_b,
            dimension_compat=dim_compat,
            conversion_factor=conversion_factor,
            conditions_match=basis_match,
            notes=[
                *notes,
                f"Property '{prop_a}' is comparable after unit conversion.",
                f"Conversion factor from '{unit_a}' to '{unit_b}': {conversion_factor}",
            ],
        )

    # Step 8: Directly comparable with same property, units, and conditions
    return PropertyComparison(
        result=ComparabilityResult.DIRECTLY_COMPARABLE,
        reason=f"Property '{prop_a}' directly comparable: same units, "
        f"compatible conditions",
        property_a=prop_a,
        property_b=prop_b,
        unit_a=unit_a,
        unit_b=unit_b,
        dimension_compat=dim_compat,
        conversion_factor=conversion_factor,
        conditions_match=basis_match,
        notes=[
            *notes,
            f"Properties '{prop_a}' are directly comparable.",
            (
                f"Units: '{unit_a}' vs '{unit_b}' - "
                f"{'identical' if unit_compat else 'convertible'}."
            ),
            (
                f"Conditions: '{measurement_basis_a}' vs '{measurement_basis_b}' - "
                f"{'match' if basis_match else 'differ'}"
            ),
        ],
    )


def _extract_property(obs: Any) -> str:
    """Extract the property name from an observation."""
    if isinstance(obs, dict):
        return str(obs.get("property_name", obs.get("property", "")))
    val = getattr(obs, "property_name", None)
    if val:
        return str(val)
    canon = getattr(obs, "canonical_property", None)
    if canon:
        return str(canon)
    return str(obs)


def _extract_unit(obs: Any) -> str | None:
    """Extract the unit from an observation."""
    if isinstance(obs, dict):
        return obs.get("canonical_unit") or obs.get("raw_unit")
    return getattr(obs, "canonical_unit", None) or getattr(obs, "raw_unit", None)


def _extract_numeric(obs: Any) -> float | None:
    """Extract the numeric value from an observation."""
    if isinstance(obs, dict):
        val = obs.get("normalised_value")
        return val if val is not None else obs.get("numeric_value")
    val = getattr(obs, "normalised_value", None)
    if val is not None:
        return val
    return getattr(obs, "numeric_value", None)


def _extract_basis(obs: Any) -> str | None:
    """Extract the measurement basis from an observation."""
    if isinstance(obs, dict):
        return obs.get("measurement_basis")
    return getattr(obs, "measurement_basis", None)


def _extract_measurement_basis(obs: Any) -> str | None:
    """Extract the dry/wet/as-received basis from an observation."""
    return _extract_basis(obs)


def _extract_attr(obs: Any, name: str) -> Any:
    if isinstance(obs, dict):
        return obs.get(name)
    return getattr(obs, name, None)


def _extract_method(obs: Any) -> str | None:
    value = _extract_attr(obs, "measurement_method")
    return str(value).strip().lower() if value else None


def _extract_standard(obs: Any) -> str | None:
    value = _extract_attr(obs, "test_standard")
    return str(value).strip().lower() if value else None


def _extract_confidence(obs: Any) -> float | None:
    value = _extract_attr(obs, "confidence_score")
    return float(value) if value is not None else None


def _extract_status(obs: Any) -> str:
    value = _extract_attr(obs, "observation_status")
    return str(value).upper() if value else ""


def _extract_superseded(obs: Any) -> bool:
    value = _extract_attr(obs, "is_superseded")
    return bool(value)


def _check_dimension_compatibility(
    property_name: str,
    unit_a: str | None,
    unit_b: str | None,
) -> DimensionCompatibility:
    """Check if two units for the same property have compatible dimensions."""
    if not unit_a and not unit_b:
        return DimensionCompatibility.UNKNOWN

    if not unit_a or not unit_b:
        return DimensionCompatibility.INCOMPATIBLE

    a_lower = _normalise_unit(unit_a)
    b_lower = _normalise_unit(unit_b)

    if a_lower == b_lower:
        return DimensionCompatibility.IDENTICAL

    # Find which known families the units belong to.
    family_a: tuple[str, ...] | None = None
    family_b: tuple[str, ...] | None = None
    for family in _UNIT_FAMILIES:
        if a_lower in family:
            family_a = family
        if b_lower in family:
            family_b = family

    if family_a is not None and family_a is family_b:
        return DimensionCompatibility.CONVERTIBLE

    if family_a is not None and family_b is not None and family_a is not family_b:
        return DimensionCompatibility.INCOMPATIBLE

    # Property-specific compatible lists (normalised property key).
    prop_key = property_name.strip().lower().replace(" ", "_")
    known = _COMPATIBLE_PAIRS.get(prop_key)
    if known is not None:
        known_lower = {_normalise_unit(u) for u in known}
        if a_lower in known_lower and b_lower in known_lower:
            return DimensionCompatibility.CONVERTIBLE
        return DimensionCompatibility.INCOMPATIBLE

    # Different units with no known relation: treat as incompatible.
    return DimensionCompatibility.INCOMPATIBLE


def _check_unit_compatibility(
    unit_a: str | None,
    unit_b: str | None,
    dim_compat: DimensionCompatibility,
) -> bool | None:
    """Check if two units are compatible for conversion.

    Returns:
        True if units are directly compatible/identical
        False if units are incompatible
        None if compatibility cannot be determined
    """
    if not unit_a and not unit_b:
        return True  # Both missing, assume compatible
    if not unit_a or not unit_b:
        return False  # One missing, one present

    if dim_compat == DimensionCompatibility.IDENTICAL:
        return True
    if dim_compat == DimensionCompatibility.CONVERTIBLE:
        return True
    if dim_compat == DimensionCompatibility.INCOMPATIBLE:
        return False

    a_lower = _normalise_unit(unit_a)
    b_lower = _normalise_unit(unit_b)

    if a_lower == b_lower:
        return True

    if _get_conversion_factor(unit_a, unit_b) is not None:
        return True

    return None


def _get_conversion_factor(unit_a: str | None, unit_b: str | None) -> float | None:
    """Get a conversion factor between two units.

    Returns 1.0 for identical units, a conversion factor for known conversions,
    or None if the conversion factor cannot be determined.
    """
    if not unit_a and not unit_b:
        return 1.0
    if not unit_a or not unit_b:
        return None

    a_norm = _normalise_unit(unit_a)
    b_norm = _normalise_unit(unit_b)
    if a_norm == b_norm:
        return 1.0

    # Known conversion factors (value in unit_a * factor = value in unit_b).
    conversion_factors: dict[str, dict[str, float]] = {
        "percentage": {
            "g/100g": 1.0,
            "g/kg": 10.0,
            "wt%": 1.0,
            "ppm": 10000.0,
            "mg/kg": 10000.0,
        },
        "g/100g": {
            "percentage": 1.0,
            "g/kg": 10.0,
            "wt%": 1.0,
            "ppm": 10000.0,
            "mg/kg": 10000.0,
        },
        "g/kg": {
            "percentage": 0.1,
            "g/100g": 0.1,
            "wt%": 0.1,
            "ppm": 1000.0,
            "mg/kg": 1000.0,
        },
        "wt%": {
            "percentage": 1.0,
            "g/100g": 1.0,
            "g/kg": 10.0,
            "ppm": 10000.0,
            "mg/kg": 10000.0,
        },
        "ppm": {
            "percentage": 0.0001,
            "g/100g": 0.0001,
            "g/kg": 0.001,
            "wt%": 0.0001,
            "mg/kg": 1.0,
        },
        "mg/kg": {
            "percentage": 0.0001,
            "g/100g": 0.0001,
            "g/kg": 0.001,
            "wt%": 0.0001,
            "ppm": 1.0,
        },
        "g/cm3": {
            "kg/m3": 1000.0,
            "g/ml": 1.0,
            "lb/ft3": 62.42796,
        },
        "kg/m3": {
            "g/cm3": 0.001,
            "g/ml": 0.001,
            "lb/ft3": 0.06242796,
        },
        "g/ml": {
            "g/cm3": 1.0,
            "kg/m3": 1000.0,
            "lb/ft3": 62.42796,
        },
        "lb/ft3": {
            "g/cm3": 0.0160185,
            "kg/m3": 16.0185,
            "g/ml": 0.0160185,
        },
        "w/(m·k)": {"w/cm·k": 0.01, "btu·in/(h·ft2·°f)": 6.93347},
        "w/cm·k": {"w/(m·k)": 100.0},
        "ω·m": {"ω·cm": 100.0},
        "ω·cm": {"ω·m": 0.01},
        "mpa": {"kpa": 1000.0, "pa": 1_000_000.0, "gpa": 0.001},
        "kpa": {"mpa": 0.001, "pa": 1000.0, "gpa": 0.000001},
        "pa": {"mpa": 0.000001, "kpa": 0.001, "gpa": 1e-9},
        "gpa": {"mpa": 1000.0, "kpa": 1_000_000.0, "pa": 1e9},
        "minutes": {"hours": 1.0 / 60.0},
        "hours": {"minutes": 60.0},
    }

    if a_norm in conversion_factors and b_norm in conversion_factors[a_norm]:
        return conversion_factors[a_norm][b_norm]
    if b_norm in conversion_factors and a_norm in conversion_factors[b_norm]:
        return 1.0 / conversion_factors[b_norm][a_norm]

    return None


def _check_basis_compatibility(
    basis_a: str | None,
    basis_b: str | None,
    context: ComparisonContext,
) -> bool:
    """Check if measurement bases are compatible.

    Returns True if bases match or are both unspecified,
    False if they differ and same basis is required.
    """
    if not basis_a and not basis_b:
        return True
    if not basis_a or not basis_b:
        return False
    if basis_a.strip().lower() == basis_b.strip().lower():
        return True
    return bool(context.allow_different_conditions)
