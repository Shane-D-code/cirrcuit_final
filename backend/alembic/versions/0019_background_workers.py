"""Add durable queued_jobs table for background workers (Module A).

PostgreSQL is the source of truth for business job state. Redis is used only
as a dispatch queue of job ids (see app/core/queue.py). This table stores the
durable state, retry history, cancellation and timeout information so that any
worker instance can pick up, process and complete a job.

Revision: 0019_background_workers
Down revision: 0018_fulfilment_logistics
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0019_background_workers"
down_revision: str | None = "0018_fulfilment_logistics"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

QUEUED_JOB_STATUS_VALUES = (
    "PENDING",
    "CLAIMED",
    "RUNNING",
    "COMPLETED",
    "FAILED",
    "CANCELLED",
    "DEAD_LETTER",
)


def upgrade() -> None:
    op.create_table(
        "queued_jobs",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("queue_name", sa.String(length=64), nullable=False),
        sa.Column("job_type", sa.String(length=64), nullable=False),
        sa.Column(
            "payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "status",
            sa.Enum(
                *QUEUED_JOB_STATUS_VALUES,
                name="queued_job_status",
                native_enum=False,
            ),
            nullable=False,
            server_default=sa.text("'PENDING'::varchar"),
        ),
        sa.Column(
            "attempt_count", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column(
            "max_attempts", sa.Integer(), nullable=False, server_default=sa.text("3")
        ),
        sa.Column(
            "next_run_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_code", sa.String(length=80), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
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
            name="fk_queued_jobs_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_queued_jobs"),
        sa.CheckConstraint(
            "attempt_count >= 0", name="ck_queued_jobs_attempt_count_non_negative"
        ),
        sa.CheckConstraint(
            "max_attempts > 0", name="ck_queued_jobs_max_attempts_positive"
        ),
        sa.CheckConstraint(
            "status IN ('PENDING','CLAIMED','RUNNING','COMPLETED','FAILED','CANCELLED','DEAD_LETTER')",
            name="ck_queued_jobs_status_valid",
        ),
    )
    op.create_index(
        "ix_queued_jobs_organisation_id", "queued_jobs", ["organisation_id"]
    )
    op.create_index(
        "ix_queued_jobs_queue_status", "queued_jobs", ["queue_name", "status"]
    )
    op.create_index("ix_queued_jobs_next_run_at", "queued_jobs", ["next_run_at"])
    op.create_index("ix_queued_jobs_status", "queued_jobs", ["status"])
    op.create_index(
        "ix_queued_jobs_org_status",
        "queued_jobs",
        ["organisation_id", "status"],
    )
    op.create_index(
        "ix_queued_jobs_queue_next_run",
        "queued_jobs",
        ["queue_name", "status", "next_run_at"],
        postgresql_where=sa.text("status IN ('PENDING','CLAIMED','RUNNING')"),
    )


def downgrade() -> None:
    op.drop_index("ix_queued_jobs_queue_next_run", table_name="queued_jobs")
    op.drop_index("ix_queued_jobs_org_status", table_name="queued_jobs")
    op.drop_index("ix_queued_jobs_status", table_name="queued_jobs")
    op.drop_index("ix_queued_jobs_next_run_at", table_name="queued_jobs")
    op.drop_index("ix_queued_jobs_queue_status", table_name="queued_jobs")
    op.drop_index("ix_queued_jobs_organisation_id", table_name="queued_jobs")
    op.drop_table("queued_jobs")
