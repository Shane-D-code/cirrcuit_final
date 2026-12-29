"""Policy clauses, extraction candidates and review workspace (Phase 8, Milestone 8A).

Adds:

- material_categories, industrial_activities, regulatory_entity_types,
  jurisdictions, required_evidence_types: versioned reference tables for the
  fly ash regulatory domain (extensible to other waste categories).
- policy_clauses: extracted clause / section candidates with page anchors,
  clause type (obligation / prohibition / permission / exception / exemption /
  definition / condition) and provenance.
- policy_clause_versions: immutable clause version snapshots.
- policy_extractions: candidate structured extractions with confidence scoring,
  extraction provenance and review state machine (pending / completed /
  review_required / approved / rejected / superseded / withdrawn).
- extraction_reviews: audited reviewer decisions with correction reasons and
  preserved original extraction output.

AI-extracted clauses are candidates only. Unverified extractions never become
authoritative obligations; only an approved extraction (reviewer decision
recorded in extraction_reviews) can be treated as a verified policy clause.

Revision: 0025_policy_clauses_extraction_review
Down revision: 0024_policy_source_registry
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0025_policy_clauses_review"
down_revision: str | None = "0024_policy_source_registry"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CLAUSE_TYPE_VALUES = (
    "OBLIGATION",
    "PROHIBITION",
    "PERMISSION",
    "EXCEPTION",
    "EXEMPTION",
    "DEFINITION",
    "CONDITION",
)

EXTRACTION_STATUS_VALUES = (
    "pending",
    "completed",
    "review_required",
    "approved",
    "rejected",
    "superseded",
    "withdrawn",
)


def upgrade() -> None:
    # ── Reference tables ───────────────────────────────────────────────

    op.create_table(
        "material_categories",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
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
            name="fk_material_categories_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_material_categories"),
        sa.UniqueConstraint(
            "code", "organisation_id", name="uq_material_categories_code_org"
        ),
        sa.CheckConstraint(
            "length(trim(code)) > 0", name="ck_material_categories_code_not_blank"
        ),
    )
    op.create_index("ix_material_categories_code", "material_categories", ["code"])
    op.create_index(
        "ix_material_categories_org", "material_categories", ["organisation_id"]
    )

    op.create_table(
        "industrial_activities",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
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
            name="fk_industrial_activities_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_industrial_activities"),
        sa.UniqueConstraint(
            "code", "organisation_id", name="uq_industrial_activities_code_org"
        ),
        sa.CheckConstraint(
            "length(trim(code)) > 0", name="ck_industrial_activities_code_not_blank"
        ),
    )
    op.create_index("ix_industrial_activities_code", "industrial_activities", ["code"])
    op.create_index(
        "ix_industrial_activities_org", "industrial_activities", ["organisation_id"]
    )

    op.create_table(
        "regulatory_entity_types",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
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
            name="fk_regulatory_entity_types_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_regulatory_entity_types"),
        sa.UniqueConstraint(
            "code", "organisation_id", name="uq_regulatory_entity_types_code_org"
        ),
        sa.CheckConstraint(
            "length(trim(code)) > 0", name="ck_regulatory_entity_types_code_not_blank"
        ),
    )
    op.create_index(
        "ix_regulatory_entity_types_code", "regulatory_entity_types", ["code"]
    )
    op.create_index(
        "ix_regulatory_entity_types_org", "regulatory_entity_types", ["organisation_id"]
    )

    op.create_table(
        "jurisdictions",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("code", sa.String(length=16), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column(
            "country",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'India'"),
        ),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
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
            name="fk_jurisdictions_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_jurisdictions"),
        sa.UniqueConstraint(
            "code", "organisation_id", name="uq_jurisdictions_code_org"
        ),
        sa.CheckConstraint(
            "length(trim(code)) > 0", name="ck_jurisdictions_code_not_blank"
        ),
    )
    op.create_index("ix_jurisdictions_code", "jurisdictions", ["code"])
    op.create_index("ix_jurisdictions_org", "jurisdictions", ["organisation_id"])

    op.create_table(
        "required_evidence_types",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("validity_period_days", sa.Integer(), nullable=True),
        sa.Column(
            "acceptable_sources",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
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
            name="fk_required_evidence_types_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_required_evidence_types"),
        sa.UniqueConstraint(
            "code", "organisation_id", name="uq_required_evidence_types_code_org"
        ),
        sa.CheckConstraint(
            "length(trim(code)) > 0", name="ck_required_evidence_types_code_not_blank"
        ),
    )
    op.create_index(
        "ix_required_evidence_types_code", "required_evidence_types", ["code"]
    )
    op.create_index(
        "ix_required_evidence_types_org", "required_evidence_types", ["organisation_id"]
    )

    # ── policy_clauses ─────────────────────────────────────────────────
    op.create_table(
        "policy_clauses",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("document_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("document_version_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("clause_reference", sa.String(length=128), nullable=False),
        sa.Column("clause_title", sa.String(length=255), nullable=True),
        sa.Column("clause_type", sa.String(length=32), nullable=False),
        sa.Column("clause_text", sa.Text(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("section_heading", sa.String(length=255), nullable=True),
        sa.Column("bounding_box", postgresql.JSONB(), nullable=True),
        sa.Column("extraction_confidence", sa.Float(), nullable=True),
        sa.Column(
            "verification_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'unverified'"),
        ),
        sa.Column(
            "review_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
        sa.Column("supersedes_clause_id", sa.UUID(as_uuid=True), nullable=True),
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
            ["document_id"],
            ["policy_documents.id"],
            name="fk_policy_clauses_document_id_policy_documents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["document_version_id"],
            ["policy_document_versions.id"],
            name="fk_policy_clauses_document_version_id_policy_document_versions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_policy_clauses_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["supersedes_clause_id"],
            ["policy_clauses.id"],
            name="fk_policy_clauses_supersedes_clause_id_policy_clauses",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_policy_clauses"),
        sa.CheckConstraint(
            "clause_type IN "
            "('OBLIGATION','PROHIBITION','PERMISSION','EXCEPTION',"
            "'EXEMPTION','DEFINITION','CONDITION')",
            name="ck_policy_clauses_clause_type_valid",
        ),
        sa.CheckConstraint(
            "verification_status IN ('unverified','verified')",
            name="ck_policy_clauses_verification_status",
        ),
        sa.CheckConstraint(
            "review_status IN "
            "('pending','completed','review_required','approved',"
            "'rejected','superseded','withdrawn')",
            name="ck_policy_clauses_review_status",
        ),
    )
    op.create_index("ix_policy_clauses_document_id", "policy_clauses", ["document_id"])
    op.create_index(
        "ix_policy_clauses_document_version_id",
        "policy_clauses",
        ["document_version_id"],
    )
    op.create_index(
        "ix_policy_clauses_clause_reference", "policy_clauses", ["clause_reference"]
    )
    op.create_index("ix_policy_clauses_clause_type", "policy_clauses", ["clause_type"])
    op.create_index(
        "ix_policy_clauses_organisation_id", "policy_clauses", ["organisation_id"]
    )
    op.create_index(
        "ix_policy_clauses_org_type",
        "policy_clauses",
        ["organisation_id", "clause_type"],
    )
    op.create_index(
        "ix_policy_clauses_org_review",
        "policy_clauses",
        ["organisation_id", "review_status"],
    )
    op.create_index(
        "ix_policy_clauses_doc_clause",
        "policy_clauses",
        ["document_id", "clause_reference"],
        unique=True,
    )
    op.create_index(
        "ix_policy_clauses_supersedes_clause_id",
        "policy_clauses",
        ["supersedes_clause_id"],
    )

    # ── policy_clause_versions ─────────────────────────────────────────
    op.create_table(
        "policy_clause_versions",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("clause_id", sa.UUID(as_uuid=True), nullable=False),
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
            ["clause_id"],
            ["policy_clauses.id"],
            name="fk_policy_clause_versions_clause_id_policy_clauses",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name="fk_policy_clause_versions_created_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_policy_clause_versions"),
        sa.UniqueConstraint(
            "clause_id",
            "version_number",
            name="uq_policy_clause_versions_clause_version",
        ),
        sa.CheckConstraint(
            "version_number > 0",
            name="ck_policy_clause_versions_version_positive",
        ),
    )
    op.create_index(
        "ix_policy_clause_versions_clause_id", "policy_clause_versions", ["clause_id"]
    )

    # ── policy_extractions ─────────────────────────────────────────────
    op.create_table(
        "policy_extractions",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("document_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("extraction_result_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("extraction_version_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("extractor_version", sa.String(length=64), nullable=False),
        sa.Column("extraction_version", sa.String(length=64), nullable=False),
        sa.Column(
            "review_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
        sa.Column(
            "candidate_data",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column(
            "provenance",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("reviewer_user_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("review_decision_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("correction_reason", sa.Text(), nullable=True),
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
            ["document_id"],
            ["policy_documents.id"],
            name="fk_policy_extractions_document_id_policy_documents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["extraction_result_id"],
            ["extraction_results.id"],
            name="fk_policy_extractions_extraction_result_id_extraction_results",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["extraction_version_id"],
            ["extraction_versions.id"],
            name="fk_policy_extractions_extraction_version_id_extraction_versions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_policy_extractions_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_user_id"],
            ["users.id"],
            name="fk_policy_extractions_reviewer_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_policy_extractions"),
        sa.CheckConstraint(
            "review_status IN "
            "('pending','completed','review_required','approved',"
            "'rejected','superseded','withdrawn')",
            name="ck_policy_extractions_review_status",
        ),
    )
    op.create_index(
        "ix_policy_extractions_document_id", "policy_extractions", ["document_id"]
    )
    op.create_index(
        "ix_policy_extractions_extraction_result_id",
        "policy_extractions",
        ["extraction_result_id"],
    )
    op.create_index(
        "ix_policy_extractions_extraction_version_id",
        "policy_extractions",
        ["extraction_version_id"],
    )
    op.create_index(
        "ix_policy_extractions_organisation_id",
        "policy_extractions",
        ["organisation_id"],
    )
    op.create_index(
        "ix_policy_extractions_org_review",
        "policy_extractions",
        ["organisation_id", "review_status"],
    )

    # ── extraction_reviews ─────────────────────────────────────────────
    op.create_table(
        "extraction_reviews",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("extraction_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "reviewer_user_id",
            sa.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("decision", sa.String(length=32), nullable=False),
        sa.Column("decision_reason", sa.Text(), nullable=True),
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
            ["extraction_id"],
            ["policy_extractions.id"],
            name="fk_extraction_reviews_extraction_id_policy_extractions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_user_id"],
            ["users.id"],
            name="fk_extraction_reviews_reviewer_user_id_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_extraction_reviews"),
        sa.CheckConstraint(
            "decision IN ('approved','rejected','review_required')",
            name="ck_extraction_reviews_decision_valid",
        ),
    )
    op.create_index(
        "ix_extraction_reviews_extraction_id", "extraction_reviews", ["extraction_id"]
    )
    op.create_index(
        "ix_extraction_reviews_reviewer", "extraction_reviews", ["reviewer_user_id"]
    )

    # ── Row-level security (defence in depth) ──────────────────────────
    # Application-layer scoping (organisation_id from current_user) is the
    # primary enforcement; RLS below is defence in depth. RLS is applied only
    # to tables that directly carry organisation_id. Transitively-scoped
    # tables (policy_clause_versions, extraction_reviews) rely on their parent
    # table's RLS plus application-layer scoping. FORCE RLS is intentionally
    # deferred until a non-owner runtime role exists
    # (see docs/ARCHITECTURE.md section 9).
    for table in (
        "material_categories",
        "industrial_activities",
        "regulatory_entity_types",
        "jurisdictions",
        "required_evidence_types",
        "policy_clauses",
        "policy_extractions",
    ):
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
    for table in (
        "material_categories",
        "industrial_activities",
        "regulatory_entity_types",
        "jurisdictions",
        "required_evidence_types",
        "policy_clauses",
        "policy_extractions",
    ):
        op.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("extraction_reviews")
    op.drop_table("policy_extractions")
    op.drop_table("policy_clause_versions")
    op.drop_table("policy_clauses")
    op.drop_table("required_evidence_types")
    op.drop_table("jurisdictions")
    op.drop_table("regulatory_entity_types")
    op.drop_table("industrial_activities")
    op.drop_table("material_categories")
