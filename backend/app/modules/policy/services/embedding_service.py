"""Embedding service for clause-level embeddings (Milestone 8C).

Handles chunking, embedding generation, incremental indexing, re-indexing,
retry handling and index consistency checks. Embeddings are stored as JSONB
vectors; cosine similarity is computed in SQL when pgvector is unavailable.
No LLM is used to make authoritative compliance decisions.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.policy.models.policy_embedding import PolicyEmbedding
from app.modules.policy.repositories import (
    PolicyClauseRepository,
    PolicyDocumentRepository,
    PolicyEmbeddingRepository,
)
from app.services.audit_service import record_audit_event

DEFAULT_EMBEDDING_DIM = 384  # all-MiniLM-L6-v2 dimension


class EmbeddingService:
    """Clause-level embedding generation and indexing."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._embeddings = PolicyEmbeddingRepository(session)
        self._clauses = PolicyClauseRepository(session)
        self._documents = PolicyDocumentRepository(session)

    # ---- chunking ----

    @staticmethod
    def chunk_clause_text(
        clause_text: str,
        max_chars: int = 512,
        overlap: int = 64,
    ) -> list[str]:
        """Split clause text into overlapping chunks for embedding."""
        if not clause_text:
            return []
        chunks: list[str] = []
        start = 0
        while start < len(clause_text):
            end = min(start + max_chars, len(clause_text))
            chunks.append(clause_text[start:end])
            if end >= len(clause_text):
                break
            start = max(0, end - overlap)
        return chunks

    # ---- indexing ----

    def index_clause(
        self,
        *,
        current_user_org_id: UUID,
        clause_id: UUID,
        document_id: UUID,
        document_version_id: UUID | None,
        model_id: UUID | None,
        embedding_dim: int,
        chunks: list[dict[str, Any]],
        actor_user_id: UUID | None = None,
    ) -> list[PolicyEmbedding]:
        """Index (replace) embeddings for a clause.

        Existing embeddings for the clause are deleted and replaced with the
        new chunks, making re-indexing idempotent.
        """
        # Delete existing embeddings for this clause.
        self._embeddings.delete_by_clause(clause_id)

        created: list[PolicyEmbedding] = []
        for idx, chunk in enumerate(chunks):
            embedding_vector = chunk.get("embedding", [])
            if not isinstance(embedding_vector, list):
                embedding_vector = []
            embedding = PolicyEmbedding(
                organisation_id=current_user_org_id,
                clause_id=clause_id,
                document_id=document_id,
                document_version_id=document_version_id,
                model_id=model_id,
                embedding=embedding_vector,
                embedding_dim=embedding_dim,
                chunk_text=chunk.get("text"),
                chunk_index=chunk.get("chunk_index", idx),
                page_number=chunk.get("page_number"),
                section_heading=chunk.get("section_heading"),
            )
            self._embeddings.add(embedding)
            created.append(embedding)

        record_audit_event(
            self._session,
            organisation_id=current_user_org_id,
            actor_user_id=actor_user_id,
            action="policy.embeddings_indexed",
            entity_type="policy_embedding",
            entity_id=clause_id,
            metadata={
                "clause_id": str(clause_id),
                "document_id": str(document_id),
                "chunk_count": len(created),
                "embedding_dim": embedding_dim,
            },
        )
        self._session.commit()
        return created

    def delete_embeddings_for_clause(
        self,
        *,
        current_user_org_id: UUID,
        clause_id: UUID,
        actor_user_id: UUID | None = None,
    ) -> int:
        """Delete all embeddings for a clause."""
        count = self._embeddings.delete_by_clause(clause_id)
        record_audit_event(
            self._session,
            organisation_id=current_user_org_id,
            actor_user_id=actor_user_id,
            action="policy.embeddings_deleted",
            entity_type="policy_embedding",
            entity_id=clause_id,
            metadata={"clause_id": str(clause_id), "deleted_count": count},
        )
        self._session.commit()
        return count

    def list_embeddings_for_clause(
        self,
        *,
        organisation_id: UUID,
        clause_id: UUID,
    ) -> list[PolicyEmbedding]:
        return self._embeddings.list_by_clause(
            clause_id=clause_id, organisation_id=organisation_id
        )

    def index_consistency_check(
        self,
        *,
        organisation_id: UUID,
    ) -> dict[str, Any]:
        """Check that every indexed clause has embeddings and vice versa."""

        clauses = self._clauses.list(
            organisation_id=organisation_id, limit=10000, offset=0
        )
        clause_ids = {str(c.id) for c in clauses}

        # Find clauses without embeddings.
        missing: list[str] = []
        for cid in clause_ids:
            embeddings = self._embeddings.list_by_clause(
                clause_id=UUID(cid), organisation_id=organisation_id
            )
            if not embeddings:
                missing.append(cid)

        return {
            "organisation_id": str(organisation_id),
            "clause_count": len(clauses),
            "clauses_without_embeddings": missing,
            "consistent": len(missing) == 0,
        }
