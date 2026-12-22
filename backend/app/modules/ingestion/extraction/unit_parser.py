from __future__ import annotations

import logging
import re
from dataclasses import dataclass

logger = logging.getLogger("circuit.ingestion.extraction.unit_parser")


@dataclass(frozen=True)
class UnitDefinition:
    canonical: str
    category: str
    to_base_factor: float  # multiply value by this to get base unit
    base_unit: str


# Controlled unit registry. Factors convert to the category base unit.
UNIT_REGISTRY: dict[str, UnitDefinition] = {
    # Mass
    "mg": UnitDefinition("mg", "mass", 0.001, "g"),
    "g": UnitDefinition("g", "mass", 1.0, "g"),
    "kg": UnitDefinition("kg", "mass", 1000.0, "g"),
    "tonne": UnitDefinition("tonne", "mass", 1_000_000.0, "g"),
    "mt": UnitDefinition("tonne", "mass", 1_000_000.0, "g"),
    # Volume
    "ml": UnitDefinition("ml", "volume", 0.001, "l"),
    "l": UnitDefinition("l", "volume", 1.0, "l"),
    "m3": UnitDefinition("m3", "volume", 1000.0, "l"),
    "m³": UnitDefinition("m3", "volume", 1000.0, "l"),
    # Temperature
    "°c": UnitDefinition("°c", "temperature", 1.0, "°c"),
    "°f": UnitDefinition("°f", "temperature", 1.0, "°f"),
    "k": UnitDefinition("k", "temperature", 1.0, "k"),
    # Energy
    "mj": UnitDefinition("mj", "energy", 0.001, "mj"),
    "gj": UnitDefinition("gj", "energy", 1000.0, "mj"),
    "kwh": UnitDefinition("kwh", "energy", 3.6, "mj"),
    "mwh": UnitDefinition("mwh", "energy", 3600.0, "mj"),
    # Concentration
    "%": UnitDefinition("%", "concentration", 1.0, "%"),
    "wt%": UnitDefinition("wt%", "concentration", 1.0, "%"),
    "mass%": UnitDefinition("mass%", "concentration", 1.0, "%"),
    "ppm": UnitDefinition("ppm", "concentration", 0.0001, "%"),
    "mgl": UnitDefinition("mg/l", "concentration", 0.0001, "%"),
    "gl": UnitDefinition("g/l", "concentration", 0.1, "%"),
    # Other
    "mm": UnitDefinition("mm", "length", 1.0, "mm"),
    "μm": UnitDefinition("μm", "length", 0.001, "mm"),
    "um": UnitDefinition("um", "length", 0.001, "mm"),
    "nm": UnitDefinition("nm", "length", 0.000001, "mm"),
    "kg/m3": UnitDefinition("kg/m3", "density", 1.0, "kg/m3"),
    "g/cm3": UnitDefinition("g/cm3", "density", 1000.0, "kg/m3"),
    "ph": UnitDefinition("ph", "ph", 1.0, "ph"),
    "tday": UnitDefinition("tonnes/day", "mass_flow", 1.0, "tonnes/day"),
    "tonnes/day": UnitDefinition("tonnes/day", "mass_flow", 1.0, "tonnes/day"),
    "tyear": UnitDefinition("tonnes/year", "mass_flow", 1.0, "tonnes/year"),
    "tonnes/year": UnitDefinition("tonnes/year", "mass_flow", 1.0, "tonnes/year"),
}

_NORMALIZE_ALIASES: dict[str, str] = {
    "m3": "m3",
    "m³": "m3",
    "mg/l": "mgl",
    "mgl": "mgl",
    "g/l": "gl",
    "gl": "gl",
    "kg/m3": "kg/m3",
    "kg/m³": "kg/m3",
    "g/cm3": "g/cm3",
    "g/cm³": "g/cm3",
    "mt": "tonne",
    "metric tonne": "tonne",
    "um": "μm",
    "°c": "°c",
    "°f": "°f",
    "wt%": "wt%",
    "mass%": "mass%",
    "ph": "ph",
}

_NUMERIC_PATTERN = re.compile(
    r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*$"
)


def normalise_unit(raw_unit: str | None) -> str | None:
    """Return the canonical unit key for a raw unit string, or None if unknown."""
    if raw_unit is None:
        return None
    key = raw_unit.strip().lower()
    if key in UNIT_REGISTRY:
        return key
    return _NORMALIZE_ALIASES.get(key)


def parse_value(raw_value: str) -> float | None:
    """Parse a numeric value from a raw string. Returns None if not a plain number."""
    if raw_value is None:
        return None
    match = _NUMERIC_PATTERN.match(raw_value)
    if not match:
        return None
    try:
        return float(match.group(1))
    except ValueError:
        return None


def convert_to_base(value: float, raw_unit: str) -> float | None:
    """Convert a value to its category base unit using the registry.

    Returns None when the unit is unknown or the conversion is ambiguous
    (for example volume-to-mass without a density). Temperature conversions
    between scales are intentionally not performed here.
    """
    definition = UNIT_REGISTRY.get(raw_unit.strip().lower())
    if definition is None:
        return None
    return value * definition.to_base_factor


@dataclass
class UnitParseResult:
    raw_unit: str | None
    canonical_unit: str | None
    category: str | None
    raw_value: str
    numeric_value: float | None
    normalised_value: float | None
    base_unit: str | None
    conversion_factor: float | None
    ambiguous: bool


def parse_measurement(raw_value: str, raw_unit: str | None) -> UnitParseResult:
    """Parse and partially normalise a measurement without converting across dimensions."""
    numeric_value = parse_value(raw_value)
    canonical_unit = normalise_unit(raw_unit)
    definition = UNIT_REGISTRY.get(canonical_unit) if canonical_unit else None
    category = definition.category if definition else None
    base_unit = definition.base_unit if definition else None
    conversion_factor = definition.to_base_factor if definition else None
    normalised_value = None
    ambiguous = False
    if numeric_value is not None and definition is not None:
        normalised_value = numeric_value * conversion_factor
    ambiguous = numeric_value is None or definition is None
    return UnitParseResult(
        raw_unit=raw_unit,
        canonical_unit=canonical_unit,
        category=category,
        raw_value=raw_value,
        numeric_value=numeric_value,
        normalised_value=normalised_value,
        base_unit=base_unit,
        conversion_factor=conversion_factor,
        ambiguous=ambiguous,
    )


def is_convertible_dimension(unit_a: str, unit_b: str) -> bool:
    """True if both units map to the same dimension category in the registry."""
    def_a = UNIT_REGISTRY.get(unit_a.strip().lower())
    def_b = UNIT_REGISTRY.get(unit_b.strip().lower())
    if def_a is None or def_b is None:
        return False
    return def_a.category == def_b.category


def list_supported_units() -> dict[str, str]:
    """Return raw unit string -> category for documentation/discovery."""
    return {raw: definition.category for raw, definition in UNIT_REGISTRY.items()}


class AmbiguousUnitError(ValueError):
    """Raised when a unit cannot be unambiguously normalised."""
