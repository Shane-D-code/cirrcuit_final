"""Phase 4: Explainable supply-demand matching models.

All tenant-owned tables carry ``organisation_id`` and are protected by PostgreSQL
row-level security policies installed in migration 0016. Match runs and results are
append-only snapshots: re-evaluation creates a new run instead of overwriting
previous runs, assessments, offers or orders.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Computed,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.db.geography import GEOGRAPHY_EXPRESSION, GeographyPoint


class MatchRunStatus(StrEnum):
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    INVALIDATED = "INVALIDATED"
    EXPIRED = "EXPIRED"


class MatchPerspective(StrEnum):
    BUYER = "BUYER"
    SELLER = "SELLER"


class EligibilityStatus(StrEnum):
    ELIGIBLE = "ELIGIBLE"
    INELIGIBLE = "INELIGIBLE"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"


class MatchDecisionType(StrEnum):
    SAVED = "SAVED"
    DISMISSED = "DISMISSED"
    QUOTE_REQUESTED = "QUOTE_REQUESTED"


class DeliveryLocation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A buyer's or supplier's named delivery/dispatch point with coordinates."""

    __tablename__ = "delivery_locations"
    __table_args__ = (
        CheckConstraint(
            "length(trim(name)) > 0", name="ck_delivery_locations_name_not_blank"
        ),
        CheckConstraint(
            "latitude BETWEEN -90 AND 90", name="ck_delivery_locations_latitude_range"
        ),
        CheckConstraint(
            "longitude BETWEEN -180 AND 180",
            name="ck_delivery_locations_longitude_range",
        ),
        CheckConstraint(
            "(latitude IS NULL AND longitude IS NULL) OR "
            "(latitude IS NOT NULL AND longitude IS NOT NULL)",
            name="ck_delivery_locations_coordinates_paired",
        ),
        Index("ix_delivery_locations_organisation", "organisation_id"),
        Index(
            "ix_delivery_locations_location_geography",
            "location_geography",
            postgresql_using="gist",
        ),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    latitude: Mapped[float | None] = mapped_column(nullable=True)
    longitude: Mapped[float | None] = mapped_column(nullable=True)
    location_geography: Mapped[Any | None] = mapped_column(
        GeographyPoint(),
        Computed(GEOGRAPHY_EXPRESSION, persisted=True),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true"), default=True
    )

    @property
    def has_coordinates(self) -> bool:
        return self.latitude is not None and self.longitude is not None


class MatchScoringConfig(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Immutable, versioned commercial scoring configuration.

    Weights are commercial preferences configured by platform administrators,
    never scientific or regulatory thresholds. New versions are inserted; existing
    versions are never mutated so historical runs remain reproducible.
    """

    __tablename__ = "match_scoring_configs"
    __table_args__ = (
        CheckConstraint(
            "jsonb_typeof(weights) = 'object'",
            name="ck_match_scoring_configs_weights_object",
        ),
        CheckConstraint(
            "jsonb_typeof(assumptions) = 'object'",
            name="ck_match_scoring_configs_assumptions_object",
        ),
        UniqueConstraint("config_version", name="uq_match_scoring_configs_version"),
    )

    config_version: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    weights: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    assumptions: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false"), default=False
    )
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )


class MatchCostAssumptionProfile(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Organisation-managed freight, handling, tax and contribution assumptions."""

    __tablename__ = "match_cost_assumption_profiles"
    __table_args__ = (
        CheckConstraint(
            "length(trim(name)) > 0", name="ck_match_cost_profiles_name_not_blank"
        ),
        CheckConstraint(
            "freight_rate_per_tonne_km >= 0",
            name="ck_match_cost_profiles_freight_non_negative",
        ),
        CheckConstraint(
            "handling_cost_per_tonne >= 0",
            name="ck_match_cost_profiles_handling_non_negative",
        ),
        CheckConstraint(
            "tax_rate_percent >= 0 AND tax_rate_percent <= 100",
            name="ck_match_cost_profiles_tax_range",
        ),
        CheckConstraint(
            "supplier_contribution_per_tonne >= 0",
            name="ck_match_cost_profiles_contribution_non_negative",
        ),
        Index("ix_match_cost_profiles_organisation", "organisation_id"),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    freight_rate_per_tonne_km: Mapped[Decimal] = mapped_column(
        Numeric(20, 4), nullable=False
    )
    handling_cost_per_tonne: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False
    )
    tax_rate_percent: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    supplier_contribution_per_tonne: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true"), default=True
    )
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )


