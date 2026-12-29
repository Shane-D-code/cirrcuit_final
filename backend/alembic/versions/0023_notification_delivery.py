"""Add channel and recipient_user_id to notification_events (Module C).

Supports per-recipient, per-channel notification delivery with user-specific
subscriptions and email integration. All columns are additive and nullable so
existing in_app notifications continue to work.

Revision: 0023_notification_delivery
Down revision: 0022_security_hardening
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0023_notification_delivery"
down_revision: str | None = "0022_security_hardening"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("notification_events") as batch_op:
        batch_op.add_column(
            sa.Column(
                "channel",
                sa.String(length=32),
                nullable=False,
                server_default=sa.text("'in_app'"),
            )
        )
        batch_op.add_column(
            sa.Column("recipient_user_id", sa.UUID(as_uuid=True), nullable=True)
        )
        batch_op.create_index(
            "ix_notification_events_recipient",
            ["recipient_user_id"],
        )
        batch_op.create_index(
            "ix_notification_events_channel",
            ["channel"],
        )


def downgrade() -> None:
    with op.batch_alter_table("notification_events") as batch_op:
        batch_op.drop_index("ix_notification_events_channel")
        batch_op.drop_index("ix_notification_events_recipient")
        batch_op.drop_column("recipient_user_id")
        batch_op.drop_column("channel")
