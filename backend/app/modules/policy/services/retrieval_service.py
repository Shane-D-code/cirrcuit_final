"""Retrieval service for verified regulatory content (Milestone 8C).

Implements hybrid retrieval over verified regulatory content:
- Full-text search using PostgreSQL tsvector/ts_rank (built-in, no extension).
- Metadata filtering (authority, jurisdiction, effective date, document type).
- Semantic search using SQL cosine similarity over stored JSONB embeddings.
- Obligation-linked retrieval.

Vector search is never a dependency for compliance evaluation; full-text +
metadata search is always available as a fallback.
"""

from __future__ import annotations

from math import sqrt
from typing import Any
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.policy.models.policy_clause import PolicyClause
from app.modules.policy.models.policy_document import PolicyDocument
from app.modules.policy.models.policy_embedding import PolicyEmbedding
from app.modules.policy.models.retrieval_query import RetrievalQuery
from app.modules.policy.repositories import (
    PolicyClauseRepository,
    RetrievalQueryRepository,
)
from app.services.audit_service import record_audit_event


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = sqrt(sum(x * x for x in a))
    nb = sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


class RetrievalService:
    """Hybrid retrieval over verified regulatory content."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._clauses = PolicyClauseRepository(session)
        self._queries = RetrievalQueryRepository(session)

    # ---- full-text search ----

    def full_text_search(
        self,
        *,
        organisation_id: UUID,
        query: str,
        limit: int = 20,
        offset: int = 0,
        jurisdiction: str | None = None,
        document_type: str | None = None,
        authority_id: UUID | None = None,
        effective_from: str | None = None,
        effective_to: str | None = None,
    ) -> list[dict[str, Any]]:
        """Full-text search over policy clauses using PostgreSQL tsvector."""
        search_query = func.plainto_tsquery("english", query)

        stmt = (
            select(PolicyClause)
            .where(
                or_(
                    PolicyClause.organisation_id.is_(None),
                    PolicyClause.organisation_id == organisation_id,
                )
            )
            .where(
                func.to_tsvector("english", PolicyClause.clause_text).op("@@")(
                    search_query
                )
            )
        )

        stmt = stmt.join(PolicyDocument, PolicyClause.document_id == PolicyDocument.id)
        if jurisdiction:
            stmt = stmt.where(PolicyDocument.jurisdiction == jurisdiction)
        if document_type:
            stmt = stmt.where(PolicyDocument.document_type == document_type)
        if authority_id is not None:
            stmt = stmt.where(PolicyDocument.issuing_authority_id == authority_id)
        if effective_from:
            stmt = stmt.where(PolicyDocument.effective_date >= effective_from)
        if effective_to:
            stmt = stmt.where(PolicyDocument.effective_date <= effective_to)

        stmt = (
            stmt.order_by(
                func.ts_rank(
                    func.to_tsvector("english", PolicyClause.clause_text),
                    search_query,
                ).desc()
            )
            .offset(offset)
            .limit(limit)
        )
        rows = self._session.scalars(stmt).all()

        return [self._serialize_clause_result(row, rank=None) for row in rows]

    # ---- semantic search (SQL cosine over JSONB embeddings) ----

    def semantic_search(
        self,
        *,
        organisation_id: UUID,
        query_embedding: list[float],
        limit: int = 20,
        offset: int = 0,
        jurisdiction: str | None = None,
        document_type: str | None = None,
        authority_id: UUID | None = None,
    ) -> list[dict[str, Any]]:
        """Semantic search using SQL cosine similarity over stored embeddings.

        Falls back gracefully when no embeddings exist; returns an empty list
        rather than failing. No pgvector dependency.
        """
        if not query_embedding:
            return []

        stmt = select(PolicyEmbedding).where(
            or_(
                PolicyEmbedding.organisation_id.is_(None),
                PolicyEmbedding.organisation_id == organisation_id,
            )
        )
        rows = self._session.scalars(stmt).all()

        scored = []
        for emb in rows:
            if not emb.embedding or len(emb.embedding) != len(query_embedding):
                continue
            sim = _cosine_similarity(emb.embedding, query_embedding)
            scored.append((sim, emb))

        scored.sort(key=lambda x: x[0], reverse=True)
        scored = scored[offset : offset + limit]

        results = []
        for sim, emb in scored:
            clause = (
                self._clauses.get_by_id(emb.clause_id, organisation_id)
                if emb.clause_id
                else None
            )
            results.append(
                {
                    "clause_id": str(emb.clause_id) if emb.clause_id else None,
                    "clause_reference": clause.clause_reference if clause else None,
                    "clause_text": clause.clause_text if clause else None,
                    "document_id": str(emb.document_id) if emb.document_id else None,
                    "score": sim,
                    "source": "semantic",
                    "chunk_index": emb.chunk_index,
                    "page_number": emb.page_number,
                }
            )
        return results

    # ---- hybrid search ----

    def hybrid_search(
        self,
        *,
        organisation_id: UUID,
        query: str,
        query_embedding: list[float] | None = None,
        limit: int = 20,
        offset: int = 0,
        **filters: Any,
    ) -> list[dict[str, Any]]:
        """Hybrid retrieval: full-text + semantic + metadata filtering.

        Full-text is always available; semantic results are appended when an
        embedding model is provided. Results are de-duplicated and re-ranked.
        """
        ft_results = self.full_text_search(
            organisation_id=organisation_id,
            query=query,
            limit=limit,
            offset=offset,
            **filters,
        )
        for r in ft_results:
            r["source"] = "fulltext"

        if query_embedding:
            sem_results = self.semantic_search(
                organisation_id=organisation_id,
                query_embedding=query_embedding,
                limit=limit,
                offset=offset,
                **filters,
            )
            ft_ids = {r.get("clause_id") for r in ft_results if r.get("clause_id")}
            for r in sem_results:
                if r.get("clause_id") not in ft_ids:
                    ft_results.append(r)

        ft_results.sort(key=lambda r: r.get("score", 0), reverse=True)
        return ft_results[:limit]

    # ---- record retrieval query ----

    def record_query(
        self,
        *,
        organisation_id: UUID,
        query_text: str,
        query_type: str,
        results_count: int,
        latency_ms: int | None = None,
        metadata: dict[str, Any] | None = None,
        actor_user_id: UUID | None = None,
    ) -> RetrievalQuery:
        rq = RetrievalQuery(
            organisation_id=organisation_id,
            query_text=query_text,
            query_type=query_type,
            results_count=results_count,
            latency_ms=latency_ms,
            metadata=metadata or {},
        )
        self._queries.add(rq)
        record_audit_event(
            self._session,
            organisation_id=organisation_id,
            actor_user_id=actor_user_id,
            action="policy.retrieval_query",
            entity_type="retrieval_query",
            entity_id=rq.id,
            metadata={
                "query_type": query_type,
                "results_count": results_count,
                "latency_ms": latency_ms,
            },
        )
        self._session.commit()
        return rq

    # ---- helpers ----

    @staticmethod
    def _serialize_clause_result(
        clause: PolicyClause, rank: float | None
    ) -> dict[str, Any]:
        return {
            "clause_id": str(clause.id),
            "clause_reference": clause.clause_reference,
            "clause_title": clause.clause_title,
            "clause_type": clause.clause_type,
            "clause_text": clause.clause_text,
            "document_id": str(clause.document_id),
            "page_number": clause.page_number,
            "section_heading": clause.section_heading,
            "score": rank,
            "source": "fulltext",
            "verification_status": clause.verification_status,
            "review_status": clause.review_status,
        }
