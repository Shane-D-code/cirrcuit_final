"""ML document extraction review state (Phase 3).

Adds:

- extraction_results.review_status: human review lifecycle
  (pending / approved / rejected / review_required) for AI-extracted values.
  An extraction is authoritative only after an approved review; the original
  extraction output and any reviewer corrections are preserved.
- extracted_properties.model_revision: the pinned model revision that produced
  the value (model revision, page and source text are stored with every value;
  page and source text live on the linked evidence_records).
- ml_extraction_reviews: append-only reviewer decisions with the original
  snapshot and any corrections, audited like the policy extraction reviews.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0045_ml_document_extraction"
down_revision: str | None = "0044_dataset_version_provenance"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

REVIEW_STATUS_VALUES = ("pending", "approved", "rejected", "review_required")


def upgrade() -> None:
    op.add_column(
        "extraction_results",
        sa.Column(
            "review_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
    )
    op.create_index(
        "ix_extraction_results_review_status",
        "extraction_results",
        ["review_status"],
    )

    op.add_column(
        "extracted_properties",
        sa.Column("model_revision", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "extracted_properties",
        sa.Column(
            "check_results",
            sa.dialects.postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )
    op.create_index(
        "ix_extracted_properties_model_revision",
        "extracted_properties",
        ["model_revision"],
    )

    op.create_table(
        "ml_extraction_reviews",
        sa.Column("id", PG_UUID(as_uuid=True), nullable=False),
        sa.Column(
            "extraction_result_id",
            PG_UUID(as_uuid=True),
            sa.ForeignKey("extraction_results.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "reviewer_user_id",
            PG_UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "decision",
            sa.String(length=32),
            nullable=False,
        ),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.Column(
            "original_snapshot",
            sa.dialects.postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "corrected_data",
            sa.dialects.postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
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
        sa.PrimaryKeyConstraint("id", name="pk_ml_extraction_reviews"),
        sa.CheckConstraint(
            "decision IN ('approved','rejected','review_required')",
            name="ck_ml_extraction_reviews_decision_valid",
        ),
    )


def downgrade() -> None:
    op.drop_table("ml_extraction_reviews")
    op.drop_index("ix_extracted_properties_model_revision", table_name="extracted_properties")
    op.drop_column("extracted_properties", "model_revision")
    op.drop_index("ix_extraction_results_review_status", table_name="extraction_results")
    op.drop_column("extraction_results", "review_status")
