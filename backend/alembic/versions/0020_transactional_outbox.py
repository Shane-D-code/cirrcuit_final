"""Add transactional outbox table (Module B).

Business record changes and corresponding outbox events are written in the same
database transaction. A separate poller publishes PENDING events to consumers
and tracks delivery status with retries and dead-letter handling.

Revision: 0020_transactional_outbox
Down revision: 0019_background_workers
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0020_transactional_outbox"
down_revision: str | None = "0019_background_workers"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OUTBOX_EVENT_STATUS_VALUES = ("PENDING", "PUBLISHED", "FAILED", "DEAD_LETTER")


def upgrade() -> None:
    op.create_table(
        "outbox_events",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("aggregate_type", sa.String(length=80), nullable=False),
        sa.Column("aggregate_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("event_type", sa.String(length=120), nullable=False),
        sa.Column(
            "event_payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "status",
            sa.Enum(
                *OUTBOX_EVENT_STATUS_VALUES,
                name="outbox_event_status",
                native_enum=False,
            ),
            nullable=False,
            server_default=sa.text("'PENDING'::varchar"),
        ),
        sa.Column(
            "attempts", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column(
            "max_attempts", sa.Integer(), nullable=False, server_default=sa.text("5")
        ),
        sa.Column(
            "next_attempt_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("organisation_id", sa.UUID(as_uuid=True), nullable=False),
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
            ["organisation_id"],
            ["organisations.id"],
            name="fk_outbox_events_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_outbox_events"),
        sa.CheckConstraint(
            "attempts >= 0", name="ck_outbox_events_attempts_non_negative"
        ),
        sa.CheckConstraint(
            "max_attempts > 0", name="ck_outbox_events_max_attempts_positive"
        ),
        sa.CheckConstraint(
            "status IN ('PENDING','PUBLISHED','FAILED','DEAD_LETTER')",
            name="ck_outbox_events_status_valid",
        ),
    )
    op.create_index(
        "ix_outbox_events_organisation_id", "outbox_events", ["organisation_id"]
    )
    op.create_index("ix_outbox_events_status", "outbox_events", ["status"])
    op.create_index(
        "ix_outbox_events_next_attempt", "outbox_events", ["next_attempt_at"]
    )
    op.create_index(
        "ix_outbox_events_org_status",
        "outbox_events",
        ["organisation_id", "status"],
    )
    op.create_index(
        "ix_outbox_events_pending_due",
        "outbox_events",
        ["status", "next_attempt_at"],
        postgresql_where=sa.text("status = 'PENDING'"),
    )
    op.create_index(
        "ux_outbox_events_aggregate_event",
        "outbox_events",
        ["aggregate_type", "aggregate_id", "event_type"],
        postgresql_where=sa.text("status IN ('PENDING','PUBLISHED')"),
    )


def downgrade() -> None:
    op.drop_index("ux_outbox_events_aggregate_event", table_name="outbox_events")
    op.drop_index("ix_outbox_events_pending_due", table_name="outbox_events")
    op.drop_index("ix_outbox_events_org_status", table_name="outbox_events")
    op.drop_index("ix_outbox_events_next_attempt", table_name="outbox_events")
    op.drop_index("ix_outbox_events_status", table_name="outbox_events")
    op.drop_index("ix_outbox_events_organisation_id", table_name="outbox_events")
    op.drop_table("outbox_events")
