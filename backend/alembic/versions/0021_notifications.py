"""Add notification preferences and templates (Module C).

- notification_preferences: per-user, per-channel opt-in/out for notification
  types (user-specific subscriptions).
- notification_templates: versioned templates for in-app and email delivery.

Revision: 0021_notifications
Down revision: 0020_transactional_outbox
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0021_notifications"
down_revision: str | None = "0020_transactional_outbox"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_CHANNEL_VALUES = ("in_app", "email")


def upgrade() -> None:
    op.create_table(
        "notification_preferences",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "channel",
            sa.Enum(
                *NOTIFICATION_CHANNEL_VALUES,
                name="notification_channel",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("notification_type", sa.String(length=80), nullable=False),
        sa.Column(
            "enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_notification_preferences_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_notification_preferences"),
        sa.CheckConstraint(
            "channel IN ('in_app','email')",
            name="ck_notification_preferences_channel_valid",
        ),
    )
    op.create_index(
        "ix_notification_preferences_user_id",
        "notification_preferences",
        ["user_id"],
    )
    op.create_index(
        "ux_notification_preferences_user_channel_type",
        "notification_preferences",
        ["user_id", "channel", "notification_type"],
        unique=True,
    )

    op.create_table(
        "notification_templates",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column(
            "channel",
            sa.Enum(
                *NOTIFICATION_CHANNEL_VALUES,
                name="notification_template_channel",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("notification_type", sa.String(length=80), nullable=False),
        sa.Column("subject", sa.String(length=255), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column(
            "variables",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column("created_by_user_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name="fk_notification_templates_created_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "channel IN ('in_app','email')",
            name="ck_notification_templates_channel_valid",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_notification_templates"),
        sa.UniqueConstraint(
            "name", "version", name="uq_notification_templates_name_version"
        ),
    )
    op.create_index(
        "ix_notification_templates_channel_type",
        "notification_templates",
        ["channel", "notification_type"],
    )
    op.create_index(
        "ix_notification_templates_active",
        "notification_templates",
        ["is_active"],
        postgresql_where=sa.text("is_active = true"),
    )


def downgrade() -> None:
    op.drop_index(
        "ix_notification_templates_active", table_name="notification_templates"
    )
    op.drop_index(
        "ix_notification_templates_channel_type", table_name="notification_templates"
    )
    op.drop_table("notification_templates")
    op.drop_index(
        "ux_notification_preferences_user_channel_type",
        table_name="notification_preferences",
    )
    op.drop_index(
        "ix_notification_preferences_user_id", table_name="notification_preferences"
    )
    op.drop_table("notification_preferences")
