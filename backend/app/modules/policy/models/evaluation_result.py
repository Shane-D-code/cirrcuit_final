"""Evaluation result model.

Repeatable evaluation metrics per model/dataset pair. Metrics include
recall@K, MRR, citation correctness, retrieval relevance, version accuracy,
latency, human correction rate, hallucination rate and unsupported-claim
rate. Evaluation results are reproducible from versioned datasets.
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
    from app.models.user import User
    from app.modules.policy.models.dataset_version import DatasetVersion
    from app.modules.policy.models.model_registry import ModelRegistry


class EvaluationResult(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Evaluation metrics for a model on a dataset version."""

    __tablename__ = "evaluation_results"
    __table_args__ = (
        CheckConstraint(
            "approval_status IN ('pending','evaluated','approved',"
            "'deprecated','retired')",
            name="ck_evaluation_results_approval_status_valid",
        ),
        Index("ix_evaluation_results_model_id", "model_id"),
        Index("ix_evaluation_results_dataset_version", "dataset_version_id"),
        Index("ix_evaluation_results_approval", "approval_status"),
    )

    model_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("model_registry.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dataset_version_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("dataset_versions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    evaluation_config: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    metrics: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    human_correction_rate: Mapped[float | None] = mapped_column(nullable=True)
    hallucination_rate: Mapped[float | None] = mapped_column(nullable=True)
    unsupported_claim_rate: Mapped[float | None] = mapped_column(nullable=True)
    citation_correctness: Mapped[float | None] = mapped_column(nullable=True)
    approval_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'pending'"), index=True
    )
    reviewed_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    model: Mapped[ModelRegistry] = relationship(back_populates="evaluations")
    dataset_version: Mapped[DatasetVersion] = relationship(back_populates="evaluations")
    reviewed_by: Mapped[User | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<EvaluationResult model={self.model_id} dataset={self.dataset_version_id} status={self.approval_status}>"
