"""Data drift record model.

Tracks feature-level drift detection results for deployed models.
Used for model monitoring and alerting when input data distributions
shift away from training distributions.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organisation import Organisation
    from app.modules.policy.models.dataset_version import DatasetVersion
    from app.modules.policy.models.model_registry import ModelRegistry


class DataDriftRecord(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A single feature-level drift detection result."""

    __tablename__ = "data_drift_records"
    __table_args__ = (
        CheckConstraint(
            "severity IN ('low','medium','high','critical')",
            name="ck_data_drift_records_severity_valid",
        ),
        CheckConstraint(
            "drift_score >= 0",
            name="ck_data_drift_records_score_non_negative",
        ),
        CheckConstraint(
            "drift_threshold >= 0",
            name="ck_data_drift_records_threshold_non_negative",
        ),
        Index("ix_data_drift_records_organisation_id", "organisation_id"),
        Index("ix_data_drift_records_feature", "feature_name", "detected_at"),
        Index("ix_data_drift_records_model_severity", "model_id", "severity"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    model_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("model_registry.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    dataset_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    feature_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    drift_metric: Mapped[str] = mapped_column(String(64), nullable=False)
    drift_score: Mapped[float] = mapped_column(nullable=False)
    drift_threshold: Mapped[float] = mapped_column(nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, index=True)

    drift_details: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )

    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
        index=True,
    )
    resolved: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    model: Mapped[ModelRegistry | None] = relationship()
    dataset_version: Mapped[DatasetVersion | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<DataDriftRecord feature={self.feature_name} "
            f"score={self.drift_score} severity={self.severity}>"
        )
