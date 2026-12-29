"""Repository for notification_templates (Module C)."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select

from app.models.notification_preference import NotificationTemplate


class NotificationTemplateRepository:
    def __init__(self, session) -> None:
        self._session = session

    def get_active(
        self, channel: str, notification_type: str
    ) -> NotificationTemplate | None:
        stmt = (
            select(NotificationTemplate)
            .where(
                NotificationTemplate.channel == channel,
                NotificationTemplate.notification_type == notification_type,
                NotificationTemplate.is_active == True,
            )
            .order_by(NotificationTemplate.version.desc())
        )
        return self._session.execute(stmt).scalar_one_or_none()

    def list_active(self) -> Sequence[NotificationTemplate]:
        stmt = (
            select(NotificationTemplate)
            .where(NotificationTemplate.is_active == True)
            .order_by(
                NotificationTemplate.channel, NotificationTemplate.notification_type
            )
        )
        return list(self._session.execute(stmt).scalars())

    def add(
        self,
        *,
        name: str,
        channel: str,
        notification_type: str,
        body: str,
        subject: str | None = None,
        variables: Sequence[str] | None = None,
        version: int = 1,
        created_by_user_id: UUID | None = None,
    ) -> NotificationTemplate:
        template = NotificationTemplate(
            name=name,
            channel=channel,
            notification_type=notification_type,
            subject=subject,
            body=body,
            variables=list(variables or []),
            version=version,
            created_by_user_id=created_by_user_id,
        )
        self._session.add(template)
        self._session.flush()
        return template
