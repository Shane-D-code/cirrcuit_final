"""Repository for retrieval queries."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.policy.models.retrieval_query import RetrievalQuery


class RetrievalQueryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, query: RetrievalQuery) -> RetrievalQuery:
        self._session.add(query)
        self._session.flush()
        return query

    def list(
        self,
        organisation_id: uuid.UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[RetrievalQuery]:
        stmt = (
            select(RetrievalQuery)
            .where(RetrievalQuery.organisation_id == organisation_id)
            .order_by(RetrievalQuery.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(self, organisation_id: uuid.UUID) -> int:
        stmt = select(func.count(RetrievalQuery.id)).where(
            RetrievalQuery.organisation_id == organisation_id
        )
        return self._session.scalar(stmt) or 0
