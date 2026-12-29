"""ML extraction review model.

An audited reviewer decision on a candidate machine-learning document
extraction.  Model output is a suggestion: extracted values become evidence
only after a reviewer approves them.  The original extraction output and any
reviewer corrections are both preserved, append-only.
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
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User


class MLExtractionReview(Base, TimestampMixin):
    """A reviewer decision on a candidate ML document extraction."""

    __tablename__ = "ml_extraction_reviews"
    __table_args__ = (
        CheckConstraint(
            "decision IN ('approved','rejected','review_required')",
            name="ck_ml_extraction_reviews_decision_valid",
        ),
        Index("ix_ml_extraction_reviews_result_id", "extraction_result_id"),
        Index("ix_ml_extraction_reviews_reviewer", "reviewer_user_id"),
        Index(
            "ix_ml_extraction_reviews_result_decision",
            "extraction_result_id",
            "decision",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
    )
    extraction_result_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("extraction_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reviewer_user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    original_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    corrected_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    def __repr__(self):  # pragma: no cover - debug convenience
        return f"<MLExtractionReview {self.extraction_result_id} decision={self.decision}>"
