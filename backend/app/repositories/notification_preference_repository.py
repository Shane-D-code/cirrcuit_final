"""Repository for notification_preferences (Module C)."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select

from app.models.notification_preference import NotificationPreference


class NotificationPreferenceRepository:
    def __init__(self, session) -> None:
        self._session = session

    def get_for_user(self, user_id: UUID, channel: str, notification_type: str):
        stmt = select(NotificationPreference).where(
            NotificationPreference.user_id == user_id,
            NotificationPreference.channel == channel,
            NotificationPreference.notification_type == notification_type,
        )
        return self._session.execute(stmt).scalar_one_or_none()

    def set_for_user(
        self,
        *,
        user_id: UUID,
        channel: str,
        notification_type: str,
        enabled: bool,
    ) -> NotificationPreference:
        pref = self.get_for_user(user_id, channel, notification_type)
        now = self._now()
        if pref is None:
            pref = NotificationPreference(
                user_id=user_id,
                channel=channel,
                notification_type=notification_type,
                enabled=enabled,
            )
            self._session.add(pref)
        else:
            pref.enabled = enabled
            pref.updated_at = now
        self._session.flush()
        return pref

    def list_for_user(self, user_id: UUID) -> Sequence[NotificationPreference]:
        stmt = (
            select(NotificationPreference)
            .where(NotificationPreference.user_id == user_id)
            .order_by(
                NotificationPreference.channel, NotificationPreference.notification_type
            )
        )
        return list(self._session.execute(stmt).scalars())

    @staticmethod
    def _now():
        from datetime import UTC, datetime

        return datetime.now(UTC)
