"""Policy extraction model.

A candidate structured extraction from a policy document, with confidence
scoring, extraction provenance and the review state machine
(pending / completed / review_required / approved / rejected / superseded /
withdrawn).  Unverified extractions never become authoritative obligations.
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
    from app.models.policy.extraction_review import ExtractionReview
    from app.models.policy.policy_document import PolicyDocument
    from app.models.user import User


class PolicyExtraction(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A candidate extraction from a policy document awaiting review."""

    __tablename__ = "policy_extractions"
    __table_args__ = (
        CheckConstraint(
            "review_status IN "
            "('pending','completed','review_required','approved',"
            "'rejected','superseded','withdrawn')",
            name="ck_policy_extractions_review_status",
        ),
        Index("ix_policy_extractions_document_id", "document_id"),
        Index("ix_policy_extractions_extraction_result_id", "extraction_result_id"),
        Index("ix_policy_extractions_extraction_version_id", "extraction_version_id"),
        Index("ix_policy_extractions_organisation_id", "organisation_id"),
        Index("ix_policy_extractions_org_review", "organisation_id", "review_status"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    document_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    extraction_result_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("extraction_results.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    extraction_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("extraction_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    extractor_version: Mapped[str] = mapped_column(String(64), nullable=False)
    extraction_version: Mapped[str] = mapped_column(String(64), nullable=False)
    review_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'pending'")
    )
    candidate_data: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    confidence_score: Mapped[float | None] = mapped_column(nullable=True)
    provenance: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    reviewer_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    review_decision_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    correction_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    corrected_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    document: Mapped[PolicyDocument] = relationship(back_populates="extractions")
    reviewer: Mapped[User | None] = relationship()
    reviews: Mapped[list[ExtractionReview]] = relationship(
        back_populates="extraction", cascade="all, delete-orphan"
    )

    @property
    def is_approved(self) -> bool:
        return self.review_status == "approved"

    @property
    def is_rejected(self) -> bool:
        return self.review_status == "rejected"

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<PolicyExtraction {self.id} status={self.review_status}>"
