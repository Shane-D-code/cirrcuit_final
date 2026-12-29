"""Policy obligations, obligation versions and obligation reviews (Phase 8, Milestone 8B).

Adds:

- policy_obligations: structured regulatory obligations derived from verified
  policy clauses. Each obligation carries its category, source clause /
  document / version / authority reference, applicability dimensions
  (organisation type, facility type, activity, material, application,
  jurisdiction), required evidence types, effective / expiry dates,
  supersession link, severity, verification and approval state, and version.
- policy_obligation_versions: immutable obligation version snapshots so
  historical assessments remain reproducible when an obligation changes.
- policy_obligation_reviews: audited reviewer decisions (approve / reject /
  require further review) with change reasons, enabling the controlled
  obligation lifecycle DRAFT -> EXTRACTION_PENDING -> UNDER_REVIEW ->
  APPROVED -> ACTIVE -> SUPERSEDED / WITHDRAWN / EXPIRED.

Only approved verified clauses can support authoritative obligations.
Obligations are not created automatically for every extracted clause.

Revision: 0026_policy_obligations
Down revision: 0025_policy_clauses_review
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0026_policy_obligations"
down_revision: str | None = "0025_policy_clauses_review"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OBLIGATION_CATEGORY_VALUES = (
    "STORAGE",
    "DISPOSAL",
    "TRANSPORT",
    "REPORTING",
    "PERMIT",
    "MONITORING",
    "RECORD_KEEPING",
    "TRAINING",
    "OTHER",
)

SEVERITY_VALUES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")

VERIFICATION_STATE_VALUES = ("unverified", "verified")

APPROVAL_STATE_VALUES = (
    "DRAFT",
    "EXTRACTION_PENDING",
    "UNDER_REVIEW",
    "APPROVED",
    "ACTIVE",
    "SUPERSEDED",
    "WITHDRAWN",
    "EXPIRED",
    "REJECTED",
)

REVIEW_STATE_VALUES = (
    "pending",
    "completed",
    "review_required",
    "approved",
    "rejected",
    "superseded",
    "withdrawn",
)


def upgrade() -> None:
    # ── policy_obligations ─────────────────────────────────────────────
    op.create_table(
        "policy_obligations",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("obligation_id", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("obligation_category", sa.String(length=64), nullable=False),
        sa.Column("source_clause_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("source_document_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "source_document_version_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("source_authority_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("responsible_entity_type_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("applicable_organisation_type", sa.String(length=64), nullable=True),
        sa.Column("applicable_facility_type", sa.String(length=64), nullable=True),
        sa.Column("industrial_activity_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("material_category_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("intended_application", sa.String(length=255), nullable=True),
        sa.Column("geographic_jurisdiction_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "required_evidence_type_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("effective_date", sa.Date(), nullable=True),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.Column("supersedes_obligation_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "severity_classification",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'MEDIUM'"),
        ),
        sa.Column(
            "verification_state",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'unverified'"),
        ),
        sa.Column(
            "approval_state",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'DRAFT'"),
        ),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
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
            name="fk_poloblig_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_clause_id"],
            ["policy_clauses.id"],
            name="fk_poloblig_clause_polclause",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_document_id"],
            ["policy_documents.id"],
            name="fk_poloblig_doc_poldoc",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_document_version_id"],
            ["policy_document_versions.id"],
            name="fk_poloblig_docver_poldocver",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_authority_id"],
            ["regulatory_authorities.id"],
            name="fk_poloblig_auth_regauth",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["responsible_entity_type_id"],
            ["regulatory_entity_types.id"],
            name="fk_poloblig_entity_regentity",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["industrial_activity_id"],
            ["industrial_activities.id"],
            name="fk_poloblig_activity_indactivity",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["material_category_id"],
            ["material_categories.id"],
            name="fk_poloblig_material_matcategory",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["geographic_jurisdiction_id"],
            ["jurisdictions.id"],
            name="fk_poloblig_juris_jurisdiction",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["supersedes_obligation_id"],
            ["policy_obligations.id"],
            name="fk_poloblig_supersede_poloblig",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_policy_obligations"),
        sa.UniqueConstraint(
            "obligation_id",
            "organisation_id",
            name="uq_policy_obligations_obligation_id_org",
        ),
        sa.CheckConstraint(
            "effective_date IS NULL OR expiry_date IS NULL OR expiry_date >= effective_date",
            name="ck_policy_obligations_expiry_after_effective",
        ),
        sa.CheckConstraint(
            "obligation_category IN "
            "('STORAGE','DISPOSAL','TRANSPORT','REPORTING','PERMIT',"
            "'MONITORING','RECORD_KEEPING','TRAINING','OTHER')",
            name="ck_policy_obligations_category_valid",
        ),
        sa.CheckConstraint(
            "severity_classification IN ('CRITICAL','HIGH','MEDIUM','LOW')",
            name="ck_policy_obligations_severity_valid",
        ),
        sa.CheckConstraint(
            "verification_state IN ('unverified','verified')",
            name="ck_policy_obligations_verification_state_valid",
        ),
        sa.CheckConstraint(
            "approval_state IN "
            "('DRAFT','EXTRACTION_PENDING','UNDER_REVIEW','APPROVED',"
            "'ACTIVE','SUPERSEDED','WITHDRAWN','EXPIRED','REJECTED')",
            name="ck_policy_obligations_approval_state_valid",
        ),
        sa.CheckConstraint(
            "length(trim(obligation_id)) > 0",
            name="ck_policy_obligations_obligation_id_not_blank",
        ),
        sa.CheckConstraint(
            "version > 0",
            name="ck_policy_obligations_version_positive",
        ),
    )
    op.create_index(
        "ix_policy_obligations_organisation_id",
        "policy_obligations",
        ["organisation_id"],
    )
    op.create_index(
        "ix_policy_obligations_obligation_id", "policy_obligations", ["obligation_id"]
    )
    op.create_index(
        "ix_policy_obligations_source_clause_id",
        "policy_obligations",
        ["source_clause_id"],
    )
    op.create_index(
        "ix_policy_obligations_source_document_id",
        "policy_obligations",
        ["source_document_id"],
    )
    op.create_index(
        "ix_policy_obligations_approval_state", "policy_obligations", ["approval_state"]
    )
    op.create_index(
        "ix_policy_obligations_org_state",
        "policy_obligations",
        ["organisation_id", "approval_state"],
    )
    op.create_index(
        "ix_policy_obligations_category", "policy_obligations", ["obligation_category"]
    )
    op.create_index(
        "ix_policy_obligations_material_category",
        "policy_obligations",
        ["material_category_id"],
    )
    op.create_index(
        "ix_policy_obligations_industrial_activity",
        "policy_obligations",
        ["industrial_activity_id"],
    )
    op.create_index(
        "ix_policy_obligations_jurisdiction",
        "policy_obligations",
        ["geographic_jurisdiction_id"],
    )
    op.create_index(
        "ix_policy_obligations_supersedes",
        "policy_obligations",
        ["supersedes_obligation_id"],
    )
    op.create_index(
        "ix_policy_obligations_effective_date", "policy_obligations", ["effective_date"]
    )
    op.create_index(
        "ix_policy_obligations_expiry_date", "policy_obligations", ["expiry_date"]
    )

    # ── policy_obligation_versions ─────────────────────────────────────
    op.create_table(
        "policy_obligation_versions",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("obligation_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "version_number", sa.Integer(), nullable=False, server_default=sa.text("1")
        ),
        sa.Column(
            "snapshot_data",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("change_reason", sa.Text(), nullable=True),
        sa.Column(
            "created_by_user_id",
            sa.UUID(as_uuid=True),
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
        sa.ForeignKeyConstraint(
            ["obligation_id"],
            ["policy_obligations.id"],
            name="fk_polobligver_oblig_poloblig",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name="fk_polobligver_user_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_policy_obligation_versions"),
        sa.UniqueConstraint(
            "obligation_id",
            "version_number",
            name="uq_policy_obligation_versions_obligation_version",
        ),
        sa.CheckConstraint(
            "version_number > 0",
            name="ck_policy_obligation_versions_version_positive",
        ),
    )
    op.create_index(
        "ix_policy_obligation_versions_obligation_id",
        "policy_obligation_versions",
        ["obligation_id"],
    )

    # ── policy_obligation_reviews ──────────────────────────────────────
    op.create_table(
        "policy_obligation_reviews",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("obligation_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "reviewer_user_id",
            sa.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("decision", sa.String(length=32), nullable=False),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.Column("previous_state", sa.String(length=32), nullable=True),
        sa.Column("new_state", sa.String(length=32), nullable=True),
        sa.Column(
            "original_data_snapshot",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("corrected_data", postgresql.JSONB(), nullable=True),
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
            ["obligation_id"],
            ["policy_obligations.id"],
            name="fk_polobligrev_oblig_poloblig",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_user_id"],
            ["users.id"],
            name="fk_polobligrev_user_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_policy_obligation_reviews"),
        sa.CheckConstraint(
            "decision IN ('approved','rejected','review_required')",
            name="ck_policy_obligation_reviews_decision_valid",
        ),
    )
    op.create_index(
        "ix_policy_obligation_reviews_obligation_id",
        "policy_obligation_reviews",
        ["obligation_id"],
    )
    op.create_index(
        "ix_policy_obligation_reviews_reviewer",
        "policy_obligation_reviews",
        ["reviewer_user_id"],
    )

    # ── Row-level security (defence in depth) ──────────────────────────
    for table in ("policy_obligations",):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY {table}_tenant_isolation
            ON {table}
            USING (
                organisation_id IS NULL
                OR organisation_id = current_setting('circuit.tenant_org_id', true)::uuid
            )
            """
        )


def downgrade() -> None:
    for table in ("policy_obligations",):
        op.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("policy_obligation_reviews")
    op.drop_table("policy_obligation_versions")
    op.drop_table("policy_obligations")
