"""Repository for policy change events."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.policy.models.policy_change_event import PolicyChangeEvent


class PolicyChangeEventRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        event_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> PolicyChangeEvent | None:
        event = self._session.get(PolicyChangeEvent, event_id)
        if event is None:
            return None
        if not self._visible(event, organisation_id):
            return None
        return event

    def list(
        self,
        organisation_id: uuid.UUID | None,
        change_type: str | None = None,
        impact_classification: str | None = None,
        review_status: str | None = None,
        ai_suggested: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyChangeEvent]:
        stmt = select(PolicyChangeEvent).where(
            or_(
                PolicyChangeEvent.organisation_id.is_(None),
                PolicyChangeEvent.organisation_id == organisation_id,
            )
        )
        if change_type is not None:
            stmt = stmt.where(PolicyChangeEvent.change_type == change_type)
        if impact_classification is not None:
            stmt = stmt.where(
                PolicyChangeEvent.impact_classification == impact_classification
            )
        if review_status is not None:
            stmt = stmt.where(PolicyChangeEvent.review_status == review_status)
        if ai_suggested is not None:
            stmt = stmt.where(PolicyChangeEvent.ai_suggested == ai_suggested)
        stmt = (
            stmt.order_by(PolicyChangeEvent.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(PolicyChangeEvent.id)).where(
            or_(
                PolicyChangeEvent.organisation_id.is_(None),
                PolicyChangeEvent.organisation_id == organisation_id,
            )
        )
        for column, value in filters.items():
            if hasattr(PolicyChangeEvent, column) and value is not None:
                stmt = stmt.where(getattr(PolicyChangeEvent, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, event: PolicyChangeEvent) -> PolicyChangeEvent:
        self._session.add(event)
        self._session.flush()
        return event

    def delete(self, event: PolicyChangeEvent) -> None:
        self._session.delete(event)
        self._session.flush()

    @staticmethod
    def _visible(event: PolicyChangeEvent, organisation_id: uuid.UUID | None) -> bool:
        if event.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return event.organisation_id == organisation_id
