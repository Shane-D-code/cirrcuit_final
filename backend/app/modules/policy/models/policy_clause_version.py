"""Policy clause version model.

An immutable snapshot of a policy clause at a point in time, so historical
assessments remain reproducible when a clause is amended.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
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
    from app.models.policy.policy_clause import PolicyClause
    from app.models.user import User


class PolicyClauseVersion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An immutable version snapshot of a policy clause."""

    __tablename__ = "policy_clause_versions"
    __table_args__ = (
        CheckConstraint(
            "version_number > 0",
            name="ck_policy_clause_versions_version_positive",
        ),
        Index("ix_policy_clause_versions_clause_id", "clause_id"),
        Index(
            "ix_policy_clause_versions_version",
            "clause_id",
            "version_number",
            unique=True,
        ),
    )

    clause_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_clauses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1")
    )
    snapshot_data: Mapped[dict | None] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    clause: Mapped[PolicyClause] = relationship(back_populates="versions")
    created_by: Mapped[User | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<PolicyClauseVersion clause={self.clause_id} v={self.version_number}>"
