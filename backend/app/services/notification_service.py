"""Durable notification service (Module C — Notification Infrastructure).

Notification events are persisted as durable records before delivery is
attempted. Delivery is retry-safe and channel-pluggable (in_app + email).
Core business transactions never depend on successful email delivery:
events are written in the same transaction as the state change (via the
transactional outbox), and delivery is retried by a background worker.

User-specific subscriptions (notification preferences) gate delivery per
(user, channel, type).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.models.quotations import (
    NotificationDelivery,
    NotificationEvent,
    NotificationStatus,
)
from app.repositories.notification_preference_repository import (
    NotificationPreferenceRepository,
)
from app.repositories.notification_template_repository import (
    NotificationTemplateRepository,
)
from app.repositories.quotation_repository import NotificationRepository
from app.services.email_provider import EmailMessage, get_email_provider

settings = get_settings()


class NotificationService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._notifications = NotificationRepository(session)
        self._deliveries = NotificationRepository(
            session
        )  # deliveries share repo pattern
        self._preferences = NotificationPreferenceRepository(session)
        self._templates = NotificationTemplateRepository(session)
        self._email_provider = get_email_provider()

    # -- publish -------------------------------------------------------------

    def publish_event(
        self,
        *,
        organisation_id: UUID,
        actor_user_id: UUID | None,
        actor_organisation_id: UUID,
        type: str,
        entity_type: str,
        entity_id: UUID | None = None,
        payload: dict[str, Any] | None = None,
        channels: tuple[str, ...] = ("in_app",),
        recipient_user_ids: tuple[UUID, ...] = (),
    ) -> list[NotificationEvent]:
        """Record durable notification events for one or more recipient users.

        Each recipient/channel combination becomes a separate event so delivery
        can be tracked and retried independently. Events are created PENDING and
        delivery is attempted by :meth:`deliver_pending_events` (background
        worker), never inline in the caller's transaction.
        """
        events: list[NotificationEvent] = []
        now = datetime.now(UTC)
        for user_id in recipient_user_ids or (UUID(int=0),):
            for channel in channels:
                if not self._is_enabled(user_id, channel, type):
                    continue
                event = NotificationEvent(
                    organisation_id=organisation_id,
                    actor_user_id=actor_user_id,
                    actor_organisation_id=actor_organisation_id,
                    type=type,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    payload=payload or {},
                    status=NotificationStatus.PENDING.value,
                    channel=channel,
                    recipient_user_id=user_id,
                    max_attempts=settings.notification_max_attempts,
                    created_at=now,
                    updated_at=now,
                )
                self._notifications.add(event)
                events.append(event)
        self._session.flush()
        return events

    # -- preferences (user-specific subscriptions) --------------------------

    def _is_enabled(self, user_id: UUID, channel: str, type: str) -> bool:
        pref = self._preferences.get_for_user(user_id, channel, type)
        # Default to enabled when no explicit preference exists.
        return pref is None or pref.enabled

    def set_preference(
        self,
        *,
        user_id: UUID,
        channel: str,
        notification_type: str,
        enabled: bool,
    ) -> None:
        self._preferences.set_for_user(
            user_id=user_id,
            channel=channel,
            notification_type=notification_type,
            enabled=enabled,
        )

    def list_preferences(self, user_id: UUID):
        return self._preferences.list_for_user(user_id)

    # -- templates -----------------------------------------------------------

    def render_template(
        self,
        *,
        channel: str,
        notification_type: str,
        variables: dict[str, Any],
    ) -> tuple[str | None, str]:
        """Return (subject, body) for the active template, with variables substituted."""
        template = self._templates.get_active(channel, notification_type)
        subject = template.subject if template else None
        body = template.body if template else f"No template for {notification_type}"
        if template:
            for key, value in variables.items():
                body = body.replace("{" + key + "}", str(value))
                if subject:
                    subject = subject.replace("{" + key + "}", str(value))
        return subject, body

    # -- delivery (retry-safe) ----------------------------------------------

    def deliver_pending_events(self, *, limit: int = 100) -> int:
        """Retry all pending, not-yet-exhausted events. Returns count delivered."""
        now = datetime.now(UTC)
        delivered = 0
        for event in self._notifications.list_pending(limit=limit):
            attempt_no = (event.attempts or 0) + 1
            try:
                self._deliver(event, attempt_no=attempt_no)
                delivered += 1
            except SQLAlchemyError:
                self._notifications.mark_failed(event, now, "delivery attempt failed")
        self._session.flush()
        return delivered

    def _deliver(
        self,
        event: NotificationEvent,
        *,
        attempt_no: int,
    ) -> None:
        channel = getattr(event, "channel", "in_app") or "in_app"
        if channel == "email":
            self._deliver_email(event, attempt_no=attempt_no)
        else:
            self._deliver_in_app(event, attempt_no=attempt_no)

    def _deliver_in_app(
        self,
        event: NotificationEvent,
        *,
        attempt_no: int,
    ) -> None:

        delivery = NotificationDelivery(
            notification_event_id=event.id,
            organisation_id=event.organisation_id,
            channel="in_app",
            attempt_no=attempt_no,
            status="sent",
        )
        self._session.add(delivery)
        self._session.flush()
        event.status = NotificationStatus.SENT.value
        event.sent_at = datetime.now(UTC)
        event.attempts = attempt_no
        self._session.add(event)

    def _deliver_email(
        self,
        event: NotificationEvent,
        *,
        attempt_no: int,
    ) -> None:

        recipient = getattr(event, "recipient_user_id", None)
        to_email = self._user_email(recipient) if recipient else None
        if not to_email:
            raise ValueError("no email address for recipient")

        subject, body = self.render_template(
            channel="email",
            notification_type=event.type,
            variables=event.payload or {},
        )
        message = EmailMessage(to=to_email, subject=subject or event.type, body=body)
        message_id = self._email_provider.send(message)

        delivery = NotificationDelivery(
            notification_event_id=event.id,
            organisation_id=event.organisation_id,
            channel="email",
            attempt_no=attempt_no,
            status="sent",
            provider_message_id=message_id,
        )
        self._session.add(delivery)
        self._session.flush()
        event.status = NotificationStatus.SENT.value
        event.sent_at = datetime.now(UTC)
        event.attempts = attempt_no
        self._session.add(event)

    def _user_email(self, user_id: UUID) -> str | None:
        from app.models.user import User

        user = self._session.get(User, user_id)
        return user.email if user else None

    # -- queries -------------------------------------------------------------

    def list_for_organisation(
        self,
        organisation_id: UUID,
        *,
        type: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ):
        return self._notifications.list_for_organisation(
            organisation_id, type=type, page=page, page_size=page_size
        )

    def get_by_id(self, event_id: UUID):
        event = self._notifications.get_by_id(event_id)
        if event is None:
            raise NotFoundError("notification_not_found", "Notification not found.")
        return event
