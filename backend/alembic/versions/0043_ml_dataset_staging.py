"""ML open-dataset ingestion staging and quarantine (Phase 2).

Adds:

- dataset_staging_rows: raw, unchanged rows loaded from each registered open
  dataset file. One row per source row, keyed by (dataset, version, file,
  source row number) so re-ingestion is idempotent.
- data_quarantine: values rejected during mapping (negative, over-range for
  percentage fields, unparseable, etc.) with the reason, never silently dropped.
- material_property_observations.below_detection: flags values reported
  below the detection limit (stored as null, never zero).

Public reference data only: staging and quarantine are not tenant-scoped, and
observations created from open datasets are written under a dedicated reference
organisation so one organisation's data never informs another's results.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0043_ml_dataset_staging"
down_revision: str | None = "0042_rls_policy_refinements"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "dataset_staging_rows",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_name", sa.String(length=128), nullable=False),
        sa.Column("version", sa.String(length=64), nullable=False),
        sa.Column("source_file", sa.String(length=512), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=False),
        sa.Column(
            "raw_row",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("raw_row_hash", sa.String(length=64), nullable=False),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_dataset_staging_rows"),
    )
    op.create_index(
        "ix_dataset_staging_rows_dataset_file",
        "dataset_staging_rows",
        ["dataset_name", "version", "source_file"],
    )
    op.create_index(
        "uq_dataset_staging_rows_source_row",
        "dataset_staging_rows",
        ["dataset_name", "version", "source_file", "row_number"],
        unique=True,
    )
    op.create_index(
        "ix_dataset_staging_rows_hash", "dataset_staging_rows", ["raw_row_hash"]
    )

    op.create_table(
        "data_quarantine",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_name", sa.String(length=128), nullable=False),
        sa.Column("version", sa.String(length=64), nullable=False),
        sa.Column("source_file", sa.String(length=512), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=False),
        sa.Column("field_name", sa.String(length=128), nullable=False),
        sa.Column("original_value", sa.Text(), nullable=False),
        sa.Column("original_unit", sa.String(length=64), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_data_quarantine"),
    )
    op.create_index(
        "ix_data_quarantine_dataset",
        "data_quarantine",
        ["dataset_name", "version", "source_file"],
    )
    op.create_index(
        "uq_data_quarantine_row_field",
        "data_quarantine",
        ["dataset_name", "version", "source_file", "row_number", "field_name"],
        unique=True,
    )

    op.add_column(
        "material_property_observations",
        sa.Column(
            "below_detection",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.create_index(
        "ix_material_property_observations_below_detection",
        "material_property_observations",
        ["below_detection"],
    )

def downgrade() -> None:
    op.drop_index(
        "ix_material_property_observations_below_detection",
        table_name="material_property_observations",
    )
    op.drop_column("material_property_observations", "below_detection")
    op.drop_index("uq_data_quarantine_row_field", table_name="data_quarantine")
    op.drop_index("ix_data_quarantine_dataset", table_name="data_quarantine")
    op.drop_table("data_quarantine")
    op.drop_index("ix_dataset_staging_rows_hash", table_name="dataset_staging_rows")
    op.drop_index("uq_dataset_staging_rows_source_row", table_name="dataset_staging_rows")
    op.drop_index(
        "ix_dataset_staging_rows_dataset_file", table_name="dataset_staging_rows"
    )
    op.drop_table("dataset_staging_rows")

