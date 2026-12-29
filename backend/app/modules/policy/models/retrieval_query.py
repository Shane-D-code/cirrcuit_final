"""Retrieval query model.

Search history for retrieval quality monitoring. Records query text, type,
results count, latency and metadata for each retrieval call, enabling
Recall@K and MRR benchmarking over time.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organisation import Organisation


class RetrievalQuery(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A recorded retrieval query for quality monitoring."""

    __tablename__ = "retrieval_queries"
    __table_args__ = (
        CheckConstraint(
            "query_type IN ('semantic','fulltext','hybrid','metadata')",
            name="ck_retrieval_queries_query_type_valid",
        ),
        CheckConstraint(
            "length(trim(query_text)) > 0",
            name="ck_retrieval_queries_query_not_blank",
        ),
        Index("ix_retrieval_queries_organisation_id", "organisation_id"),
        Index("ix_retrieval_queries_created_at", "created_at"),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    query_type: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'semantic'")
    )
    results_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    query_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        name="metadata",
    )

    organisation: Mapped[Organisation] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<RetrievalQuery type={self.query_type} results={self.results_count}>"
