"""Provenance columns on dataset_versions (Phase 2).

Adds source_url, licence, sha256, downloaded_at and attribution so every
registered open dataset file is fully attributable in the registry.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0044_dataset_version_provenance"
down_revision: str | None = "0043_ml_dataset_staging"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "dataset_versions", sa.Column("source_url", sa.String(length=1024), nullable=True)
    )
    op.add_column(
        "dataset_versions", sa.Column("licence", sa.String(length=128), nullable=True)
    )
    op.add_column(
        "dataset_versions", sa.Column("sha256", sa.String(length=64), nullable=True)
    )
    op.add_column(
        "dataset_versions",
        sa.Column("downloaded_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "dataset_versions", sa.Column("attribution", sa.Text(), nullable=True)
    )
    op.create_index("ix_dataset_versions_sha256", "dataset_versions", ["sha256"])
    op.create_index("ix_dataset_versions_licence", "dataset_versions", ["licence"])


def downgrade() -> None:
    op.drop_index("ix_dataset_versions_licence", table_name="dataset_versions")
    op.drop_index("ix_dataset_versions_sha256", table_name="dataset_versions")
    op.drop_column("dataset_versions", "attribution")
    op.drop_column("dataset_versions", "downloaded_at")
    op.drop_column("dataset_versions", "sha256")
    op.drop_column("dataset_versions", "licence")
    op.drop_column("dataset_versions", "source_url")
