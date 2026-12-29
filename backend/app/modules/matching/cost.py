"""Module D: Explainable delivered-cost estimation.

Delivered Cost = Material Cost + Freight + Handling + Taxes - Supplier Contribution

Every component is stored separately in the match result and is explicitly marked
CONFIRMED or ESTIMATED. Cost assumptions are supplied by the caller (inline or
from an organisation-owned cost assumption profile); no freight rate, handling
rate, tax rate or contribution is hardcoded in the engine.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.models.listing import PriceBasis, PricingType, SupplyListing
from app.modules.matching.geospatial import STRAIGHT_LINE_LABEL
from app.modules.matching.units import quantity_to_tonnes

TWO_PLACES = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def normalise_cost_assumptions(raw: dict[str, Any] | None) -> dict[str, Any] | None:
    """Validate and normalise explicit cost assumptions from a request/profile."""
    if not raw:
        return None
    required = (
        "currency",
        "freight_rate_per_tonne_km",
        "handling_cost_per_tonne",
        "tax_rate_percent",
        "supplier_contribution_per_tonne",
    )
    if any(raw.get(key) is None for key in required):
        return None
    currency = str(raw["currency"]).upper()
    if len(currency) != 3 or not currency.isalpha():
        return None
    tax_rate = Decimal(str(raw["tax_rate_percent"]))
    if tax_rate < 0 or tax_rate > 100:
        return None
    return {
        "currency": currency,
        "freight_rate_per_tonne_km": Decimal(str(raw["freight_rate_per_tonne_km"])),
        "handling_cost_per_tonne": Decimal(str(raw["handling_cost_per_tonne"])),
        "tax_rate_percent": tax_rate,
        "supplier_contribution_per_tonne": Decimal(
            str(raw["supplier_contribution_per_tonne"])
        ),
        "profile_id": raw.get("profile_id"),
        "source": raw.get("source", "CALLER_SUPPLIED"),
        "supplier_contribution_confirmed": bool(
            raw.get("supplier_contribution_confirmed", False)
        ),
    }


def estimate_delivered_cost(
    *,
    supply: SupplyListing,
    demand_quantity: Decimal,
    demand_unit: str,
    distance_km: float | None,
    assumptions: dict[str, Any] | None,
    estimate_timestamp: datetime | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Return (delivered_cost_breakdown, missing_information)."""
    timestamp = estimate_timestamp or datetime.now(UTC)
    missing: list[str] = []
    breakdown: dict[str, Any] = {
        "status": "UNESTIMATED",
        "confidence": "UNESTIMATED",
        "currency": supply.currency,
        "material_cost": None,
        "freight": None,
        "handling": None,
        "taxes": None,
        "supplier_contribution": None,
        "delivered_cost_total": None,
        "component_status": {
            "material_cost": "UNESTIMATED",
            "freight": "UNESTIMATED",
            "handling": "UNESTIMATED",
            "taxes": "UNESTIMATED",
            "supplier_contribution": "UNESTIMATED",
        },
        "confirmed_components": [],
        "estimated_components": [],
        "price_basis": supply.price_basis,
        "unit_price_per_tonne": None,
        "total_price": None,
        "quantity": str(demand_quantity),
        "quantity_unit": demand_unit,
        "quantity_tonnes": None,
        "distance_km": distance_km,
        "distance_method": "POSTGIS_STRAIGHT_LINE" if distance_km is not None else None,
        "distance_label": STRAIGHT_LINE_LABEL if distance_km is not None else None,
        "estimate_timestamp": timestamp.isoformat(),
        "assumption_profile_id": None,
        "assumptions_snapshot": None,
        "formula": (
            "Delivered Cost = Material Cost + Freight + Handling + Taxes "
            "- Supplier Contribution"
        ),
    }

    quantity_tonnes = quantity_to_tonnes(demand_quantity, demand_unit)
    if quantity_tonnes is None:
        missing.append(
            f"Cannot convert demand quantity unit '{demand_unit}' to metric tonnes "
            "for delivered-cost estimation."
        )
        return breakdown, missing
    breakdown["quantity_tonnes"] = str(quantity_tonnes)

    normalised_assumptions = normalise_cost_assumptions(assumptions)
    if normalised_assumptions is None:
        missing.append(
            "Delivered-cost assumptions (currency, freight rate per tonne-km, "
            "handling per tonne, tax rate percent, supplier contribution per tonne) "
            "are required to estimate freight, handling, taxes and contribution."
        )
    elif normalised_assumptions["currency"] != supply.currency:
        missing.append(
            f"Cost assumptions currency '{normalised_assumptions['currency']}' does not "
            f"match supply listing currency '{supply.currency}'; no FX conversion is invented."
        )
        normalised_assumptions = None

    if normalised_assumptions is not None:
        breakdown["assumption_profile_id"] = (
            str(normalised_assumptions["profile_id"])
            if normalised_assumptions["profile_id"]
            else None
        )
        breakdown["assumptions_snapshot"] = {
            "currency": normalised_assumptions["currency"],
            "freight_rate_per_tonne_km": str(
                normalised_assumptions["freight_rate_per_tonne_km"]
            ),
            "handling_cost_per_tonne": str(
                normalised_assumptions["handling_cost_per_tonne"]
            ),
            "tax_rate_percent": str(normalised_assumptions["tax_rate_percent"]),
            "supplier_contribution_per_tonne": str(
                normalised_assumptions["supplier_contribution_per_tonne"]
            ),
            "source": normalised_assumptions["source"],
        }
        if distance_km is None:
            missing.append(
                "Straight-line distance is unavailable; freight cannot be estimated."
            )
        else:
            freight = _money(
                normalised_assumptions["freight_rate_per_tonne_km"]
                * quantity_tonnes
                * Decimal(str(distance_km))
            )
            breakdown["freight"] = freight
            breakdown["component_status"]["freight"] = "ESTIMATED"
            breakdown["estimated_components"].append("freight")

        handling = _money(
            normalised_assumptions["handling_cost_per_tonne"] * quantity_tonnes
        )
        breakdown["handling"] = handling
        breakdown["component_status"]["handling"] = "ESTIMATED"
        breakdown["estimated_components"].append("handling")

        supplier_contribution = _money(
            normalised_assumptions["supplier_contribution_per_tonne"] * quantity_tonnes
        )
        breakdown["supplier_contribution"] = supplier_contribution
        contribution_status = (
            "CONFIRMED"
            if normalised_assumptions["supplier_contribution_confirmed"]
            else "ESTIMATED"
        )
        breakdown["component_status"]["supplier_contribution"] = contribution_status
        (
            breakdown["confirmed_components"]
            if contribution_status == "CONFIRMED"
            else breakdown["estimated_components"]
        ).append("supplier_contribution")

        if breakdown["freight"] is not None:
            taxable_base = breakdown["freight"] + handling
            taxes = _money(
                taxable_base
                * (normalised_assumptions["tax_rate_percent"] / Decimal(100))
            )
            breakdown["taxes"] = taxes
            breakdown["component_status"]["taxes"] = "ESTIMATED"
            breakdown["estimated_components"].append("taxes")
        else:
            missing.append(
                "Taxes cannot be estimated without freight because the taxable base is incomplete."
            )

    if supply.asking_price is None:
        missing.append(
            "Supply listing has no asking price; material cost is unestimated."
        )
        breakdown["status"] = (
            "PARTIAL_ESTIMATE" if normalised_assumptions else "UNESTIMATED"
        )
        breakdown["confidence"] = "UNESTIMATED"
        for key in ("freight", "handling", "taxes", "supplier_contribution"):
            breakdown.setdefault(key, None)
        if normalised_assumptions:
            breakdown["delivered_cost_total"] = _money(
                (breakdown["freight"] or Decimal(0))
                + (breakdown["handling"] or Decimal(0))
                + (breakdown["taxes"] or Decimal(0))
                - (breakdown["supplier_contribution"] or Decimal(0))
            )
        return breakdown, missing

    asking_price = Decimal(str(supply.asking_price))
    if supply.price_basis == PriceBasis.PER_TONNE.value:
        material_cost = _money(asking_price * quantity_tonnes)
        unit_price_per_tonne = _money(asking_price)
    elif supply.price_basis == PriceBasis.TOTAL.value:
        material_cost = _money(asking_price)
        unit_price_per_tonne = _money(asking_price / quantity_tonnes)
    else:
        missing.append(f"Unsupported supply price basis '{supply.price_basis}'.")
        return breakdown, missing

    breakdown["material_cost"] = material_cost
    breakdown["unit_price_per_tonne"] = unit_price_per_tonne
    breakdown["total_price"] = material_cost
    material_confirmed = supply.pricing_type == PricingType.FIXED.value
    material_status = "CONFIRMED" if material_confirmed else "ESTIMATED"
    breakdown["component_status"]["material_cost"] = material_status
    (
        breakdown["confirmed_components"]
        if material_confirmed
        else breakdown["estimated_components"]
    ).append("material_cost")

    if breakdown["taxes"] is None and normalised_assumptions is not None:
        # No distance means freight is missing; taxes are still derived from
        # known handling + material base if freight is absent? Keep taxes
        # unestimated so no partial/ambiguous tax figure is presented.
        breakdown["component_status"]["taxes"] = "UNESTIMATED"

    has_all_components = all(
        breakdown[key] is not None
        for key in (
            "material_cost",
            "freight",
            "handling",
            "taxes",
            "supplier_contribution",
        )
    )
    if has_all_components:
        breakdown["delivered_cost_total"] = _money(
            breakdown["material_cost"]
            + breakdown["freight"]
            + breakdown["handling"]
            + breakdown["taxes"]
            - breakdown["supplier_contribution"]
        )
        breakdown["status"] = "COMPLETE"
        breakdown["confidence"] = (
            "CONFIRMED" if len(breakdown["confirmed_components"]) == 5 else "ESTIMATED"
        )
    else:
        breakdown["status"] = "PARTIAL_ESTIMATE"
        breakdown["confidence"] = "UNESTIMATED"
        missing.append(
            "Delivered-cost total is incomplete; inspect individual components."
        )
    return breakdown, missing


def cost_note_for_result(breakdown: dict[str, Any] | None) -> str | None:
    if breakdown is None:
        return None
    return (
        f"Delivered cost {breakdown['status']} ({breakdown['confidence']}); "
        "estimated logistics use straight-line distance, not a freight route."
    )
