"""Material quality intelligence models (Phase 9B).

- MaterialQualityAnomaly: detected material observation anomalies.
- AnomalyReview: human review workflow for anomalies.
- QualityReview: human review workflow for material property predictions.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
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
    from app.models.material_property_observation import MaterialPropertyObservation
    from app.models.organisation import Organisation
    from app.models.user import User
    from app.modules.policy.models.dataset_version import DatasetVersion
    from app.modules.policy.models.model_registry import ModelRegistry


class MaterialQualityAnomaly(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A detected anomaly in a material property observation.

    An anomaly is an investigation signal, not a compliance decision.
    It does not automatically invalidate a measurement or reject a material.
    """

    __tablename__ = "material_quality_anomalies"
    __table_args__ = (
        CheckConstraint(
            "severity IN ('info','low','medium','high','critical')",
            name="ck_material_quality_anomalies_severity_valid",
        ),
        CheckConstraint(
            "review_status IN "
            "('detected','under_review','confirmed','dismissed','needs_lab_test')",
            name="ck_material_quality_anomalies_review_status_valid",
        ),
        CheckConstraint(
            "anomaly_score IS NULL OR anomaly_score >= 0",
            name="ck_material_quality_anomalies_score_non_negative",
        ),
        Index("ix_material_quality_anomalies_organisation_id", "organisation_id"),
        Index(
            "ix_material_quality_anomalies_profile_status",
            "material_profile_id",
            "review_status",
        ),
        Index(
            "ix_material_quality_anomalies_detection", "detection_timestamp", "severity"
        ),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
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
    observation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_property_observations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    property_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    observed_value: Mapped[float | None] = mapped_column(nullable=True)
    unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    expected_min: Mapped[float | None] = mapped_column(nullable=True)
    expected_max: Mapped[float | None] = mapped_column(nullable=True)
    detection_method: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    anomaly_score: Mapped[float | None] = mapped_column(nullable=True)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    supporting_observation_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )

    review_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'detected'"), index=True
    )
    reviewer_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    detection_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
        index=True,
    )

    model_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("model_registry.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    dataset_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Relationships
    organisation: Mapped[Organisation] = relationship()
    material_profile: Mapped[MaterialProfile] = relationship()
    material_concept: Mapped[MaterialConcept | None] = relationship()
    observation: Mapped[MaterialPropertyObservation | None] = relationship()
    reviewer: Mapped[User | None] = relationship()
    model: Mapped[ModelRegistry | None] = relationship()
    dataset_version: Mapped[DatasetVersion | None] = relationship()
    reviews: Mapped[list[AnomalyReview]] = relationship(
        back_populates="anomaly", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<MaterialQualityAnomaly {self.property_name} "
            f"severity={self.severity} review={self.review_status}>"
        )


class AnomalyReview(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Human review of a material quality anomaly."""

    __tablename__ = "anomaly_reviews"
    __table_args__ = (
        CheckConstraint(
            "review_status IN "
            "('detected','under_review','confirmed','dismissed','needs_lab_test')",
            name="ck_anomaly_reviews_review_status_valid",
        ),
        Index("ix_anomaly_reviews_organisation_id", "organisation_id"),
        Index("ix_anomaly_reviews_anomaly_status", "anomaly_id", "review_status"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    anomaly_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_quality_anomalies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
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
    organisation: Mapped[Organisation] = relationship()
    anomaly: Mapped[MaterialQualityAnomaly] = relationship(back_populates="reviews")
    reviewer: Mapped[User | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<AnomalyReview anomaly={self.anomaly_id} status={self.review_status}>"


class QualityReview(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Human review of a material property prediction."""

    __tablename__ = "quality_reviews"
    __table_args__ = (
        CheckConstraint(
            "review_status IN ('pending','approved','rejected','needs_revision')",
            name="ck_quality_reviews_review_status_valid",
        ),
        Index("ix_quality_reviews_organisation_id", "organisation_id"),
        Index(
            "ix_quality_reviews_prediction_status",
            "prediction_record_id",
            "review_status",
        ),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    prediction_record_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("prediction_records.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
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
    organisation: Mapped[Organisation] = relationship()
    reviewer: Mapped[User | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<QualityReview prediction={self.prediction_record_id} status={self.review_status}>"
