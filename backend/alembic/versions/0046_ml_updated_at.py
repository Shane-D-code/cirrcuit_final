"""Add missing updated_at columns to ML drift and forecast accuracy tables.

Revision ID: 0046_ml_updated_at
Revises: 0045_ml_document_extraction
"""

import sqlalchemy as sa

from alembic import op

revision = "0046_ml_updated_at"
down_revision = "0045_ml_document_extraction"
branch_labels = None
depends_on = None

TABLES = ("data_drift_records", "forecast_accuracy")


def upgrade() -> None:
    for table in TABLES:
        op.add_column(
            table,
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                nullable=False,
            ),
        )


def downgrade() -> None:
    for table in TABLES:
        op.drop_column(table, "updated_at")
