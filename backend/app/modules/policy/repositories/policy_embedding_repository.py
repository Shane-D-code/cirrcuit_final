"""Repository for policy embeddings."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.policy.models.policy_embedding import PolicyEmbedding


class PolicyEmbeddingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_by_clause(
        self,
        clause_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyEmbedding]:
        stmt = select(PolicyEmbedding).where(PolicyEmbedding.clause_id == clause_id)
        embedding = self._session.scalars(stmt).first()
        if embedding is not None and not self._visible(embedding, organisation_id):
            return []
        stmt = (
            stmt.order_by(PolicyEmbedding.chunk_index.asc()).offset(offset).limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def list_by_model(
        self,
        model_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyEmbedding]:
        stmt = select(PolicyEmbedding).where(PolicyEmbedding.model_id == model_id)
        stmt = (
            stmt.order_by(PolicyEmbedding.created_at.desc()).offset(offset).limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count_by_model(
        self,
        model_id: uuid.UUID,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(PolicyEmbedding.id)).where(
            PolicyEmbedding.model_id == model_id
        )
        for column, value in filters.items():
            if hasattr(PolicyEmbedding, column) and value is not None:
                stmt = stmt.where(getattr(PolicyEmbedding, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, embedding: PolicyEmbedding) -> PolicyEmbedding:
        self._session.add(embedding)
        self._session.flush()
        return embedding

    def delete(self, embedding: PolicyEmbedding) -> None:
        self._session.delete(embedding)
        self._session.flush()

    def delete_by_clause(self, clause_id: uuid.UUID) -> int:
        """Delete all embeddings for a clause. Returns count deleted."""
        result = self._session.execute(
            select(PolicyEmbedding).where(PolicyEmbedding.clause_id == clause_id)
        )
        embeddings = result.scalars().all()
        for e in embeddings:
            self._session.delete(e)
        return len(embeddings)

    @staticmethod
    def _visible(embedding: PolicyEmbedding, organisation_id: uuid.UUID | None) -> bool:
        if embedding.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return embedding.organisation_id == organisation_id
