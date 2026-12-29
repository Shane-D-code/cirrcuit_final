"""Add updated_at to evaluation_results and retrieval_queries (Phase 8, Milestone 8C).

Adds the missing updated_at timestamp column to evaluation_results and
retrieval_queries tables, matching the TimestampMixin used by their models.

Revision: 0030_ml_timestamps
Down revision: 0029_ml_registry
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0030_ml_timestamps"
down_revision: str | None = "0029_ml_registry"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "evaluation_results",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.add_column(
        "retrieval_queries",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )


def downgrade() -> None:
    op.drop_column("evaluation_results", "updated_at")
    op.drop_column("retrieval_queries", "updated_at")
