"""Repository for policy extractions.

Organisation-scoped: organisation-owned extractions are visible only to their
owning organisation; global reference extractions (organisation_id is NULL)
are visible to every organisation.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.modules.policy.models.policy_extraction import PolicyExtraction


class PolicyExtractionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        extraction_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> PolicyExtraction | None:
        extraction = self._session.get(PolicyExtraction, extraction_id)
        if extraction is None:
            return None
        if not self._visible(extraction, organisation_id):
            return None
        return extraction

    def list(
        self,
        organisation_id: uuid.UUID | None,
        document_id: uuid.UUID | None = None,
        review_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyExtraction]:
        stmt = (
            select(PolicyExtraction)
            .options(joinedload(PolicyExtraction.document))
            .where(
                or_(
                    PolicyExtraction.organisation_id.is_(None),
                    PolicyExtraction.organisation_id == organisation_id,
                )
            )
        )
        if document_id is not None:
            stmt = stmt.where(PolicyExtraction.document_id == document_id)
        if review_status is not None:
            stmt = stmt.where(PolicyExtraction.review_status == review_status)
        stmt = (
            stmt.order_by(PolicyExtraction.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        document_id: uuid.UUID | None = None,
        review_status: str | None = None,
    ) -> int:
        stmt = select(func.count(PolicyExtraction.id)).where(
            or_(
                PolicyExtraction.organisation_id.is_(None),
                PolicyExtraction.organisation_id == organisation_id,
            )
        )
        if document_id is not None:
            stmt = stmt.where(PolicyExtraction.document_id == document_id)
        if review_status is not None:
            stmt = stmt.where(PolicyExtraction.review_status == review_status)
        return self._session.scalar(stmt) or 0

    def list_pending_review(
        self,
        organisation_id: uuid.UUID | None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyExtraction]:
        """Extractions awaiting human review (pending / completed / review_required)."""
        stmt = (
            select(PolicyExtraction)
            .options(joinedload(PolicyExtraction.document))
            .where(
                or_(
                    PolicyExtraction.organisation_id.is_(None),
                    PolicyExtraction.organisation_id == organisation_id,
                )
            )
            .where(
                PolicyExtraction.review_status.in_(
                    ("pending", "completed", "review_required")
                )
            )
            .order_by(PolicyExtraction.created_at.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def add(self, extraction: PolicyExtraction) -> PolicyExtraction:
        self._session.add(extraction)
        self._session.flush()
        return extraction

    def delete(self, extraction: PolicyExtraction) -> None:
        self._session.delete(extraction)
        self._session.flush()

    # ------------------------------------------------------------------ helpers

    @staticmethod
    def _visible(
        extraction: PolicyExtraction, organisation_id: uuid.UUID | None
    ) -> bool:
        if extraction.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return extraction.organisation_id == organisation_id
