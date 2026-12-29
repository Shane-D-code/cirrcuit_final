"""Repository for policy documents.

Organisation-scoped: organisation-owned documents are visible only to their
owning organisation; global reference documents (organisation_id is NULL)
are visible to every organisation.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy import Date, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.modules.policy.models.policy_document import PolicyDocument


class PolicyDocumentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        document_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> PolicyDocument | None:
        document = self._session.get(PolicyDocument, document_id)
        if document is None:
            return None
        if not self._visible(document, organisation_id):
            return None
        return document

    def get_by_document_id(
        self,
        document_id: str,
        organisation_id: uuid.UUID | None,
    ) -> PolicyDocument | None:
        stmt = select(PolicyDocument).where(PolicyDocument.document_id == document_id)
        row = self._session.scalars(stmt.limit(1)).first()
        if row is None:
            return None
        if not self._visible(row, organisation_id):
            return None
        return row

    def list(
        self,
        organisation_id: uuid.UUID | None,
        search: str | None = None,
        document_type: str | None = None,
        jurisdiction: str | None = None,
        verification_status: str | None = None,
        review_status: str | None = None,
        issuing_authority_id: uuid.UUID | None = None,
        effective_from: date | None = None,
        effective_to: date | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyDocument]:
        stmt = (
            select(PolicyDocument)
            .options(joinedload(PolicyDocument.issuing_authority))
            .where(
                or_(
                    PolicyDocument.organisation_id.is_(None),
                    PolicyDocument.organisation_id == organisation_id,
                )
            )
        )
        stmt = self._apply_filters(
            stmt,
            search=search,
            document_type=document_type,
            jurisdiction=jurisdiction,
            verification_status=verification_status,
            review_status=review_status,
            issuing_authority_id=issuing_authority_id,
            effective_from=effective_from,
            effective_to=effective_to,
        )
        stmt = (
            stmt.order_by(PolicyDocument.document_id.asc()).offset(offset).limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        search: str | None = None,
        document_type: str | None = None,
        jurisdiction: str | None = None,
        verification_status: str | None = None,
        review_status: str | None = None,
        issuing_authority_id: uuid.UUID | None = None,
        effective_from: date | None = None,
        effective_to: date | None = None,
    ) -> int:
        stmt = select(func.count(PolicyDocument.id)).where(
            or_(
                PolicyDocument.organisation_id.is_(None),
                PolicyDocument.organisation_id == organisation_id,
            )
        )
        stmt = self._apply_filters(
            stmt,
            search=search,
            document_type=document_type,
            jurisdiction=jurisdiction,
            verification_status=verification_status,
            review_status=review_status,
            issuing_authority_id=issuing_authority_id,
            effective_from=effective_from,
            effective_to=effective_to,
        )
        return self._session.scalar(stmt) or 0

    def add(self, document: PolicyDocument) -> PolicyDocument:
        self._session.add(document)
        self._session.flush()
        return document

    def delete(self, document: PolicyDocument) -> None:
        self._session.delete(document)
        self._session.flush()

    # ------------------------------------------------------------------ helpers

    @staticmethod
    def _visible(document: PolicyDocument, organisation_id: uuid.UUID | None) -> bool:
        if document.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return document.organisation_id == organisation_id

    @staticmethod
    def _apply_filters(
        stmt: Any,
        *,
        search: str | None,
        document_type: str | None,
        jurisdiction: str | None,
        verification_status: str | None,
        review_status: str | None,
        issuing_authority_id: uuid.UUID | None,
        effective_from: date | None,
        effective_to: date | None,
    ) -> Any:
        if search and search.strip():
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                PolicyDocument.document_id.ilike(pattern)
                | PolicyDocument.title.ilike(pattern)
            )
        if document_type is not None:
            stmt = stmt.where(PolicyDocument.document_type == document_type)
        if jurisdiction is not None:
            stmt = stmt.where(PolicyDocument.jurisdiction == jurisdiction)
        if verification_status is not None:
            stmt = stmt.where(PolicyDocument.verification_status == verification_status)
        if review_status is not None:
            stmt = stmt.where(PolicyDocument.review_status == review_status)
        if issuing_authority_id is not None:
            stmt = stmt.where(
                PolicyDocument.issuing_authority_id == issuing_authority_id
            )
        if effective_from is not None:
            stmt = stmt.where(
                PolicyDocument.effective_date.cast(Date) >= effective_from
            )
        if effective_to is not None:
            stmt = stmt.where(PolicyDocument.effective_date.cast(Date) <= effective_to)
        return stmt
