"""Policy document version model.

An immutable snapshot of a policy document's metadata at a point in time.
Supports effective periods so historical assessments remain reproducible when
a document changes.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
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
    from app.models.policy.policy_document import PolicyDocument


class PolicyDocumentVersion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An immutable version snapshot of a policy document."""

    __tablename__ = "policy_document_versions"
    __table_args__ = (
        CheckConstraint(
            "version_number > 0",
            name="ck_policy_document_versions_version_positive",
        ),
        CheckConstraint(
            "(effective_period_end IS NULL) OR (effective_period_start IS NULL) "
            "OR (effective_period_end >= effective_period_start)",
            name="ck_policy_document_versions_valid_period",
        ),
        Index("ix_policy_document_versions_document_id", "document_id"),
        Index(
            "ix_policy_document_versions_version",
            "document_id",
            "version_number",
            unique=True,
        ),
    )

    document_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1")
    )
    snapshot_data: Mapped[dict | None] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    effective_period_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_period_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    document: Mapped[PolicyDocument] = relationship(back_populates="versions")

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<PolicyDocumentVersion doc={self.document_id} v={self.version_number}>"