class MatchRun(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """One immutable execution of the explainable matching engine."""

    __tablename__ = "match_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('COMPLETED','FAILED','INVALIDATED','EXPIRED')",
            name="ck_match_runs_status",
        ),
        CheckConstraint(
            "perspective IN ('BUYER','SELLER')",
            name="ck_match_runs_perspective",
        ),
        CheckConstraint(
            "length(trim(match_version)) > 0", name="ck_match_runs_version_not_blank"
        ),
        Index("ix_match_runs_organisation_created", "organisation_id", "created_at"),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    requested_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    demand_listing_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("demand_listings.id", ondelete="RESTRICT"),
        nullable=True,
    )
    supply_listing_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("supply_listings.id", ondelete="RESTRICT"),
        nullable=True,
    )
    perspective: Mapped[str] = mapped_column(String(16), nullable=False)
    match_version: Mapped[str] = mapped_column(String(32), nullable=False)
    scoring_config_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("match_scoring_configs.id", ondelete="RESTRICT"),
        nullable=False,
    )
    scoring_config_version: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'COMPLETED'"),
        default="COMPLETED",
    )
    trigger: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'MANUAL'"), default="MANUAL"
    )
    supersedes_run_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("match_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    candidates_evaluated: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), default=0
    )
    eligible_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), default=0
    )
    ineligible_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), default=0
    )
    review_required_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), default=0
    )
    input_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    assessment_fingerprint: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )
    cost_assumptions: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    filters: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    invalidated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    invalidation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    results: Mapped[list[MatchResult]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class MatchResult(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Explainable, self-contained snapshot of one supply/demand candidate."""

    __tablename__ = "match_results"
    __table_args__ = (
        CheckConstraint(
            "eligibility_status IN ('ELIGIBLE','INELIGIBLE','REVIEW_REQUIRED')",
            name="ck_match_results_eligibility_status",
        ),
        CheckConstraint(
            "rank IS NULL OR rank >= 1", name="ck_match_results_rank_positive"
        ),
        CheckConstraint(
            "ranking_score IS NULL OR (ranking_score >= 0 AND ranking_score <= 100)",
            name="ck_match_results_score_range",
        ),
        UniqueConstraint(
            "match_run_id",
            "supply_listing_id",
            "demand_listing_id",
            name="uq_match_results_run_candidate",
        ),
        Index("ix_match_results_run_rank", "match_run_id", "rank"),
        Index("ix_match_results_organisation", "organisation_id", "created_at"),
    )

    match_run_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("match_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    supply_listing_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("supply_listings.id", ondelete="RESTRICT"),
        nullable=False,
    )
    demand_listing_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("demand_listings.id", ondelete="RESTRICT"),
        nullable=False,
    )
    material_profile_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    material_concept_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_concepts.id", ondelete="RESTRICT"),
        nullable=False,
    )
    suitability_assessment_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_application_suitability.id", ondelete="SET NULL"),
        nullable=True,
    )
    assessment_version: Mapped[str] = mapped_column(String(64), nullable=False)
    assessed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    eligibility_status: Mapped[str] = mapped_column(String(32), nullable=False)
    rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ranking_score: Mapped[Decimal | None] = mapped_column(Numeric(6, 3), nullable=True)
    ranking_components: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    positive_reasons: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb"), default=list
    )
    negative_reasons: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb"), default=list
    )
    missing_information: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb"), default=list
    )
    eligibility_checks: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb"), default=list
    )
    suitability_summary: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb"), default=dict
    )
    delivered_cost: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    distance_estimate: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    evidence_inspector: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb"), default=list
    )
    material_profile_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb"), default=dict
    )
    supply_listing_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb"), default=dict
    )
    demand_listing_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb"), default=dict
    )
    source_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    invalidated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    invalidation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    run: Mapped[MatchRun] = relationship(back_populates="results")
    decisions: Mapped[list[MatchDecision]] = relationship(
        back_populates="match_result", cascade="all, delete-orphan"
    )


class MatchDecision(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Append-only user decision on a match result (save, dismiss, quote)."""

    __tablename__ = "match_decisions"
    __table_args__ = (
        CheckConstraint(
            "decision IN ('SAVED','DISMISSED','QUOTE_REQUESTED')",
            name="ck_match_decisions_type",
        ),
        Index("ix_match_decisions_organisation", "organisation_id", "created_at"),
        Index("ix_match_decisions_result", "match_result_id", "created_at"),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    match_result_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("match_results.id", ondelete="CASCADE"),
        nullable=False,
    )
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    decision: Mapped[str] = mapped_column(String(24), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    quote_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)

    match_result: Mapped[MatchResult] = relationship(back_populates="decisions")
