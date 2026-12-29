"""Predictive exchange intelligence models (Phase 9E).

- ExchangeOpportunity: consolidated supply-demand opportunities.
- ConversionPrediction: listing conversion likelihood predictions.
- FulfilmentRiskAssessment: fulfilment risk predictions.
- CostEstimate: delivered cost predictions.
- PredictiveAlert: alert records for opportunities and risks.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.material_concept import MaterialConcept
    from app.models.organisation import Organisation
    from app.modules.policy.models.dataset_version import DatasetVersion


class ExchangeOpportunity(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A consolidated supply-demand opportunity with predictive scoring."""

    __tablename__ = "exchange_opportunities"
    __table_args__ = (
        CheckConstraint(
            "opportunity_type IN "
            "('potential_buyer','potential_supplier','regional_surplus',"
            "'regional_shortage','material_recovery','logistics_bottleneck')",
            name="ck_exchange_opportunities_type_valid",
        ),
        CheckConstraint(
            "predictive_score IS NULL OR (predictive_score >= 0 AND predictive_score <= 1)",
            name="ck_exchange_opportunities_predictive_score_range",
        ),
        CheckConstraint(
            "deterministic_score IS NULL OR (deterministic_score >= 0 AND deterministic_score <= 1)",
            name="ck_exchange_opportunities_deterministic_score_range",
        ),
        CheckConstraint(
            "combined_score IS NULL OR (combined_score >= 0 AND combined_score <= 1)",
            name="ck_exchange_opportunities_combined_score_range",
        ),
        CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="ck_exchange_opportunities_confidence_range",
        ),
        Index("ix_exchange_opportunities_organisation_id", "organisation_id"),
        Index(
            "ix_exchange_opportunities_type_status",
            "opportunity_type",
            "opportunity_status",
        ),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    opportunity_type: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    material_concept_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_concepts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    supply_listing_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("supply_listings.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    demand_listing_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("demand_listings.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True
    )
    target_organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True
    )
    match_result_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("match_results.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    deterministic_score: Mapped[float | None] = mapped_column(nullable=True)
    predictive_score: Mapped[float | None] = mapped_column(nullable=True)
    combined_score: Mapped[float | None] = mapped_column(nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(nullable=True)
    geographic_scope: Mapped[str | None] = mapped_column(String(128), nullable=True)
    estimated_quantity: Mapped[float | None] = mapped_column(nullable=True)
    quantity_unit: Mapped[str | None] = mapped_column(String(32), nullable=True)
    estimated_delivered_cost: Mapped[float | None] = mapped_column(nullable=True)
    cost_currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    opportunity_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'identified'"), index=True
    )
    regulatory_readiness: Mapped[str | None] = mapped_column(String(64), nullable=True)
    fulfilment_feasibility: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    dataset_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    material_concept: Mapped[MaterialConcept | None] = relationship()
    dataset_version: Mapped[DatasetVersion | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<ExchangeOpportunity {self.opportunity_type} "
            f"status={self.opportunity_status}>"
        )


class ConversionPrediction(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A listing conversion likelihood prediction."""

    __tablename__ = "conversion_predictions"
    __table_args__ = (
        CheckConstraint(
            "listing_type IN ('supply','demand')",
            name="ck_conversion_predictions_listing_type_valid",
        ),
        CheckConstraint(
            "conversion_probability >= 0 AND conversion_probability <= 1",
            name="ck_conversion_predictions_probability_range",
        ),
        Index("ix_conversion_predictions_organisation_id", "organisation_id"),
        Index("ix_conversion_predictions_listing_stage", "listing_id", "target_stage"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    listing_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False, index=True
    )
    listing_type: Mapped[str] = mapped_column(String(16), nullable=False)
    target_stage: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    conversion_probability: Mapped[float] = mapped_column(nullable=False)
    confidence_interval_lower: Mapped[float | None] = mapped_column(nullable=True)
    confidence_interval_upper: Mapped[float | None] = mapped_column(nullable=True)
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    dataset_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    feature_contributions: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    prediction_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
        index=True,
    )
    data_sufficient: Mapped[bool] = mapped_column(
        nullable=False, server_default=text("false")
    )
    warning: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    dataset_version: Mapped[DatasetVersion | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ConversionPrediction {self.listing_type} {self.target_stage}>"


class FulfilmentRiskAssessment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A fulfilment risk prediction for an order or shipment."""

    __tablename__ = "fulfilment_risk_assessments"
    __table_args__ = (
        CheckConstraint(
            "risk_level IN ('low','medium','high','critical')",
            name="ck_fulfilment_risk_assessments_level_valid",
        ),
        CheckConstraint(
            "risk_score >= 0 AND risk_score <= 1",
            name="ck_fulfilment_risk_assessments_score_range",
        ),
        CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="ck_fulfilment_risk_assessments_confidence_range",
        ),
        Index("ix_fulfilment_risk_assessments_organisation_id", "organisation_id"),
        Index("ix_fulfilment_risk_assessments_type_level", "risk_type", "risk_level"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    order_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    shipment_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("shipments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    risk_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    risk_level: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    risk_score: Mapped[float] = mapped_column(nullable=False)
    confidence_score: Mapped[float | None] = mapped_column(nullable=True)
    risk_factors: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommended_actions: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    dataset_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    assessment_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
        index=True,
    )
    data_sufficient: Mapped[bool] = mapped_column(
        nullable=False, server_default=text("false")
    )
    warning: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    dataset_version: Mapped[DatasetVersion | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<FulfilmentRiskAssessment {self.risk_type} {self.risk_level}>"


class CostEstimate(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A delivered cost estimate for a supply-demand pair."""

    __tablename__ = "cost_estimates"
    __table_args__ = (
        CheckConstraint(
            "distance_km IS NULL OR distance_km >= 0",
            name="ck_cost_estimates_distance_non_negative",
        ),
        CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="ck_cost_estimates_confidence_range",
        ),
        Index("ix_cost_estimates_organisation_id", "organisation_id"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    supply_listing_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("supply_listings.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    demand_listing_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("demand_listings.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    origin_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    destination_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    distance_km: Mapped[float | None] = mapped_column(nullable=True)
    quantity_tonnes: Mapped[float | None] = mapped_column(nullable=True)
    estimated_freight_cost: Mapped[float | None] = mapped_column(nullable=True)
    estimated_handling_cost: Mapped[float | None] = mapped_column(nullable=True)
    estimated_total_cost: Mapped[float | None] = mapped_column(nullable=True)
    cost_currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    cost_breakdown: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(nullable=True)
    data_sufficient: Mapped[bool] = mapped_column(
        nullable=False, server_default=text("false")
    )
    warning: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<CostEstimate {self.origin_location} -> {self.destination_location}>"


class PredictiveAlert(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A predictive alert for opportunities and risks."""

    __tablename__ = "predictive_alerts"
    __table_args__ = (
        CheckConstraint(
            "severity IN ('info','low','medium','high','critical')",
            name="ck_predictive_alerts_severity_valid",
        ),
        CheckConstraint(
            "alert_status IN ('pending','sent','acknowledged','dismissed','expired')",
            name="ck_predictive_alerts_status_valid",
        ),
        Index("ix_predictive_alerts_organisation_id", "organisation_id"),
        Index("ix_predictive_alerts_type_status", "alert_type", "alert_status"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    alert_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    related_entity_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    related_entity_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True, index=True
    )
    alert_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'pending'"), index=True
    )
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    acknowledged_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    dismissed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    data_sufficient: Mapped[bool] = mapped_column(
        nullable=False, server_default=text("false")
    )

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<PredictiveAlert {self.alert_type} {self.severity}>"
