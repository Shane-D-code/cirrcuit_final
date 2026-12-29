"""Real-time event publishing over Redis Pub/Sub backed by transactional outbox."""

from __future__ import annotations

import json
import logging
import uuid
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import redis
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.outbox_event import OutboxEvent, OutboxEventStatus

logger = logging.getLogger("circuit.realtime")

_PENDING_EVENTS_KEY = "_pending_realtime_events"


def channel_for_organisation(organisation_id: UUID | str) -> str:
    return f"circuit:events:{organisation_id}"


def publish_to_redis(organisation_id: UUID | str, event_payload: dict[str, Any]) -> bool:
    """Publish a JSON event to the tenant-scoped Redis Pub/Sub channel."""
    settings = get_settings()
    try:
        client = redis.Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=1.5,
            socket_timeout=1.5,
        )
        client.publish(
            channel_for_organisation(organisation_id),
            json.dumps(event_payload, default=str),
        )
        client.close()
        return True
    except Exception as exc:  # noqa: BLE001 - best-effort live push; outbox retains durability
        logger.warning(
            "realtime_redis_publish_failed",
            extra={"error": str(exc), "organisation_id": str(organisation_id)},
        )
        return False


def emit_outbox_and_realtime(
    session: Session,
    *,
    organisation_id: UUID,
    event_type: str,
    aggregate_type: str,
    aggregate_id: UUID,
    payload: dict[str, Any] | None = None,
) -> OutboxEvent:
    """Persist an OutboxEvent safely (idempotent per aggregate+event) and queue live push."""
    now = datetime.now(UTC)
    full_payload = dict(payload or {})
    full_payload.setdefault("entity_id", str(aggregate_id))
    full_payload.setdefault("organisation_id", str(organisation_id))
    full_payload.setdefault("occurred_at", now.isoformat())

    existing = session.scalar(
        select(OutboxEvent).where(
            OutboxEvent.aggregate_type == aggregate_type,
            OutboxEvent.aggregate_id == aggregate_id,
            OutboxEvent.event_type == event_type,
            OutboxEvent.status.in_(
                (OutboxEventStatus.PENDING, OutboxEventStatus.PUBLISHED)
            ),
        )
    )
    if existing is not None:
        existing.event_payload = full_payload
        existing.status = OutboxEventStatus.PENDING
        existing.next_attempt_at = now
        existing.updated_at = now
        outbox_row = existing
    else:
        outbox_row = OutboxEvent(
            id=uuid.uuid4(),
            organisation_id=organisation_id,
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            event_type=event_type,
            event_payload=full_payload,
            status=OutboxEventStatus.PENDING,
            next_attempt_at=now,
        )
        session.add(outbox_row)

    message = {
        "event_id": str(outbox_row.id),
        "event_type": event_type,
        "event_version": "1.0",
        "tenant_id": str(organisation_id),
        "aggregate_type": aggregate_type,
        "aggregate_id": str(aggregate_id),
        "payload": full_payload,
        "occurred_at": now.isoformat(),
    }
    session.info.setdefault(_PENDING_EVENTS_KEY, []).append(
        (str(organisation_id), message)
    )
    return outbox_row


@event.listens_for(Session, "after_commit")
def _publish_after_commit(session: Session) -> None:
    pending = session.info.pop(_PENDING_EVENTS_KEY, None)
    if not pending:
        return
    for org_id, message in pending:
        publish_to_redis(org_id, message)


@event.listens_for(Session, "after_rollback")
def _discard_after_rollback(session: Session) -> None:
    session.info.pop(_PENDING_EVENTS_KEY, None)
