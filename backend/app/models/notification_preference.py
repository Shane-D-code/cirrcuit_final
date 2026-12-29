"""Notification preference and template models (Module C).

- NotificationPreference: per-user, per-channel opt-in/out (user-specific subscriptions).
- NotificationTemplate: versioned message templates for in-app and email delivery.
"""

from __future__ import annotations

from enum import StrEnum
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class NotificationChannel(StrEnum):
    IN_APP = "in_app"
    EMAIL = "email"


class NotificationPreference(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """User-specific subscription: whether a user wants a channel+type."""

    __tablename__ = "notification_preferences"
    __table_args__ = (
        CheckConstraint(
            "channel IN ('in_app','email')",
            name="ck_notification_preferences_channel_valid",
        ),
        Index("ix_notification_preferences_user_id", "user_id"),
        UniqueConstraint(
            "user_id",
            "channel",
            "notification_type",
            name="ux_notification_preferences_user_channel_type",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    channel: Mapped[str] = mapped_column(
        Enum(
            NotificationChannel,
            name="notification_channel",
            native_enum=False,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    notification_type: Mapped[str] = mapped_column(String(80), nullable=False)
    enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true"), default=True
    )


class NotificationTemplate(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Versioned template for rendering notification bodies."""

    __tablename__ = "notification_templates"
    __table_args__ = (
        CheckConstraint(
            "channel IN ('in_app','email')",
            name="ck_notification_templates_channel_valid",
        ),
        Index("ix_notification_templates_channel_type", "channel", "notification_type"),
        Index(
            "ix_notification_templates_active",
            "is_active",
            postgresql_where=text("is_active = true"),
        ),
        UniqueConstraint(
            "name",
            "version",
            name="uq_notification_templates_name_version",
        ),
    )

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    channel: Mapped[str] = mapped_column(
        Enum(
            NotificationChannel,
            name="notification_template_channel",
            native_enum=False,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    notification_type: Mapped[str] = mapped_column(String(80), nullable=False)
    subject: Mapped[str | None] = mapped_column(String(255), nullable=True)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    variables: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb"), default=list
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1"), default=1
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true"), default=True
    )
    created_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
