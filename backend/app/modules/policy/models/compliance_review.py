"""Compliance review model.

An audited reviewer decision on a compliance assessment, with change reasons
and previous/new state. All review decisions are attributable to an
authenticated user and audited.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.modules.policy.models.compliance_assessment import ComplianceAssessment


class ComplianceReview(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A reviewer decision on a compliance assessment."""

    __tablename__ = "compliance_reviews"
    __table_args__ = (
        CheckConstraint(
            "decision IN ('approved','rejected','review_required')",
            name="ck_compliance_reviews_decision_valid",
        ),
        Index("ix_compliance_reviews_assessment_id", "assessment_id"),
        Index("ix_compliance_reviews_reviewer", "reviewer_user_id"),
    )

    assessment_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("compliance_assessments.id", ondelete="CASCADE"),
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
    previous_state: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_state: Mapped[str | None] = mapped_column(String(32), nullable=True)

    assessment: Mapped[ComplianceAssessment] = relationship(back_populates="reviews")
    reviewer: Mapped[User] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ComplianceReview assessment={self.assessment_id} decision={self.decision}>"
