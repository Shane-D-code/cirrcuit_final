"""Module A: Deterministic pre-scoring eligibility filtering.

Every check emits a structured reason; failing checks exclude candidates from
commercial ranking. Missing technical information is never treated as an
automatic pass: it produces ``REVIEW_REQUIRED`` (or ``INELIGIBLE`` where a
mandatory policy rule fails).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.industrial_application import IndustrialApplication
from app.models.listing import DemandListing, ListingStatus, SupplyListing
from app.models.material_concept import MaterialConcept
from app.models.material_profile import MaterialProfile
from app.models.organisation import Organisation
from app.models.permit import Permit, PermitReviewStatus
from app.modules.knowledge_graph.models.facility import Facility
from app.modules.matching.units import convert_quantity, quantity_to_tonnes

CHECK_PASS = "PASS"
CHECK_FAIL = "FAIL"
CHECK_REVIEW = "REVIEW"


@dataclass
class EligibilityOutcome:
    status: str  # ELIGIBLE | INELIGIBLE | REVIEW_REQUIRED
    checks: list[dict[str, Any]] = field(default_factory=list)
    positive_reasons: list[str] = field(default_factory=list)
    negative_reasons: list[str] = field(default_factory=list)
    missing_information: list[str] = field(default_factory=list)
    matched_quantity: Decimal | None = None
    matched_unit: str | None = None
    quantity_tonnes: Decimal | None = None

    @property
    def is_eligible(self) -> bool:
        return self.status == "ELIGIBLE"


def _check(
    code: str, passed: bool, reason: str, *, review_only: bool = False
) -> dict[str, Any]:
    status = CHECK_PASS if passed else (CHECK_REVIEW if review_only else CHECK_FAIL)
    return {"code": code, "status": status, "passed": passed, "reason": reason}


def _record(outcome: EligibilityOutcome, check: dict[str, Any]) -> None:
    outcome.checks.append(check)
    if check["passed"]:
        outcome.positive_reasons.append(check["reason"])
    elif check["status"] == CHECK_REVIEW:
        outcome.missing_information.append(check["reason"])
    else:
        outcome.negative_reasons.append(check["reason"])


def evaluate_commercial_eligibility(
    session: Session,
    *,
    supply: SupplyListing,
    demand: DemandListing,
    today: date | None = None,
) -> EligibilityOutcome:
    """Run all deterministic commercial/administrative eligibility checks."""
    current_date = today or date.today()
    outcome = EligibilityOutcome(status="ELIGIBLE")

    # 1. Organisation verification.
    supply_org = session.get(Organisation, supply.organisation_id)
    demand_org = session.get(Organisation, demand.organisation_id)
    if supply_org is None or not supply_org.is_active or not supply_org.is_verified:
        _record(
            outcome,
            _check(
                "ORGANISATION_VERIFIED",
                False,
                "Supplying organisation is not active and verified.",
            ),
        )
    elif demand_org is None or not demand_org.is_active or not demand_org.is_verified:
        _record(
            outcome,
            _check(
                "ORGANISATION_VERIFIED",
                False,
                "Buying organisation is not active and verified.",
            ),
        )
    else:
        _record(
            outcome,
            _check(
                "ORGANISATION_VERIFIED",
                True,
                "Both supplying and buying organisations are active and verified.",
            ),
        )

    # 2. Listing validity (status, expiry, dates, bounds).
    invalid_reasons: list[str] = []
    if supply.status != ListingStatus.PUBLISHED.value:
        invalid_reasons.append(
            f"Supply listing status is {supply.status}, not PUBLISHED."
        )
    if demand.status != ListingStatus.PUBLISHED.value:
        invalid_reasons.append(
            f"Demand listing status is {demand.status}, not PUBLISHED."
        )
    if supply.expiry_date is not None and supply.expiry_date < current_date:
        invalid_reasons.append("Supply listing has expired.")
    if demand.expiry_date is not None and demand.expiry_date < current_date:
        invalid_reasons.append("Demand listing has expired.")
    if (
        supply.availability_date < current_date
        and not supply.expected_recurring_availability
    ):
        invalid_reasons.append(
            "Supply availability date is in the past and not recurring."
        )
    if (
        demand.minimum_quantity is not None
        and demand.minimum_quantity > demand.required_quantity
    ):
        invalid_reasons.append("Demand minimum quantity exceeds required quantity.")
    if (
        demand.maximum_quantity is not None
        and demand.maximum_quantity < demand.required_quantity
    ):
        invalid_reasons.append("Demand maximum quantity is below required quantity.")
    _record(
        outcome,
        _check(
            "LISTING_VALIDITY",
            not invalid_reasons,
            "Both listings are published and within their validity and quantity bounds."
            if not invalid_reasons
            else "; ".join(invalid_reasons),
        ),
    )

    # 3. Material concept and profile compatibility.
    concept = session.get(MaterialConcept, supply.material_concept_id)
    profile = session.get(MaterialProfile, supply.material_profile_id)
    application = (
        session.get(IndustrialApplication, demand.intended_application_id)
        if demand.intended_application_id is not None
        else None
    )
    concept_ok = (
        supply.material_concept_id == demand.material_concept_id
        and concept is not None
        and concept.lifecycle_status == "ACTIVE"
        and profile is not None
        and profile.material_concept_id == supply.material_concept_id
        and profile.profile_status == "ACTIVE"
    )
    _record(
        outcome,
        _check(
            "MATERIAL_CONCEPT_COMPATIBILITY",
            concept_ok,
            "Supply material profile and demand refer to the same active material concept."
            if concept_ok
            else "Supply material concept/profile and demand are incompatible or inactive.",
        ),
    )

    # 4. Facility verification.
    facility = session.get(Facility, supply.facility_id)
    facility_ok = facility is not None and facility.is_verified
    _record(
        outcome,
        _check(
            "FACILITY_VERIFIED",
            facility_ok,
            "Supply facility is verified."
            if facility_ok
            else "Supply facility is missing or not verified.",
        ),
    )

    # 5. Mandatory permits derived from demand listing (no invented permit types).
    required_permits = [
        str(item).strip()
        for item in (demand.required_permits_or_compliance or [])
        if str(item).strip()
    ]
    permits = list(
        session.scalars(
            select(Permit).where(
                Permit.organisation_id == supply.organisation_id,
                Permit.facility_id == supply.facility_id,
            )
        ).all()
    )
    missing_permits: list[str] = []
    for permit_type in required_permits:
        valid = any(
            p.permit_type.upper() == permit_type.upper()
            and p.review_status == PermitReviewStatus.APPROVED.value
            and (p.expiry_date is None or p.expiry_date >= current_date)
            for p in permits
        )
        if not valid:
            missing_permits.append(permit_type)
    _record(
        outcome,
        _check(
            "PERMITS_PRESENT",
            not missing_permits,
            "All mandatory supplier permits are approved and valid for the supplying facility."
            if not missing_permits
            else f"Missing or invalid mandatory permits for supplying facility: {', '.join(sorted(set(missing_permits)))}.",
        ),
    )

    # 6. Quantity sufficiency (exact supported unit conversions only).
    required_in_supply_unit = convert_quantity(
        demand.required_quantity,
        from_unit=demand.quantity_unit,
        to_unit=supply.quantity_unit,
    )
    quantity_tonnes = quantity_to_tonnes(demand.required_quantity, demand.quantity_unit)
    outcome.quantity_tonnes = quantity_tonnes
    quantity_reasons: list[str] = []
    if required_in_supply_unit is None:
        quantity_reasons.append(
            f"Quantity units '{demand.quantity_unit}' and '{supply.quantity_unit}' "
            "are not directly convertible without density/packaging data."
        )
    else:
        outcome.matched_quantity = required_in_supply_unit
        outcome.matched_unit = supply.quantity_unit
        if required_in_supply_unit > supply.available_quantity:
            quantity_reasons.append(
                f"Supply available quantity {supply.available_quantity} "
                f"{supply.quantity_unit} is below required {required_in_supply_unit}."
            )
        if (
            supply.minimum_order_quantity is not None
            and required_in_supply_unit < supply.minimum_order_quantity
        ):
            quantity_reasons.append(
                "Required quantity is below supplier minimum order quantity."
            )
        if demand.maximum_quantity is not None:
            max_in_supply_unit = convert_quantity(
                demand.maximum_quantity,
                from_unit=demand.quantity_unit,
                to_unit=supply.quantity_unit,
            )
            if (
                max_in_supply_unit is None
                or max_in_supply_unit < required_in_supply_unit
            ):
                quantity_reasons.append("Demand maximum quantity bounds cannot be met.")
        if demand.minimum_quantity is not None:
            min_in_supply_unit = convert_quantity(
                demand.minimum_quantity,
                from_unit=demand.quantity_unit,
                to_unit=supply.quantity_unit,
            )
            if (
                min_in_supply_unit is None
                or min_in_supply_unit > supply.available_quantity
            ):
                quantity_reasons.append(
                    "Demand minimum quantity exceeds supply availability."
                )
    _record(
        outcome,
        _check(
            "QUANTITY_SUFFICIENT",
            not quantity_reasons,
            f"Supply can fulfil {required_in_supply_unit} {supply.quantity_unit}."
            if not quantity_reasons
            else "; ".join(quantity_reasons),
        ),
    )

    # 7. Availability and delivery frequency compatibility.
    availability_reasons: list[str] = []
    if supply.availability_date > demand.target_delivery_date:
        availability_reasons.append(
            f"Supply available on {supply.availability_date} is after target "
            f"delivery date {demand.target_delivery_date}."
        )
    supply_frequency = supply.supply_frequency
    demand_frequency = demand.delivery_frequency
    if supply_frequency == demand_frequency:
        pass
    elif demand_frequency == "ONE_OFF" and supply_frequency != "ONE_OFF":
        pass  # recurring supply can satisfy a one-off demand
    elif supply_frequency == "ONE_OFF" and supply.expected_recurring_availability:
        pass
    else:
        availability_reasons.append(
            f"Supply frequency '{supply_frequency}' is incompatible with demand "
            f"delivery frequency '{demand_frequency}'."
        )
    _record(
        outcome,
        _check(
            "AVAILABILITY_COMPATIBLE",
            not availability_reasons,
            "Supply availability date and delivery cadence are compatible with demand."
            if not availability_reasons
            else "; ".join(availability_reasons),
        ),
    )

    # 8. Missing technical context must not auto-pass.
    if application is None:
        _record(
            outcome,
            _check(
                "APPLICATION_IDENTIFIED",
                False,
                "Demand listing has no intended application; technical suitability "
                "cannot be determined automatically.",
                review_only=True,
            ),
        )
    else:
        _record(
            outcome,
            _check(
                "APPLICATION_IDENTIFIED",
                True,
                f"Applicable technical application identified: {application.preferred_name}.",
            ),
        )

    if any(c["status"] == CHECK_FAIL for c in outcome.checks):
        outcome.status = "INELIGIBLE"
    elif any(c["status"] == CHECK_REVIEW for c in outcome.checks):
        outcome.status = "REVIEW_REQUIRED"
    return outcome
