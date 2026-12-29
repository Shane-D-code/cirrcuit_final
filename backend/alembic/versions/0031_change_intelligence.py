"""Regulatory change intelligence (Phase 8, Milestone 8D).

Adds:

- policy_change_events: detected regulatory changes (new document, amendment,
  supersession, repeal, changed clause, threshold, effective date, exemption,
  reference). Links to affected obligations, materials, activities, facilities,
  organisations. Tracks reassessment scheduling and reviewer verification.
- Graph relationship type additions for change impact analysis (reuses
  existing graph_nodes / graph_relationships tables).

Original documents and previous versions are preserved; nothing is
overwritten. AI-generated interpretations require human review. A detected
amendment does not automatically declare an organisation non-compliant.

Revision: 0031_change_intelligence
Down revision: 0030_ml_timestamps
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0031_change_intelligence"
down_revision: str | None = "0030_ml_timestamps"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CHANGE_TYPE_VALUES = (
    "new_document",
    "amendment",
    "supersession",
    "repeal",
    "changed_clause",
    "changed_threshold",
    "changed_effective_date",
    "changed_exemption",
    "changed_reference",
)

IMPACT_CLASSIFICATION_VALUES = (
    "CONFIRMED_IMPACT",
    "POTENTIAL_IMPACT",
    "REQUIRES_REVIEW",
    "NO_IDENTIFIED_IMPACT",
)

REVIEW_STATUS_VALUES = (
    "pending",
    "completed",
    "review_required",
    "approved",
    "rejected",
    "superseded",
    "withdrawn",
)


def upgrade() -> None:
    # ── policy_change_events ───────────────────────────────────────────
    op.create_table(
        "policy_change_events",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("change_type", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("source_document_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "source_document_version_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("previous_document_version_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "affected_obligation_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "affected_rule_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "affected_profile_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "affected_organisation_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "affected_facility_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "affected_material_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "impact_classification",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'REQUIRES_REVIEW'"),
        ),
        sa.Column(
            "reassessment_required",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "reassessment_scheduled_at", sa.DateTime(timezone=True), nullable=True
        ),
        sa.Column(
            "review_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
        sa.Column("reviewer_user_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("reviewer_decision", sa.Text(), nullable=True),
        sa.Column("reviewer_notes", sa.Text(), nullable=True),
        sa.Column(
            "ai_suggested",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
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
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_polchg_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_document_id"],
            ["policy_documents.id"],
            name="fk_polchg_doc_poldoc",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_document_version_id"],
            ["policy_document_versions.id"],
            name="fk_polchg_docver_poldocver",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["previous_document_version_id"],
            ["policy_document_versions.id"],
            name="fk_polchg_prevdocver_poldocver",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_user_id"],
            ["users.id"],
            name="fk_polchg_reviewer_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_policy_change_events"),
        sa.CheckConstraint(
            "change_type IN "
            "('new_document','amendment','supersession','repeal',"
            "'changed_clause','changed_threshold','changed_effective_date',"
            "'changed_exemption','changed_reference')",
            name="ck_policy_change_events_change_type_valid",
        ),
        sa.CheckConstraint(
            "impact_classification IN "
            "('CONFIRMED_IMPACT','POTENTIAL_IMPACT','REQUIRES_REVIEW',"
            "'NO_IDENTIFIED_IMPACT')",
            name="ck_policy_change_events_impact_classification_valid",
        ),
        sa.CheckConstraint(
            "review_status IN "
            "('pending','completed','review_required','approved',"
            "'rejected','superseded','withdrawn')",
            name="ck_policy_change_events_review_status_valid",
        ),
    )
    op.create_index(
        "ix_policy_change_events_organisation_id",
        "policy_change_events",
        ["organisation_id"],
    )
    op.create_index(
        "ix_policy_change_events_change_type", "policy_change_events", ["change_type"]
    )
    op.create_index(
        "ix_policy_change_events_impact_classification",
        "policy_change_events",
        ["impact_classification"],
    )
    op.create_index(
        "ix_policy_change_events_review_status",
        "policy_change_events",
        ["review_status"],
    )
    op.create_index(
        "ix_policy_change_events_created_at", "policy_change_events", ["created_at"]
    )
    op.create_index(
        "ix_policy_change_events_source_document",
        "policy_change_events",
        ["source_document_id"],
    )

    # ── Row-level security (defence in depth) ──────────────────────────
    op.execute("ALTER TABLE policy_change_events ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY policy_change_events_tenant_isolation
        ON policy_change_events
        USING (
            organisation_id IS NULL
            OR organisation_id = current_setting('circuit.tenant_org_id', true)::uuid
        )
        """
    )


def downgrade() -> None:
    op.execute(
        "DROP POLICY IF EXISTS policy_change_events_tenant_isolation ON policy_change_events"
    )
    op.execute("ALTER TABLE policy_change_events DISABLE ROW LEVEL SECURITY")
    op.drop_table("policy_change_events")
