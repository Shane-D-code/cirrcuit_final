"""Add updated_at to recommendation_reviews (Phase 9D fix).

The recommendation_reviews table was created without updated_at column
but the SQLAlchemy model includes TimestampMixin which requires it.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0037_rec_reviews_upd"
down_revision: str | None = "0036_resource_recovery"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "recommendation_reviews",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )


def downgrade() -> None:
    op.drop_column("recommendation_reviews", "updated_at")
