"""Dataset version model.

Versioned labelled datasets used for training and evaluation. Datasets are
created from reviewed and authorised examples; fine-tuning is conditional on
adequate reviewed data, clear task definition, dataset quality, legal
permission, evaluation baseline and measurable improvement.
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
    Integer,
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
    from app.modules.policy.models.evaluation_result import EvaluationResult
    from app.modules.policy.models.model_registry import ModelRegistry


class DatasetVersion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A versioned labelled dataset for ML training / evaluation."""

    __tablename__ = "dataset_versions"
    __table_args__ = (
        CheckConstraint(
            "row_count >= 0",
            name="ck_dataset_versions_row_count_non_negative",
        ),
        CheckConstraint(
            "length(trim(dataset_name)) > 0",
            name="ck_dataset_versions_name_not_blank",
        ),
        Index("ix_dataset_versions_organisation_id", "organisation_id"),
        Index("ix_dataset_versions_name", "dataset_name"),
        Index(
            "uq_dataset_versions_name_version_org",
            "dataset_name",
            "version",
            "organisation_id",
            unique=True,
        ),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    dataset_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    task_definition: Mapped[str | None] = mapped_column(Text, nullable=True)
    row_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    train_val_test_split: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    quality_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    legal_reviewed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    licence: Mapped[str | None] = mapped_column(String(128), nullable=True)
    sha256: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    downloaded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    attribution: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    evaluations: Mapped[list[EvaluationResult]] = relationship(
        back_populates="dataset_version", cascade="all, delete-orphan"
    )
    models: Mapped[list[ModelRegistry]] = relationship(back_populates="dataset_version")

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<DatasetVersion {self.dataset_name} v={self.version} rows={self.row_count}>"
