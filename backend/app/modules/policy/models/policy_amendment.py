"""Policy amendment model.

An explicit amendment / supersession relationship between two policy documents.
Amendment relationships are never inferred from chronology or title; they are
recorded explicitly and verified by a reviewer.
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
    from app.models.policy.policy_document import PolicyDocument
    from app.models.user import User


class PolicyAmendment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An explicit amendment relationship between policy documents."""

    __tablename__ = "policy_amendments"
    __table_args__ = (
        CheckConstraint(
            "length(trim(amendment_type)) > 0",
            name="ck_policy_amendments_amendment_type_not_blank",
        ),
        Index("ix_policy_amendments_amends", "amends_document_id"),
        Index("ix_policy_amendments_amended", "amended_document_id"),
    )

    amends_document_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    amended_document_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    amendment_type: Mapped[str] = mapped_column(String(64), nullable=False)
    changed_clauses_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    legal_significance: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    amends_document: Mapped[PolicyDocument] = relationship(
        foreign_keys=[amends_document_id]
    )
    amended_document: Mapped[PolicyDocument] = relationship(
        foreign_keys=[amended_document_id]
    )
    reviewer: Mapped[User | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<PolicyAmendment {self.amends_document_id} -> "
            f"{self.amended_document_id} ({self.amendment_type})>"
        )
