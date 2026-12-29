"""Policy ingestion history model.

Records retrieval attempts, timestamps, source URLs, HTTP statuses and hash
before/after for source monitoring and ingestion history.  Tracks source
ingestion history per the regulatory source registry requirements.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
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
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.policy.policy_document import PolicyDocument


class PolicyIngestionHistory(Base, UUIDPrimaryKeyMixin):
    """A recorded source ingestion / retrieval attempt."""

    __tablename__ = "policy_ingestion_history"
    __table_args__ = (
        CheckConstraint(
            "length(trim(source_url)) > 0",
            name="ck_policy_ingestion_history_source_url_not_blank",
        ),
        Index("ix_policy_ingestion_history_document_id", "document_id"),
        Index("ix_policy_ingestion_history_retrieval", "retrieval_timestamp"),
    )

    document_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_documents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    retrieval_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    http_status: Mapped[int | None] = mapped_column(nullable=True)
    hash_before: Mapped[str | None] = mapped_column(String(64), nullable=True)
    hash_after: Mapped[str | None] = mapped_column(String(64), nullable=True)
    success: Mapped[bool] = mapped_column(nullable=False, server_default=text("false"))
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    document: Mapped[PolicyDocument | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<PolicyIngestionHistory {self.source_url} success={self.success}>"
