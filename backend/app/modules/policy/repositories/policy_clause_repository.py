"""Repository for policy clauses.

Organisation-scoped: organisation-owned clauses are visible only to their
owning organisation; global reference clauses (organisation_id is NULL) are
visible to every organisation.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.modules.policy.models.policy_clause import PolicyClause


class PolicyClauseRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        clause_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> PolicyClause | None:
        clause = self._session.get(PolicyClause, clause_id)
        if clause is None:
            return None
        if not self._visible(clause, organisation_id):
            return None
        return clause

    def list(
        self,
        organisation_id: uuid.UUID | None,
        document_id: uuid.UUID | None = None,
        clause_type: str | None = None,
        review_status: str | None = None,
        verification_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyClause]:
        stmt = (
            select(PolicyClause)
            .options(joinedload(PolicyClause.document))
            .where(
                or_(
                    PolicyClause.organisation_id.is_(None),
                    PolicyClause.organisation_id == organisation_id,
                )
            )
        )
        if document_id is not None:
            stmt = stmt.where(PolicyClause.document_id == document_id)
        if clause_type is not None:
            stmt = stmt.where(PolicyClause.clause_type == clause_type)
        if review_status is not None:
            stmt = stmt.where(PolicyClause.review_status == review_status)
        if verification_status is not None:
            stmt = stmt.where(PolicyClause.verification_status == verification_status)
        stmt = (
            stmt.order_by(PolicyClause.clause_reference.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        document_id: uuid.UUID | None = None,
        clause_type: str | None = None,
        review_status: str | None = None,
        verification_status: str | None = None,
    ) -> int:
        stmt = select(func.count(PolicyClause.id)).where(
            or_(
                PolicyClause.organisation_id.is_(None),
                PolicyClause.organisation_id == organisation_id,
            )
        )
        if document_id is not None:
            stmt = stmt.where(PolicyClause.document_id == document_id)
        if clause_type is not None:
            stmt = stmt.where(PolicyClause.clause_type == clause_type)
        if review_status is not None:
            stmt = stmt.where(PolicyClause.review_status == review_status)
        if verification_status is not None:
            stmt = stmt.where(PolicyClause.verification_status == verification_status)
        return self._session.scalar(stmt) or 0

    def add(self, clause: PolicyClause) -> PolicyClause:
        self._session.add(clause)
        self._session.flush()
        return clause

    def delete(self, clause: PolicyClause) -> None:
        self._session.delete(clause)
        self._session.flush()

    # ------------------------------------------------------------------ helpers

    @staticmethod
    def _visible(clause: PolicyClause, organisation_id: uuid.UUID | None) -> bool:
        if clause.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return clause.organisation_id == organisation_id
