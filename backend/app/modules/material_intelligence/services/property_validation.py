"""Property-specific validation and source reliability classifications.

Validation uses the registered ``PropertyDefinition`` rather than invented
universal scientific thresholds. Structural problems are ``INVALID`` or
``INCOMPLETE``; anomalous but numeric values are flagged as
``VALID_WITH_WARNINGS`` or ``REQUIRES_REVIEW`` and are never silently rejected.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from app.modules.material_intelligence.services.property_comparability import (
    DimensionCompatibility,
    _check_dimension_compatibility,
    _get_conversion_factor,
    _normalise_unit,
)


class ValidationOutcome(StrEnum):
    VALID = "VALID"
    VALID_WITH_WARNINGS = "VALID_WITH_WARNINGS"
    INCOMPLETE = "INCOMPLETE"
    INVALID = "INVALID"
    REQUIRES_REVIEW = "REQUIRES_REVIEW"


RELIABILITY_CLASSIFICATIONS: frozenset[str] = frozenset(
    {
        "PRIMARY_LAB_REPORT",
        "CERTIFIED_TEST_REPORT",
        "INDUSTRIAL_PROCESS_RECORD",
        "REGULATORY_REPORT",
        "PEER_REVIEWED_PUBLICATION",
        "TECHNICAL_SPECIFICATION",
        "ORGANISATION_DECLARATION",
        "SECONDARY_SOURCE",
        "UNKNOWN",
    }
)


def classify_source_reliability(source_type: str | None) -> str:
    """Return the provenance reliability category without collapsing confidence."""
    if not source_type:
        return "UNKNOWN"
    value = source_type.strip().upper()
    if value in RELIABILITY_CLASSIFICATIONS:
        return value
    # Extraction/manual-entry labels do not by themselves establish a source
    # reliability category; retain them separately rather than guessing.
    return "UNKNOWN"


@dataclass
class PropertyValidationResult:
    outcome: ValidationOutcome
    messages: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    data_type: str | None = None
    dimension_compatibility: str | None = None
    source_reliability: str = "UNKNOWN"

    def as_dict(self) -> dict[str, Any]:
        return {
            "validation_outcome": self.outcome.value,
            "validation_messages": [*self.messages, *self.warnings],
            "validation_warnings": list(self.warnings),
            "data_type": self.data_type,
            "dimension_compatibility": self.dimension_compatibility,
            "source_reliability_classification": self.source_reliability,
        }


def validate_property_observation(
    definition: Any,
    observation: Any,
) -> PropertyValidationResult:
    """Validate an observation against its registered property definition.

    Accepts either ORM objects or dict-like payloads so this function can be
    used both for persisted observations and pre-creation validation.
    """

    def attr(obj: Any, name: str, default: Any = None) -> Any:
        if obj is None:
            return default
        if isinstance(obj, dict):
            return obj.get(name, default)
        return getattr(obj, name, default)

    messages: list[str] = []
    warnings: list[str] = []
    invalid = False
    incomplete = False
    review = False

    data_type = str(attr(definition, "data_type", "NUMERIC") or "NUMERIC").upper()
    source_reliability = classify_source_reliability(attr(observation, "source_type"))

    numeric = attr(observation, "numeric_value")
    normalised = attr(observation, "normalised_value")
    text_value = attr(observation, "text_value")
    boolean_value = attr(observation, "boolean_value")

    if data_type == "NUMERIC":
        if numeric is None and normalised is None:
            incomplete = True
            messages.append("Numeric value is missing.")
        for label, value in (
            ("numeric_value", numeric),
            ("normalised_value", normalised),
        ):
            if value is not None and not math.isfinite(float(value)):
                invalid = True
                messages.append(
                    f"{label} must be a finite number (not NaN or infinite)."
                )
    elif data_type == "TEXT":
        if text_value is None or not str(text_value).strip():
            incomplete = True
            messages.append("Text value is missing.")
        if numeric is not None or boolean_value is not None:
            invalid = True
            messages.append("Conflicting non-text values supplied for a TEXT property.")
    elif data_type == "BOOLEAN":
        if boolean_value is None:
            incomplete = True
            messages.append("Boolean value is missing.")
        if numeric is not None or text_value is not None:
            invalid = True
            messages.append(
                "Conflicting non-boolean values supplied for a BOOLEAN property."
            )
    else:
        review = True
        warnings.append(f"Unknown property data type '{data_type}'; requires review.")

    canonical_unit = attr(observation, "canonical_unit") or attr(
        observation, "raw_unit"
    )
    raw_unit = attr(observation, "raw_unit")
    def_canonical_unit = attr(definition, "canonical_unit")
    valid_units = attr(definition, "valid_measurement_units") or []
    property_name = (
        attr(observation, "property_name") or attr(definition, "preferred_name") or ""
    )

    dimension_compatibility: str | None = None
    if data_type == "NUMERIC" and (canonical_unit or raw_unit):
        unit = canonical_unit or raw_unit
        if valid_units:
            normalised_valid = {_normalise_unit(u) for u in valid_units}
            unit_norm = _normalise_unit(unit)
            convertible_to_valid = any(
                _get_conversion_factor(unit, valid) is not None for valid in valid_units
            )
            if unit_norm not in normalised_valid and not convertible_to_valid:
                invalid = True
                messages.append(
                    f"Unit '{unit}' is not listed in valid measurement units {list(valid_units)} "
                    "and no conversion is available."
                )
        if def_canonical_unit:
            compat = _check_dimension_compatibility(
                str(property_name), unit, str(def_canonical_unit)
            )
            dimension_compatibility = compat.value
            if compat == DimensionCompatibility.INCOMPATIBLE:
                invalid = True
                messages.append(
                    f"Unit '{unit}' is dimensionally incompatible with canonical unit "
                    f"'{def_canonical_unit}' for this property."
                )
            elif (
                compat == DimensionCompatibility.CONVERTIBLE
                and _get_conversion_factor(unit, str(def_canonical_unit)) is None
            ):
                invalid = True
                messages.append(
                    f"Unit '{unit}' cannot be converted to canonical unit "
                    f"'{def_canonical_unit}'."
                )
        elif valid_units and _normalise_unit(unit) not in {
            _normalise_unit(u) for u in valid_units
        }:
            # Already handled above through conversion check; retained for clarity.
            pass

    # Numeric range warnings use only definition-supplied limits, never invented
    # universal thresholds. Values are flagged, not automatically rejected.
    value_for_range = None
    if numeric is not None and math.isfinite(float(numeric)):
        value_for_range = float(numeric)
    elif normalised is not None and math.isfinite(float(normalised)):
        value_for_range = float(normalised)
    min_value = attr(definition, "min_value")
    max_value = attr(definition, "max_value")
    if value_for_range is not None:
        if min_value is not None and value_for_range < float(min_value):
            warnings.append(
                f"Value {value_for_range} is below the definition minimum {min_value}; flagged for review."
            )
        if max_value is not None and value_for_range > float(max_value):
            warnings.append(
                f"Value {value_for_range} is above the definition maximum {max_value}; flagged for review."
            )

    # Condition-dependent properties require an explicit measurement basis.
    condition_dependent = bool(attr(definition, "is_condition_dependent", False))
    measurement_basis = attr(observation, "measurement_basis")
    condition_id = attr(observation, "measurement_condition_id")
    if condition_dependent:
        if not measurement_basis:
            invalid = True
            messages.append(
                "Measurement basis is required for a condition-dependent property."
            )
        elif condition_id is None:
            review = True
            warnings.append(
                "Measurement basis is recorded but detailed measurement conditions are missing."
            )

    # Property applicability against the material concept type where available.
    applicable_types = attr(definition, "applicable_material_types") or []
    material_type = attr(observation, "material_type")
    if (
        applicable_types
        and material_type
        and str(material_type) not in {str(t) for t in applicable_types}
    ):
        review = True
        warnings.append(
            f"Material type '{material_type}' is not listed as applicable; requires review."
        )

    # Reported measurement method compared with definition's expected method.
    expected_method = attr(definition, "measurement_method")
    reported_method = attr(observation, "measurement_method")
    if expected_method and reported_method:
        if str(expected_method).strip().lower() != str(reported_method).strip().lower():
            warnings.append(
                f"Reported measurement method '{reported_method}' differs from the definition's "
                f"'{expected_method}'; flagged for review."
            )
    elif expected_method and not reported_method:
        warnings.append("Reported measurement method is missing; flagged for review.")

    if invalid:
        outcome = ValidationOutcome.INVALID
    elif incomplete:
        outcome = ValidationOutcome.INCOMPLETE
    elif review:
        outcome = ValidationOutcome.REQUIRES_REVIEW
    elif warnings:
        outcome = ValidationOutcome.VALID_WITH_WARNINGS
    else:
        outcome = ValidationOutcome.VALID

    return PropertyValidationResult(
        outcome=outcome,
        messages=messages,
        warnings=warnings,
        data_type=data_type,
        dimension_compatibility=dimension_compatibility,
        source_reliability=source_reliability,
    )
