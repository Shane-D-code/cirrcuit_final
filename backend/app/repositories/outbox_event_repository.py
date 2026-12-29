"""Repository for outbox_events (Module B — Transactional Outbox).

Outbox events are written in the same transaction as the business record they
describe. This repository only adds and lists; status transitions are owned by
the outbox service so delivery semantics stay in one place.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.outbox_event import OutboxEvent, OutboxEventStatus


class OutboxEventRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(
        self,
        *,
        aggregate_type: str,
        aggregate_id: UUID,
        event_type: str,
        event_payload: dict[str, Any],
        organisation_id: UUID,
        max_attempts: int | None = None,
    ) -> OutboxEvent:
        from app.core.config import get_settings as _gs

        settings = _gs()
        event = OutboxEvent(
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            event_type=event_type,
            event_payload=event_payload,
            status=OutboxEventStatus.PENDING,
            attempts=0,
            max_attempts=max_attempts
            if max_attempts is not None
            else settings.outbox_max_attempts,
            next_attempt_at=datetime.now(UTC),
            organisation_id=organisation_id,
        )
        self._session.add(event)
        self._session.flush()
        return event

    def get_by_id(self, event_id: UUID) -> OutboxEvent | None:
        return self._session.get(OutboxEvent, event_id)

    def get_for_update(self, event_id: UUID) -> OutboxEvent | None:
        stmt = (
            select(OutboxEvent)
            .where(OutboxEvent.id == event_id)
            .with_for_update(of=OutboxEvent, skip_locked=False)
        )
        return self._session.execute(stmt).scalar_one_or_none()

    def list_due_pending(
        self,
        *,
        organisation_id: UUID | None = None,
        limit: int = 100,
    ) -> list[OutboxEvent]:
        """PENDING events whose next_attempt_at has passed, oldest first."""
        stmt = select(OutboxEvent).where(
            OutboxEvent.status.in_(
                (OutboxEventStatus.PENDING, OutboxEventStatus.FAILED)
            ),
            OutboxEvent.next_attempt_at <= datetime.now(UTC),
        )
        if organisation_id is not None:
            stmt = stmt.where(OutboxEvent.organisation_id == organisation_id)
        stmt = stmt.order_by(OutboxEvent.next_attempt_at.asc()).limit(limit)
        return list(self._session.execute(stmt).scalars())

    def list_for_organisation(
        self,
        organisation_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        event_type: str | None = None,
    ) -> tuple[list[OutboxEvent], int]:
        base = select(OutboxEvent).where(OutboxEvent.organisation_id == organisation_id)
        count_base = (
            select(func.count())
            .select_from(OutboxEvent)
            .where(OutboxEvent.organisation_id == organisation_id)
        )
        if status is not None:
            base = base.where(OutboxEvent.status == status)
            count_base = count_base.where(OutboxEvent.status == status)
        if event_type is not None:
            base = base.where(OutboxEvent.event_type == event_type)
            count_base = count_base.where(OutboxEvent.event_type == event_type)

        total = self._session.execute(count_base).scalar_one()
        base = base.order_by(OutboxEvent.created_at.desc())
        offset = (page - 1) * page_size
        base = base.offset(offset).limit(page_size)
        events = list(self._session.execute(base).scalars())
        return events, int(total)

    # -- status transitions --------------------------------------------------

    def mark_published(self, event_id: UUID) -> OutboxEvent | None:
        event = self.get_for_update(event_id)
        if event is None:
            return None
        event.status = OutboxEventStatus.PUBLISHED
        event.published_at = datetime.now(UTC)
        self._session.flush()
        return event

    def record_failed_attempt(
        self,
        event_id: UUID,
        *,
        error_message: str,
        next_attempt_at: datetime,
    ) -> OutboxEvent | None:
        """Increment attempts and schedule the next retry (or dead-letter)."""
        event = self.get_for_update(event_id)
        if event is None:
            return None
        event.attempts += 1
        event.error_message = error_message
        event.next_attempt_at = next_attempt_at
        if event.attempts >= event.max_attempts:
            event.status = OutboxEventStatus.DEAD_LETTER
        else:
            event.status = OutboxEventStatus.FAILED
        self._session.flush()
        return event

    def reset_for_retry(
        self, event_id: UUID, *, next_attempt_at: datetime
    ) -> OutboxEvent | None:
        """Return a FAILED event to PENDING for the next retry."""
        event = self.get_for_update(event_id)
        if event is None or event.status != OutboxEventStatus.FAILED:
            self._session.rollback()
            return None
        event.status = OutboxEventStatus.PENDING
        event.next_attempt_at = next_attempt_at
        event.error_message = None
        self._session.flush()
        return event
