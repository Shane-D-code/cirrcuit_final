"""Applicability rule review model.

An audited reviewer decision on an applicability rule version, with change
reasons and the preserved rule state snapshot. Only authorised reviewers may
approve rule versions.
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
    from app.models.user import User
    from app.modules.policy.models.applicability_rule import ApplicabilityRule


class ApplicabilityRuleReview(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A reviewer decision on an applicability rule."""

    __tablename__ = "applicability_rule_reviews"
    __table_args__ = (
        CheckConstraint(
            "decision IN ('approved','rejected','review_required')",
            name="ck_applicability_rule_reviews_decision_valid",
        ),
        Index("ix_applicability_rule_reviews_rule_id", "rule_id"),
        Index("ix_applicability_rule_reviews_reviewer", "reviewer_user_id"),
    )

    rule_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("applicability_rules.id", ondelete="CASCADE"),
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
    original_data_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    corrected_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    rule: Mapped[ApplicabilityRule] = relationship(back_populates="reviews")
    reviewer: Mapped[User] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ApplicabilityRuleReview rule={self.rule_id} decision={self.decision}>"
