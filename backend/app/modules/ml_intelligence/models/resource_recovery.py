"""Resource recovery intelligence models (Phase 9D).

- ResourceRecoveryOpportunity: identified material-to-application recovery
  opportunities.
- RecommendationReview: human review of resource recovery recommendations.
- ProcessingRequirement: structured pre-processing / treatment guidance.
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
    from app.models.material_profile import MaterialProfile
    from app.models.organisation import Organisation
    from app.models.user import User
    from app.modules.knowledge_graph.models.facility import Facility


class ResourceRecoveryOpportunity(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An identified resource recovery opportunity."""

    __tablename__ = "resource_recovery_opportunities"
    __table_args__ = (
        CheckConstraint(
            "opportunity_status IN "
            "('identified','under_review','approved','rejected','in_progress',"
            "'completed','archived')",
            name="ck_resource_recovery_opportunities_status_valid",
        ),
        CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="ck_resource_recovery_opportunities_confidence_range",
        ),
        CheckConstraint(
            "estimated_quantity IS NULL OR estimated_quantity >= 0",
            name="ck_resource_recovery_opportunities_quantity_non_negative",
        ),
        Index("ix_resource_recovery_opportunities_organisation_id", "organisation_id"),
        Index(
            "ix_resource_recovery_opportunities_profile_status",
            "material_profile_id",
            "opportunity_status",
        ),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    source_facility_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    material_profile_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    material_concept_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_concepts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    target_application_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_applications.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    target_application_name: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    target_industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    opportunity_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'identified'"), index=True
    )
    technical_assessment: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    regulatory_assessment: Mapped[str | None] = mapped_column(Text, nullable=True)
    processing_requirements: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    estimated_quantity: Mapped[float | None] = mapped_column(nullable=True)
    quantity_unit: Mapped[str | None] = mapped_column(String(32), nullable=True)
    geographic_scope: Mapped[str | None] = mapped_column(String(128), nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(nullable=True)
    limitations: Mapped[str | None] = mapped_column(Text, nullable=True)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    source_facility: Mapped[Facility | None] = relationship()
    material_profile: Mapped[MaterialProfile] = relationship()
    material_concept: Mapped[MaterialConcept | None] = relationship()
    reviewer: Mapped[User | None] = relationship()
    reviews: Mapped[list[RecommendationReview]] = relationship(
        back_populates="opportunity", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<ResourceRecoveryOpportunity {self.target_application_name} "
            f"status={self.opportunity_status}>"
        )


class RecommendationReview(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Human review of a resource recovery recommendation."""

    __tablename__ = "recommendation_reviews"
    __table_args__ = (
        CheckConstraint(
            "review_status IN "
            "('identified','under_review','approved','rejected','in_progress',"
            "'completed','archived')",
            name="ck_recommendation_reviews_review_status_valid",
        ),
        CheckConstraint(
            "outcome IS NULL OR outcome IN "
            "('potentially_suitable','conditionally_suitable',"
            "'insufficient_information','technically_unsuitable',"
            "'regulatory_review_required')",
            name="ck_recommendation_reviews_outcome_valid",
        ),
        Index("ix_recommendation_reviews_organisation_id", "organisation_id"),
        Index(
            "ix_recommendation_reviews_opportunity_status",
            "opportunity_id",
            "review_status",
        ),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    opportunity_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resource_recovery_opportunities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    outcome: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reviewer_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_references: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    opportunity: Mapped[ResourceRecoveryOpportunity] = relationship(
        back_populates="reviews"
    )
    reviewer: Mapped[User | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<RecommendationReview opportunity={self.opportunity_id} status={self.review_status}>"


class ProcessingRequirement(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Structured pre-processing / treatment guidance for a material pathway."""

    __tablename__ = "processing_requirements"
    __table_args__ = (
        CheckConstraint(
            "processing_category IN "
            "('drying','separation','screening','blending','treatment',"
            "'quality_stabilization','other')",
            name="ck_processing_requirements_category_valid",
        ),
        CheckConstraint(
            "review_status IN ('pending','approved','rejected','needs_revision')",
            name="ck_processing_requirements_review_status_valid",
        ),
        Index("ix_processing_requirements_organisation_id", "organisation_id"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    material_category: Mapped[str | None] = mapped_column(
        String(128), nullable=True, index=True
    )
    target_application: Mapped[str | None] = mapped_column(String(255), nullable=True)
    processing_category: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    technical_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    applicable_property_conditions: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    source: Mapped[str | None] = mapped_column(String(255), nullable=True)
    review_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'pending'"), index=True
    )
    limitations: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ProcessingRequirement {self.processing_category} for {self.target_application}>"
