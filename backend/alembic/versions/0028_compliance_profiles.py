"""Compliance profiles and compliance assessments (Phase 8, Milestone 8B).

Adds:

- organisation_compliance_profiles: organisation-level compliance profiles
  referencing applicable obligations, evidence and previous assessments.
- facility_compliance_profiles: facility-level compliance profiles linked to
  the existing facilities table, capturing location, activity, material
  categories, permits and evidence validity.
- compliance_assessments: immutable compliance assessment snapshots preserving
  organisation and facility context, material and application context,
  applicable / non-applicable obligations, missing evidence, failed
  requirements, evidence references, source / clause / obligation / rule
  versions, assessment engine version, timestamp and decision explanation.
- compliance_findings: per-obligation findings within an assessment, with
  applicability result, required / submitted evidence, verification state and
  failure reason.
- compliance_evidence: evidence links per finding, distinguishing uploaded /
  reviewed / verified / expired / rejected evidence with expiry tracking.
- compliance_reviews: audited reviewer decisions on assessments.

Assessments are immutable snapshots; historical assessments are never
overwritten. Reassessment creates a new assessment referencing the applicable
versions at that point in time.

Revision: 0028_compliance_profiles_assessments
Down revision: 0027_applicability_rules
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0028_compliance_profiles"
down_revision: str | None = "0027_applicability_rules"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ASSESSMENT_STATUS_VALUES = (
    "NOT_ASSESSED",
    "EVIDENCE_REQUIRED",
    "UNDER_REVIEW",
    "REQUIREMENTS_SATISFIED",
    "REQUIREMENTS_NOT_SATISFIED",
    "INDETERMINATE",
    "EXPIRED",
    "SUPERSEDED",
)

FINDING_STATUS_VALUES = (
    "NOT_ASSESSED",
    "EVIDENCE_REQUIRED",
    "UNDER_REVIEW",
    "REQUIREMENTS_SATISFIED",
    "REQUIREMENTS_NOT_SATISFIED",
    "INDETERMINATE",
)

EVIDENCE_VERIFICATION_STATE_VALUES = (
    "uploaded",
    "reviewed",
    "verified",
    "expired",
    "rejected",
)

APPLICABILITY_RESULT_VALUES = ("APPLICABLE", "NOT_APPLICABLE", "INDETERMINATE")

REVIEW_DECISION_VALUES = ("approved", "rejected", "review_required")


def upgrade() -> None:
    # ── organisation_compliance_profiles ───────────────────────────────
    op.create_table(
        "organisation_compliance_profiles",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("profile_id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("geographic_jurisdiction_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "industrial_activity_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "material_category_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "intended_application_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "applicable_obligation_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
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
            name="fk_orgprofile_org_organisations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["geographic_jurisdiction_id"],
            ["jurisdictions.id"],
            name="fk_orgprofile_juris_jurisdictions",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_organisation_compliance_profiles"),
        sa.UniqueConstraint(
            "profile_id",
            "organisation_id",
            name="uq_organisation_compliance_profiles_profile_id_org",
        ),
        sa.CheckConstraint(
            "length(trim(profile_id)) > 0",
            name="ck_organisation_compliance_profiles_profile_id_not_blank",
        ),
    )
    op.create_index(
        "ix_organisation_compliance_profiles_organisation_id",
        "organisation_compliance_profiles",
        ["organisation_id"],
    )
    op.create_index(
        "ix_organisation_compliance_profiles_profile_id",
        "organisation_compliance_profiles",
        ["profile_id"],
    )
    op.create_index(
        "ix_organisation_compliance_profiles_jurisdiction",
        "organisation_compliance_profiles",
        ["geographic_jurisdiction_id"],
    )

    # ── facility_compliance_profiles ───────────────────────────────────
    op.create_table(
        "facility_compliance_profiles",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("facility_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("profile_id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("geographic_jurisdiction_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "industrial_activity_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "material_category_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "intended_application_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "applicable_obligation_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "permits",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "capacity_quantity_attributes",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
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
            ["facility_id"],
            ["facilities.id"],
            name="fk_facprofile_facility_facilities",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_facprofile_org_organisations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["geographic_jurisdiction_id"],
            ["jurisdictions.id"],
            name="fk_facprofile_juris_jurisdictions",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_facility_compliance_profiles"),
        sa.UniqueConstraint(
            "profile_id",
            "organisation_id",
            name="uq_facility_compliance_profiles_profile_id_org",
        ),
        sa.UniqueConstraint(
            "facility_id",
            name="uq_facility_compliance_profiles_facility_id",
        ),
        sa.CheckConstraint(
            "length(trim(profile_id)) > 0",
            name="ck_facility_compliance_profiles_profile_id_not_blank",
        ),
    )
    op.create_index(
        "ix_facility_compliance_profiles_facility_id",
        "facility_compliance_profiles",
        ["facility_id"],
    )
    op.create_index(
        "ix_facility_compliance_profiles_organisation_id",
        "facility_compliance_profiles",
        ["organisation_id"],
    )
    op.create_index(
        "ix_facility_compliance_profiles_profile_id",
        "facility_compliance_profiles",
        ["profile_id"],
    )
    op.create_index(
        "ix_facility_compliance_profiles_jurisdiction",
        "facility_compliance_profiles",
        ["geographic_jurisdiction_id"],
    )

    # ── compliance_assessments ─────────────────────────────────────────
    op.create_table(
        "compliance_assessments",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("facility_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("assessment_id", sa.String(length=64), nullable=False),
        sa.Column("material_category_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("intended_application", sa.String(length=255), nullable=True),
        sa.Column("geographic_jurisdiction_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "assessment_engine_version",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'1.0.0'"),
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'NOT_ASSESSED'"),
        ),
        sa.Column(
            "applicable_obligation_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "non_applicable_obligation_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "non_applicable_explanations",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "missing_evidence_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "failed_requirement_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "evidence_reference_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "source_version_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "clause_version_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "obligation_version_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "rule_version_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("decision_explanation", sa.Text(), nullable=True),
        sa.Column("assessed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "assessed_by_user_id",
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
            ["organisation_id"],
            ["organisations.id"],
            name="fk_compassess_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["facility_id"],
            ["facilities.id"],
            name="fk_compassess_facility_facilities",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["material_category_id"],
            ["material_categories.id"],
            name="fk_compassess_material_matcategory",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["geographic_jurisdiction_id"],
            ["jurisdictions.id"],
            name="fk_compassess_juris_jurisdictions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["assessed_by_user_id"],
            ["users.id"],
            name="fk_compassess_user_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_compliance_assessments"),
        sa.UniqueConstraint(
            "assessment_id",
            "organisation_id",
            name="uq_compliance_assessments_assessment_id_org",
        ),
        sa.CheckConstraint(
            "status IN "
            "('NOT_ASSESSED','EVIDENCE_REQUIRED','UNDER_REVIEW',"
            "'REQUIREMENTS_SATISFIED','REQUIREMENTS_NOT_SATISFIED',"
            "'INDETERMINATE','EXPIRED','SUPERSEDED')",
            name="ck_compliance_assessments_status_valid",
        ),
        sa.CheckConstraint(
            "length(trim(assessment_id)) > 0",
            name="ck_compliance_assessments_assessment_id_not_blank",
        ),
    )
    op.create_index(
        "ix_compliance_assessments_organisation_id",
        "compliance_assessments",
        ["organisation_id"],
    )
    op.create_index(
        "ix_compliance_assessments_facility_id",
        "compliance_assessments",
        ["facility_id"],
    )
    op.create_index(
        "ix_compliance_assessments_assessment_id",
        "compliance_assessments",
        ["assessment_id"],
    )
    op.create_index(
        "ix_compliance_assessments_status", "compliance_assessments", ["status"]
    )
    op.create_index(
        "ix_compliance_assessments_org_status",
        "compliance_assessments",
        ["organisation_id", "status"],
    )
    op.create_index(
        "ix_compliance_assessments_material_category",
        "compliance_assessments",
        ["material_category_id"],
    )
    op.create_index(
        "ix_compliance_assessments_jurisdiction",
        "compliance_assessments",
        ["geographic_jurisdiction_id"],
    )
    op.create_index(
        "ix_compliance_assessments_assessed_at",
        "compliance_assessments",
        ["assessed_at"],
    )

    # ── compliance_findings ────────────────────────────────────────────
    op.create_table(
        "compliance_findings",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("assessment_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("obligation_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("obligation_version_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("clause_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("clause_version_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("source_document_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("source_document_version_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("applicability_result", sa.String(length=32), nullable=False),
        sa.Column("applicability_explanation", sa.Text(), nullable=True),
        sa.Column(
            "required_evidence_type_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "submitted_evidence_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "verification_state",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'unverified'"),
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'NOT_ASSESSED'"),
        ),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("reviewer_comment", sa.Text(), nullable=True),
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
            ["assessment_id"],
            ["compliance_assessments.id"],
            name="fk_confinding_assess_compassess",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["obligation_id"],
            ["policy_obligations.id"],
            name="fk_confinding_obligation_poloblig",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["obligation_version_id"],
            ["policy_obligation_versions.id"],
            name="fk_confinding_obligver_polobligver",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["clause_id"],
            ["policy_clauses.id"],
            name="fk_confinding_clause_polclause",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["clause_version_id"],
            ["policy_clause_versions.id"],
            name="fk_confinding_clausever_polclausever",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_document_id"],
            ["policy_documents.id"],
            name="fk_confinding_doc_poldoc",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_document_version_id"],
            ["policy_document_versions.id"],
            name="fk_confinding_docver_poldocver",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_compliance_findings"),
        sa.CheckConstraint(
            "applicability_result IN ('APPLICABLE','NOT_APPLICABLE','INDETERMINATE')",
            name="ck_compliance_findings_applicability_result_valid",
        ),
        sa.CheckConstraint(
            "verification_state IN ('unverified','verified')",
            name="ck_compliance_findings_verification_state_valid",
        ),
        sa.CheckConstraint(
            "status IN "
            "('NOT_ASSESSED','EVIDENCE_REQUIRED','UNDER_REVIEW',"
            "'REQUIREMENTS_SATISFIED','REQUIREMENTS_NOT_SATISFIED','INDETERMINATE')",
            name="ck_compliance_findings_status_valid",
        ),
    )
    op.create_index(
        "ix_compliance_findings_assessment_id", "compliance_findings", ["assessment_id"]
    )
    op.create_index(
        "ix_compliance_findings_obligation_id", "compliance_findings", ["obligation_id"]
    )
    op.create_index("ix_compliance_findings_status", "compliance_findings", ["status"])
    op.create_index(
        "ix_compliance_findings_applicability_result",
        "compliance_findings",
        ["applicability_result"],
    )

    # ── compliance_evidence ────────────────────────────────────────────
    op.create_table(
        "compliance_evidence",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("finding_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "evidence_record_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "verification_state",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'uploaded'"),
        ),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column(
            "verified_by_user_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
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
            ["finding_id"],
            ["compliance_findings.id"],
            name="fk_compevidence_finding_confinding",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["evidence_record_id"],
            ["evidence_records.id"],
            name="fk_compevidence_evidence_evidence_records",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["verified_by_user_id"],
            ["users.id"],
            name="fk_compevidence_user_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_compliance_evidence"),
        sa.CheckConstraint(
            "verification_state IN "
            "('uploaded','reviewed','verified','expired','rejected')",
            name="ck_compliance_evidence_verification_state_valid",
        ),
    )
    op.create_index(
        "ix_compliance_evidence_finding_id", "compliance_evidence", ["finding_id"]
    )
    op.create_index(
        "ix_compliance_evidence_evidence_record_id",
        "compliance_evidence",
        ["evidence_record_id"],
    )
    op.create_index(
        "ix_compliance_evidence_verification_state",
        "compliance_evidence",
        ["verification_state"],
    )
    op.create_index(
        "ix_compliance_evidence_expiry_date", "compliance_evidence", ["expiry_date"]
    )

    # ── compliance_reviews ─────────────────────────────────────────────
    op.create_table(
        "compliance_reviews",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("assessment_id", sa.UUID(as_uuid=True), nullable=False),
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
            ["assessment_id"],
            ["compliance_assessments.id"],
            name="fk_compreview_assess_compassess",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_user_id"],
            ["users.id"],
            name="fk_compreview_user_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_compliance_reviews"),
        sa.CheckConstraint(
            "decision IN ('approved','rejected','review_required')",
            name="ck_compliance_reviews_decision_valid",
        ),
    )
    op.create_index(
        "ix_compliance_reviews_assessment_id", "compliance_reviews", ["assessment_id"]
    )
    op.create_index(
        "ix_compliance_reviews_reviewer", "compliance_reviews", ["reviewer_user_id"]
    )

    # ── Row-level security (defence in depth) ──────────────────────────
    # organisation_compliance_profiles, facility_compliance_profiles and
    # compliance_assessments carry organisation_id directly.
    # compliance_findings and compliance_evidence are transitively scoped via
    # their parent assessment/finding and rely on application-layer scoping
    # plus the parent table's RLS (mirroring the policy_clause_versions /
    # extraction_reviews pattern in migration 0025).
    for table in (
        "organisation_compliance_profiles",
        "facility_compliance_profiles",
        "compliance_assessments",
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
        "organisation_compliance_profiles",
        "facility_compliance_profiles",
        "compliance_assessments",
    ):
        op.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("compliance_reviews")
    op.drop_table("compliance_evidence")
    op.drop_table("compliance_findings")
    op.drop_table("compliance_assessments")
    op.drop_table("facility_compliance_profiles")
    op.drop_table("organisation_compliance_profiles")
