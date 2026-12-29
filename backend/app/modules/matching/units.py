"""Deterministic quantity-unit normalisation for exchange matching.

Only exact, universally defined mass conversions are supported (TONNE <-> KG).
Volume, bag and 'OTHER' units require explicit density/packaging information
from the listings; no density or conversion factor is ever invented.
"""

from __future__ import annotations

from decimal import Decimal

TONNES_PER_UNIT: dict[str, Decimal] = {
    "TONNE": Decimal(1),
    "KG": Decimal("0.001"),
}


def quantity_to_tonnes(quantity: Decimal, unit: str) -> Decimal | None:
    """Convert a quantity to metric tonnes, or None if unsupported."""
    factor = TONNES_PER_UNIT.get(str(unit))
    if factor is None:
        return None
    return Decimal(str(quantity)) * factor


def convert_quantity(
    quantity: Decimal, *, from_unit: str, to_unit: str
) -> Decimal | None:
    """Convert between compatible quantity units without inventing densities."""
    source = str(from_unit)
    target = str(to_unit)
    if source == target:
        return Decimal(str(quantity))
    tonnes = quantity_to_tonnes(quantity, source)
    if tonnes is None:
        return None
    target_factor = TONNES_PER_UNIT.get(target)
    if target_factor is None:
        return None
    return tonnes / target_factor
