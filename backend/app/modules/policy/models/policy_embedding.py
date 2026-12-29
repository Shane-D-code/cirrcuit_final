"""Policy embedding model.

Stored clause-level embeddings (JSONB vector) for semantic retrieval fallback
when pgvector is unavailable. Embeddings are versioned by model and re-indexed
incrementally. Retrieval provenance is preserved via clause/document links.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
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
    from app.modules.policy.models.model_registry import ModelRegistry
    from app.modules.policy.models.policy_clause import PolicyClause
    from app.modules.policy.models.policy_document import PolicyDocument
    from app.modules.policy.models.policy_document_version import (
        PolicyDocumentVersion,
    )


class PolicyEmbedding(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A stored clause-level embedding for semantic retrieval."""

    __tablename__ = "policy_embeddings"
    __table_args__ = (
        CheckConstraint(
            "embedding_dim > 0",
            name="ck_policy_embeddings_dim_positive",
        ),
        CheckConstraint(
            "chunk_index >= 0",
            name="ck_policy_embeddings_chunk_non_negative",
        ),
        Index("ix_policy_embeddings_organisation_id", "organisation_id"),
        Index("ix_policy_embeddings_clause_id", "clause_id"),
        Index("ix_policy_embeddings_document_id", "document_id"),
        Index("ix_policy_embeddings_model_id", "model_id"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    clause_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_clauses.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    document_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_documents.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    document_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_document_versions.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    model_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("model_registry.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    embedding: Mapped[list[float]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    embedding_dim: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    chunk_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    chunk_index: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section_heading: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    clause: Mapped[PolicyClause | None] = relationship()
    document: Mapped[PolicyDocument | None] = relationship()
    document_version: Mapped[PolicyDocumentVersion | None] = relationship()
    model: Mapped[ModelRegistry | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<PolicyEmbedding clause={self.clause_id} dim={self.embedding_dim}>"
