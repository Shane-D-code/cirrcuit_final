"""Phase 4: Request validation and response schemas for explainable matching."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.matching import (
    EligibilityStatus,
    MatchDecisionType,
    MatchPerspective,
    MatchRunStatus,
)

# Any ISO 4217 3-letter upper-case code is supported; validated by pattern above.


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


# ---------------------------------------------------------------------------
# Module H: Delivery locations
# ---------------------------------------------------------------------------


class DeliveryLocationCreate(_StrictModel):
    name: str = Field(min_length=1, max_length=255)
    address: str | None = Field(default=None, max_length=2000)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    country: str | None = Field(default=None, max_length=100)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def _paired_coordinates(self) -> DeliveryLocationCreate:
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("latitude and longitude must be provided together.")
        return self


class DeliveryLocationUpdate(_StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    address: str | None = Field(default=None, max_length=2000)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    country: str | None = Field(default=None, max_length=100)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    is_active: bool | None = None


class DeliveryLocationRead(_StrictModel):
    id: UUID
    organisation_id: UUID
    name: str
    address: str | None
    city: str | None
    state: str | None
    country: str | None
    latitude: float | None
    longitude: float | None
    has_coordinates: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Module D: Cost assumptions
# ---------------------------------------------------------------------------


class CostAssumptionsInput(_StrictModel):
    currency: str = Field(min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    freight_rate_per_tonne_km: Decimal = Field(ge=0, max_digits=20, decimal_places=4)
    handling_cost_per_tonne: Decimal = Field(ge=0, max_digits=20, decimal_places=2)
    tax_rate_percent: Decimal = Field(ge=0, le=100, max_digits=6, decimal_places=2)
    supplier_contribution_per_tonne: Decimal = Field(
        ge=0, max_digits=20, decimal_places=2
    )
    supplier_contribution_confirmed: bool = False


class CostAssumptionProfileCreate(CostAssumptionsInput):
    name: str = Field(min_length=1, max_length=255)
    notes: str | None = Field(default=None, max_length=2000)


class CostAssumptionProfileRead(_StrictModel):
    id: UUID
    organisation_id: UUID
    name: str
    currency: str
    freight_rate_per_tonne_km: Decimal
    handling_cost_per_tonne: Decimal
    tax_rate_percent: Decimal
    supplier_contribution_per_tonne: Decimal
    notes: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Module C: Versioned scoring configuration
# ---------------------------------------------------------------------------


class ScoringConfigCreate(_StrictModel):
    config_version: str = Field(min_length=1, max_length=64)
    description: str = Field(min_length=1, max_length=2000)
    weights: dict[str, float]
    assumptions: dict[str, Any]


class ScoringConfigRead(_StrictModel):
    id: UUID
    config_version: str
    description: str
    weights: dict[str, Any]
    assumptions: dict[str, Any]
    is_active: bool
    created_by_user_id: UUID | None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Modules A-F: Match execution, results, history, decisions
# ---------------------------------------------------------------------------


class MatchRunCreate(_StrictModel):
    perspective: MatchPerspective
    demand_listing_id: UUID | None = None
    supply_listing_id: UUID | None = None
    cost_assumption_profile_id: UUID | None = None
    cost_assumptions: CostAssumptionsInput | None = None
    max_distance_km: float | None = Field(default=None, gt=0)
    config_version: str | None = Field(default=None, max_length=64)
    trigger: Literal["MANUAL", "REEVALUATION"] = "MANUAL"
    supersedes_run_id: UUID | None = None

    @model_validator(mode="after")
    def _validate_run_request(self) -> MatchRunCreate:
        if (
            self.perspective == MatchPerspective.BUYER
            and self.demand_listing_id is None
        ):
            raise ValueError("demand_listing_id is required for BUYER matching.")
        if (
            self.perspective == MatchPerspective.SELLER
            and self.supply_listing_id is None
        ):
            raise ValueError("supply_listing_id is required for SELLER matching.")
        if self.cost_assumption_profile_id and self.cost_assumptions:
            raise ValueError(
                "Provide either cost_assumption_profile_id or inline cost_assumptions, not both."
            )
        return self


class MatchRunInvalidateRequest(_StrictModel):
    reason: str = Field(min_length=1, max_length=2000)


class MatchRunRead(_StrictModel):
    id: UUID
    organisation_id: UUID
    requested_by_user_id: UUID | None
    demand_listing_id: UUID | None
    supply_listing_id: UUID | None
    perspective: MatchPerspective
    match_version: str
    scoring_config_id: UUID
    scoring_config_version: str
    status: MatchRunStatus
    trigger: str
    supersedes_run_id: UUID | None
    candidates_evaluated: int
    eligible_count: int
    ineligible_count: int
    review_required_count: int
    input_fingerprint: str
    assessment_fingerprint: str | None
    cost_assumptions: dict[str, Any] | None
    filters: dict[str, Any] | None
    expires_at: datetime | None
    invalidated_at: datetime | None
    invalidation_reason: str | None
    created_at: datetime
    updated_at: datetime
    results: list[MatchResultRead] = Field(default_factory=list)


class MatchDecisionCreate(_StrictModel):
    decision: MatchDecisionType
    notes: str | None = Field(default=None, max_length=2000)
    quote_reference: str | None = Field(default=None, max_length=128)


class MatchDecisionRead(_StrictModel):
    id: UUID
    organisation_id: UUID
    match_result_id: UUID
    actor_user_id: UUID | None
    decision: MatchDecisionType
    notes: str | None
    quote_reference: str | None
    created_at: datetime


class MatchResultRead(_StrictModel):
    id: UUID
    match_run_id: UUID
    organisation_id: UUID
    supply_listing_id: UUID
    demand_listing_id: UUID
    material_profile_id: UUID
    material_concept_id: UUID
    suitability_assessment_id: UUID | None
    assessment_version: str
    assessed_at: datetime | None
    eligibility_status: EligibilityStatus
    rank: int | None
    ranking_score: Decimal | None
    ranking_components: dict[str, Any] | None
    positive_reasons: list[str]
    negative_reasons: list[str]
    missing_information: list[str]
    eligibility_checks: list[dict[str, Any]]
    suitability_summary: dict[str, Any]
    delivered_cost: dict[str, Any] | None
    distance_estimate: dict[str, Any] | None
    evidence_inspector: list[dict[str, Any]]
    material_profile_snapshot: dict[str, Any]
    supply_listing_snapshot: dict[str, Any]
    demand_listing_snapshot: dict[str, Any]
    source_fingerprint: str
    generated_at: datetime
    invalidated_at: datetime | None
    invalidation_reason: str | None
    current_decision: MatchDecisionType | None = None
    decisions: list[MatchDecisionRead] = Field(default_factory=list)


class NearbySupplyItem(_StrictModel):
    supply_listing: dict[str, Any]
    distance_km: float
    distance_estimate: dict[str, Any]


class ReEvaluationCheckItem(_StrictModel):
    run_id: UUID
    stored_fingerprint: str
    current_fingerprint: str
    reasons: list[str]
    is_stale: bool


class MatchComparisonRead(_StrictModel):
    results: list[MatchResultRead]
    compared_attributes: list[str]


MatchRunRead.model_rebuild()
