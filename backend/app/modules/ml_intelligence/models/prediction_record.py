"""Prediction record model.

Preserves provenance for every ML prediction produced by CIRCUIT:
prediction type, input references, model/dataset/feature versions,
output, confidence/uncertainty, explanation, timestamp, status,
and human feedback.

Raw input data is NOT stored in prediction logs to avoid unnecessary
persistence of sensitive industrial or laboratory data.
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
    from app.models.organisation import Organisation
    from app.models.user import User
    from app.modules.policy.models.dataset_version import DatasetVersion
    from app.modules.policy.models.model_registry import ModelRegistry


class PredictionRecord(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A single ML prediction with full provenance."""

    __tablename__ = "prediction_records"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending','completed','failed','superseded')",
            name="ck_prediction_records_status_valid",
        ),
        CheckConstraint(
            "length(trim(prediction_type)) > 0",
            name="ck_prediction_records_type_not_blank",
        ),
        Index("ix_prediction_records_organisation_id", "organisation_id"),
        Index("ix_prediction_records_type_status", "prediction_type", "status"),
        Index("ix_prediction_records_model_version", "model_id", "model_version"),
        Index("ix_prediction_records_prediction_timestamp", "prediction_timestamp"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    prediction_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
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
    feature_version: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Input references (pointers to source data, not raw data itself)
    input_references: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )

    # Prediction output
    prediction_output: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    confidence: Mapped[float | None] = mapped_column(nullable=True)
    uncertainty: Mapped[float | None] = mapped_column(nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    prediction_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'pending'"), index=True
    )

    # Human feedback
    human_feedback: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    human_feedback_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    human_feedback_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    model: Mapped[ModelRegistry | None] = relationship()
    dataset_version: Mapped[DatasetVersion | None] = relationship()
    feedback_user: Mapped[User | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<PredictionRecord {self.prediction_type} "
            f"model={self.model_version} status={self.status}>"
        )
