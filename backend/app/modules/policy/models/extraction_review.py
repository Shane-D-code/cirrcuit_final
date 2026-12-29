"""Extraction review model.

An audited reviewer decision on a candidate extraction, with correction
reasons and the preserved original extraction output.  Review decisions are
append-only and audited.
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
    from app.models.policy.policy_extraction import PolicyExtraction
    from app.models.user import User


class ExtractionReview(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A reviewer decision on a candidate policy extraction."""

    __tablename__ = "extraction_reviews"
    __table_args__ = (
        CheckConstraint(
            "decision IN ('approved','rejected','review_required')",
            name="ck_extraction_reviews_decision_valid",
        ),
        Index("ix_extraction_reviews_extraction_id", "extraction_id"),
        Index("ix_extraction_reviews_reviewer", "reviewer_user_id"),
    )

    extraction_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_extractions.id", ondelete="CASCADE"),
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
    original_data_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    corrected_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    extraction: Mapped[PolicyExtraction] = relationship(back_populates="reviews")
    reviewer: Mapped[User] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ExtractionReview {self.extraction_id} decision={self.decision}>"
