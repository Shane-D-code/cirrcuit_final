import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.models.audit_event import AuditEvent
from app.repositories.audit_event_repository import AuditEventRepository
from app.schemas.audit import AuditEventRead


def record_audit_event(
    session: Session,
    *,
    organisation_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditEvent:
    event = AuditEvent(
        organisation_id=organisation_id,
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        event_metadata=metadata or {},
    )
    return AuditEventRepository(session).add(event)


def to_audit_event_read(event: AuditEvent) -> AuditEventRead:
    return AuditEventRead(
        id=event.id,
        organisation_id=event.organisation_id,
        actor_user_id=event.actor_user_id,
        action=event.action,
        entity_type=event.entity_type,
        entity_id=event.entity_id,
        metadata=event.event_metadata,
        created_at=event.created_at,
    )


class AuditService:
    def __init__(self, session: Session) -> None:
        self._repository = AuditEventRepository(session)

    def list_recent(
        self, organisation_id: uuid.UUID, limit: int = 20
    ) -> list[AuditEventRead]:
        events = self._repository.list_for_organisation(organisation_id, limit)
        return [to_audit_event_read(event) for event in events]
