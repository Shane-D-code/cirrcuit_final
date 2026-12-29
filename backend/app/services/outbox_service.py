"""Transactional outbox service (Module B).

Business record changes and their corresponding outbox events are written in
the same database transaction. A poller publishes PENDING events to consumers
and tracks delivery status with retries and dead-letter handling.

Consumers are idempotent: they deduplicate by outbox event id so replaying a
published event never causes duplicate side effects.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy import text

from app.core.config import get_settings
from app.db.tenant import clear_tenant_context, set_tenant_context
from app.models.outbox_event import OutboxEvent
from app.repositories.outbox_event_repository import OutboxEventRepository


class EventPublisher(Protocol):
    """Publishes a single outbox event to consumers. Implementations must be
    idempotent with respect to the event id (re-delivery is possible)."""

    def publish(self, event: OutboxEvent) -> None:  # pragma: no cover - interface
        ...


class LoggingEventPublisher:
    """Dev/stub publisher that logs events instead of delivering them.

    Safe for local development and tests. Production should wire a real
    transport (Redis streams, webhook, message bus) here.
    """

    def __init__(self, logger_name: str = "circuit.outbox") -> None:
        import logging

        self._logger = logging.getLogger(logger_name)

    def publish(self, event: OutboxEvent) -> None:
        from app.core.realtime import publish_to_redis

        self._logger.info(
            "outbox_event_published",
            extra={
                "event": "outbox_event_published",
                "outbox_event_id": str(event.id),
                "aggregate_type": event.aggregate_type,
                "aggregate_id": str(event.aggregate_id),
                "event_type": event.event_type,
                "organisation_id": str(event.organisation_id),
            },
        )
        publish_to_redis(
            event.organisation_id,
            {
                "event_id": str(event.id),
                "event_type": event.event_type,
                "event_version": "1.0",
                "tenant_id": str(event.organisation_id),
                "aggregate_type": event.aggregate_type,
                "aggregate_id": str(event.aggregate_id),
                "payload": event.event_payload,
                "occurred_at": (
                    event.updated_at.isoformat() if event.updated_at else None
                ),
            },
        )


class OutboxService:
    def __init__(self, session, publisher: EventPublisher | None = None) -> None:
        self._session = session
        self._events = OutboxEventRepository(session)
        self._publisher = publisher or LoggingEventPublisher()

    # -- publish (called within the caller's transaction) --------------------

    def publish(
        self,
        *,
        event_type: str,
        aggregate_type: str,
        aggregate_id: UUID,
        event_payload: dict[str, Any],
        organisation_id: UUID,
    ) -> OutboxEvent:
        """Write an outbox event in the current transaction.

        Callers invoke this alongside their business mutation before commit so
        the state change and the event are atomic. Returns the persisted event.
        """
        return self._events.add(
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            event_type=event_type,
            event_payload=event_payload,
            organisation_id=organisation_id,
        )

    # -- poller (runs in a separate worker/process) -------------------------

    def process_due(self, *, limit: int = 100) -> int:
        """Publish all due PENDING events. Returns the number published."""
        published = 0
        due_rows = self._session.execute(
            text(
                "SELECT id, organisation_id FROM circuit_outbox_list_due_events(:limit)"
            ),
            {"limit": limit},
        ).fetchall()
        for row in due_rows:
            set_tenant_context(self._session, row.organisation_id)
            event = self._events.get_by_id(row.id)
            if event is None:
                continue
            event_id = event.id
            attempts = event.attempts
            try:
                self._publisher.publish(event)
                self._events.mark_published(event_id)
                published += 1
            except Exception:  # noqa: BLE001 - publisher failures are recorded for retry/dead-letter
                now = datetime.now(UTC)
                settings = get_settings()
                backoff = min(
                    settings.outbox_base_backoff_seconds * (2**attempts),
                    86400.0,
                )
                next_attempt = now + timedelta(seconds=backoff)
                self._events.record_failed_attempt(
                    event_id,
                    error_message="publisher raised",
                    next_attempt_at=next_attempt,
                )
        clear_tenant_context(self._session)
        self._session.flush()
        return published

    def list_for_organisation(
        self,
        organisation_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        event_type: str | None = None,
    ):
        return self._events.list_for_organisation(
            organisation_id,
            page=page,
            page_size=page_size,
            status=status,
            event_type=event_type,
        )
