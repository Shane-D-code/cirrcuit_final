"""Repository for policy obligations.

Organisation-scoped: organisation-owned obligations are visible only to their
owning organisation; global reference obligations (organisation_id is NULL)
are visible to every organisation.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.modules.policy.models.policy_obligation import PolicyObligation


class PolicyObligationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        obligation_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> PolicyObligation | None:
        obligation = self._session.get(PolicyObligation, obligation_id)
        if obligation is None:
            return None
        if not self._visible(obligation, organisation_id):
            return None
        return obligation

    def get_by_obligation_id(
        self,
        obligation_id: str,
        organisation_id: uuid.UUID | None,
    ) -> PolicyObligation | None:
        stmt = select(PolicyObligation).where(
            PolicyObligation.obligation_id == obligation_id
        )
        result = self._session.scalars(stmt).first()
        if result is None:
            return None
        if not self._visible(result, organisation_id):
            return None
        return result

    def list(
        self,
        organisation_id: uuid.UUID | None,
        document_id: uuid.UUID | None = None,
        clause_id: uuid.UUID | None = None,
        obligation_category: str | None = None,
        approval_state: str | None = None,
        approval_states: list[str] | None = None,
        verification_state: str | None = None,
        material_category_id: uuid.UUID | None = None,
        industrial_activity_id: uuid.UUID | None = None,
        jurisdiction_id: uuid.UUID | None = None,
        is_active: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyObligation]:
        stmt = (
            select(PolicyObligation)
            .options(
                joinedload(PolicyObligation.source_clause),
                joinedload(PolicyObligation.source_document),
                joinedload(PolicyObligation.material_category),
                joinedload(PolicyObligation.industrial_activity),
                joinedload(PolicyObligation.geographic_jurisdiction),
            )
            .where(
                or_(
                    PolicyObligation.organisation_id.is_(None),
                    PolicyObligation.organisation_id == organisation_id,
                )
            )
        )
        if document_id is not None:
            stmt = stmt.where(PolicyObligation.source_document_id == document_id)
        if clause_id is not None:
            stmt = stmt.where(PolicyObligation.source_clause_id == clause_id)
        if obligation_category is not None:
            stmt = stmt.where(
                PolicyObligation.obligation_category == obligation_category
            )
        if approval_states is not None:
            stmt = stmt.where(PolicyObligation.approval_state.in_(approval_states))
        elif approval_state is not None:
            stmt = stmt.where(PolicyObligation.approval_state == approval_state)
        if verification_state is not None:
            stmt = stmt.where(PolicyObligation.verification_state == verification_state)
        if material_category_id is not None:
            stmt = stmt.where(
                PolicyObligation.material_category_id == material_category_id
            )
        if industrial_activity_id is not None:
            stmt = stmt.where(
                PolicyObligation.industrial_activity_id == industrial_activity_id
            )
        if jurisdiction_id is not None:
            stmt = stmt.where(
                PolicyObligation.geographic_jurisdiction_id == jurisdiction_id
            )
        if is_active is not None:
            stmt = stmt.where(
                PolicyObligation.approval_state == ("ACTIVE" if is_active else "DRAFT")
            )
        stmt = (
            stmt.order_by(PolicyObligation.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(PolicyObligation.id)).where(
            or_(
                PolicyObligation.organisation_id.is_(None),
                PolicyObligation.organisation_id == organisation_id,
            )
        )
        for column, value in filters.items():
            if hasattr(PolicyObligation, column) and value is not None:
                stmt = stmt.where(getattr(PolicyObligation, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, obligation: PolicyObligation) -> PolicyObligation:
        self._session.add(obligation)
        self._session.flush()
        return obligation

    def delete(self, obligation: PolicyObligation) -> None:
        self._session.delete(obligation)
        self._session.flush()

    @staticmethod
    def _visible(
        obligation: PolicyObligation, organisation_id: uuid.UUID | None
    ) -> bool:
        if obligation.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return obligation.organisation_id == organisation_id
