"""Applicability rule version model.

An immutable snapshot of an applicability rule at a point in time, so
historical applicability evaluations remain reproducible when a rule changes.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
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


class ApplicabilityRuleVersion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An immutable version snapshot of an applicability rule."""

    __tablename__ = "applicability_rule_versions"
    __table_args__ = (
        CheckConstraint(
            "version_number > 0",
            name="ck_applicability_rule_versions_version_positive",
        ),
        Index("ix_applicability_rule_versions_rule_id", "rule_id"),
        Index(
            "uq_applicability_rule_versions_rule_version",
            "rule_id",
            "version_number",
            unique=True,
        ),
    )

    rule_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("applicability_rules.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1")
    )
    snapshot_data: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    rule: Mapped[ApplicabilityRule] = relationship(back_populates="versions")
    created_by: Mapped[User | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ApplicabilityRuleVersion rule={self.rule_id} v={self.version_number}>"
