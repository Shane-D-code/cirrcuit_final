"""Add updated_at to Phase 9E tables.

The conversion_predictions, fulfilment_risk_assessments, cost_estimates,
and predictive_alerts tables were created without updated_at columns
but the SQLAlchemy models include TimestampMixin which requires them.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0039_9e_updated_at"
down_revision: str | None = "0038_predictive_exchange"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for table in (
        "conversion_predictions",
        "fulfilment_risk_assessments",
        "cost_estimates",
        "predictive_alerts",
    ):
        op.add_column(
            table,
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
        )


def downgrade() -> None:
    for table in (
        "predictive_alerts",
        "cost_estimates",
        "fulfilment_risk_assessments",
        "conversion_predictions",
    ):
        op.drop_column(table, "updated_at")
