"""ML model registry model.

Tracks ML models with name, version, type, artefact hash, deployment and
approval status, and known limitations. Models are evaluated against
baseline before deployment; no foundation model is trained from scratch.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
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
    from app.modules.policy.models.dataset_version import DatasetVersion
    from app.modules.policy.models.evaluation_result import EvaluationResult


class ModelRegistry(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A registered ML model with evaluation metadata."""

    __tablename__ = "model_registry"
    __table_args__ = (
        CheckConstraint(
            "model_type IN "
            "('embedding','classifier','anomaly_detector','forecaster','ranker','ner','reranker','extraction','other','regressor')",
            name="ck_model_registry_model_type_valid",
        ),
        CheckConstraint(
            "deployment_status IN ('candidate','evaluated','approved',"
            "'deprecated','retired')",
            name="ck_model_registry_deployment_status_valid",
        ),
        CheckConstraint(
            "approval_status IN ('candidate','evaluated','approved',"
            "'deprecated','retired')",
            name="ck_model_registry_approval_status_valid",
        ),
        CheckConstraint(
            "length(trim(model_name)) > 0",
            name="ck_model_registry_name_not_blank",
        ),
        CheckConstraint(
            "length(trim(model_version)) > 0",
            name="ck_model_registry_version_not_blank",
        ),
        Index("ix_model_registry_organisation_id", "organisation_id"),
        Index("ix_model_registry_name", "model_name"),
        Index("ix_model_registry_type", "model_type"),
        Index("ix_model_registry_deployment", "deployment_status"),
        Index("ix_model_registry_approval", "approval_status"),
        Index(
            "uq_model_registry_name_version_org",
            "model_name",
            "model_version",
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
    model_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    model_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    dataset_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    evaluation_config: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    evaluation_metrics: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    artefact_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    artefact_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    deployment_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'candidate'"), index=True
    )
    approval_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'candidate'"), index=True
    )
    known_limitations: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    dataset_version: Mapped[DatasetVersion | None] = relationship()
    evaluations: Mapped[list[EvaluationResult]] = relationship(
        back_populates="model", cascade="all, delete-orphan"
    )

    @property
    def is_approved(self) -> bool:
        return self.approval_status == "approved"

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ModelRegistry {self.model_name} v={self.model_version} status={self.approval_status}>"
