"""Policy obligation review model.

An audited reviewer decision on a policy obligation, with change reasons and
the preserved obligation state snapshot. Review decisions are append-only and
audited, enabling the controlled obligation lifecycle.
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
    from app.modules.policy.models.policy_obligation import PolicyObligation


class PolicyObligationReview(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A reviewer decision on a policy obligation."""

    __tablename__ = "policy_obligation_reviews"
    __table_args__ = (
        CheckConstraint(
            "decision IN ('approved','rejected','review_required')",
            name="ck_policy_obligation_reviews_decision_valid",
        ),
        Index("ix_policy_obligation_reviews_obligation_id", "obligation_id"),
        Index("ix_policy_obligation_reviews_reviewer", "reviewer_user_id"),
    )

    obligation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_obligations.id", ondelete="CASCADE"),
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

    obligation: Mapped[PolicyObligation] = relationship(back_populates="reviews")
    reviewer: Mapped[User] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<PolicyObligationReview obligation={self.obligation_id} decision={self.decision}>"
