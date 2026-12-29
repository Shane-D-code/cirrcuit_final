"""Applicability rules, conditions, rule versions and rule reviews (Phase 8, Milestone 8B).

Adds:

- applicability_rules: versioned, deterministic rules that decide whether an
  obligation applies to an organisation, facility, material or industrial
  activity. Rules carry the source clause references, effective period,
  active flag, review status and test cases.
- applicability_conditions: individual conditions within a rule, grouped so
  explicit logical operators (AND within a group, OR across groups) can be
  expressed. Condition types cover organisation type, organisation
  verification, facility type, facility location, industrial activity,
  material category, intended application, quantity threshold, regulatory
  jurisdiction, permit status, effective dates and exemptions.
- applicability_rule_versions: immutable rule version snapshots so
  historical applicability evaluations remain reproducible.
- applicability_rule_reviews: audited reviewer decisions on rule versions.

Rules are versioned, testable, explainable, auditable and deterministic.
No LLM is used to evaluate authoritative applicability. Missing required
inputs yield an INDETERMINATE result.

Revision: 0027_applicability_rules
Down revision: 0026_policy_obligations
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0027_applicability_rules"
down_revision: str | None = "0026_policy_obligations"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CONDITION_TYPE_VALUES = (
    "organisation_type",
    "organisation_verification",
    "facility_type",
    "facility_location",
    "industrial_activity",
    "material_category",
    "intended_application",
    "quantity_threshold",
    "regulatory_jurisdiction",
    "permit_status",
    "effective_date",
    "exemption",
)

OPERATOR_VALUES = (
    "equals",
    "not_equals",
    "in",
    "not_in",
    "greater_than",
    "greater_than_or_equal",
    "less_than",
    "less_than_or_equal",
    "contains",
    "not_contains",
    "is_null",
    "is_not_null",
)

GROUP_LOGIC_VALUES = ("AND", "OR")

RULE_LOGIC_VALUES = ("AND", "OR")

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
    # ── applicability_rules ────────────────────────────────────────────
    op.create_table(
        "applicability_rules",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("rule_id", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("obligation_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "source_clause_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column(
            "rule_logic",
            sa.String(length=16),
            nullable=False,
            server_default=sa.text("'AND'"),
        ),
        sa.Column("effective_from", sa.Date(), nullable=True),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column(
            "review_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
        sa.Column(
            "approval_state",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'DRAFT'"),
        ),
        sa.Column(
            "test_cases",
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
            name="fk_applicability_rules_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["obligation_id"],
            ["policy_obligations.id"],
            name="fk_applicability_rules_obligation_id_policy_obligations",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_applicability_rules"),
        sa.UniqueConstraint(
            "rule_id",
            "organisation_id",
            name="uq_applicability_rules_rule_id_org",
        ),
        sa.CheckConstraint(
            "rule_logic IN ('AND','OR')",
            name="ck_applicability_rules_rule_logic_valid",
        ),
        sa.CheckConstraint(
            "review_status IN "
            "('pending','completed','review_required','approved',"
            "'rejected','superseded','withdrawn')",
            name="ck_applicability_rules_review_status_valid",
        ),
        sa.CheckConstraint(
            "approval_state IN "
            "('DRAFT','EXTRACTION_PENDING','UNDER_REVIEW','APPROVED',"
            "'ACTIVE','SUPERSEDED','WITHDRAWN','EXPIRED','REJECTED')",
            name="ck_applicability_rules_approval_state_valid",
        ),
        sa.CheckConstraint(
            "effective_to IS NULL OR effective_from IS NULL OR effective_to >= effective_from",
            name="ck_applicability_rules_effective_to_after_from",
        ),
        sa.CheckConstraint(
            "version > 0",
            name="ck_applicability_rules_version_positive",
        ),
        sa.CheckConstraint(
            "length(trim(rule_id)) > 0",
            name="ck_applicability_rules_rule_id_not_blank",
        ),
    )
    op.create_index(
        "ix_applicability_rules_organisation_id",
        "applicability_rules",
        ["organisation_id"],
    )
    op.create_index(
        "ix_applicability_rules_rule_id", "applicability_rules", ["rule_id"]
    )
    op.create_index(
        "ix_applicability_rules_obligation_id", "applicability_rules", ["obligation_id"]
    )
    op.create_index(
        "ix_applicability_rules_is_active", "applicability_rules", ["is_active"]
    )
    op.create_index(
        "ix_applicability_rules_review_status", "applicability_rules", ["review_status"]
    )
    op.create_index(
        "ix_applicability_rules_org_state",
        "applicability_rules",
        ["organisation_id", "approval_state"],
    )
    op.create_index(
        "ix_applicability_rules_effective_from",
        "applicability_rules",
        ["effective_from"],
    )
    op.create_index(
        "ix_applicability_rules_effective_to", "applicability_rules", ["effective_to"]
    )

    # ── applicability_conditions ───────────────────────────────────────
    op.create_table(
        "applicability_conditions",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("rule_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "condition_group", sa.Integer(), nullable=False, server_default=sa.text("1")
        ),
        sa.Column(
            "group_logic",
            sa.String(length=16),
            nullable=False,
            server_default=sa.text("'AND'"),
        ),
        sa.Column("condition_type", sa.String(length=64), nullable=False),
        sa.Column("operator", sa.String(length=32), nullable=False),
        sa.Column(
            "value",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "negation", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column(
            "is_required", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column(
            "sort_order", sa.Integer(), nullable=False, server_default=sa.text("0")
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
            ["rule_id"],
            ["applicability_rules.id"],
            name="fk_applicability_conditions_rule_id_applicability_rules",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_applicability_conditions"),
        sa.CheckConstraint(
            "condition_type IN "
            "('organisation_type','organisation_verification',"
            "'facility_type','facility_location','industrial_activity',"
            "'material_category','intended_application','quantity_threshold',"
            "'regulatory_jurisdiction','permit_status','effective_date',"
            "'exemption')",
            name="ck_applicability_conditions_condition_type_valid",
        ),
        sa.CheckConstraint(
            "operator IN "
            "('equals','not_equals','in','not_in','greater_than',"
            "'greater_than_or_equal','less_than','less_than_or_equal',"
            "'contains','not_contains','is_null','is_not_null')",
            name="ck_applicability_conditions_operator_valid",
        ),
        sa.CheckConstraint(
            "group_logic IN ('AND','OR')",
            name="ck_applicability_conditions_group_logic_valid",
        ),
        sa.CheckConstraint(
            "condition_group > 0",
            name="ck_applicability_conditions_group_positive",
        ),
    )
    op.create_index(
        "ix_applicability_conditions_rule_id", "applicability_conditions", ["rule_id"]
    )
    op.create_index(
        "ix_applicability_conditions_rule_group",
        "applicability_conditions",
        ["rule_id", "condition_group"],
    )
    op.create_index(
        "ix_applicability_conditions_condition_type",
        "applicability_conditions",
        ["condition_type"],
    )

    # ── applicability_rule_versions ────────────────────────────────────
    op.create_table(
        "applicability_rule_versions",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("rule_id", sa.UUID(as_uuid=True), nullable=False),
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
            ["rule_id"],
            ["applicability_rules.id"],
            name="fk_applicability_rule_versions_rule_id_applicability_rules",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name="fk_applicability_rule_versions_created_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_applicability_rule_versions"),
        sa.UniqueConstraint(
            "rule_id",
            "version_number",
            name="uq_applicability_rule_versions_rule_version",
        ),
        sa.CheckConstraint(
            "version_number > 0",
            name="ck_applicability_rule_versions_version_positive",
        ),
    )
    op.create_index(
        "ix_applicability_rule_versions_rule_id",
        "applicability_rule_versions",
        ["rule_id"],
    )

    # ── applicability_rule_reviews ─────────────────────────────────────
    op.create_table(
        "applicability_rule_reviews",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("rule_id", sa.UUID(as_uuid=True), nullable=False),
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
            ["rule_id"],
            ["applicability_rules.id"],
            name="fk_applicability_rule_reviews_rule_id_applicability_rules",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_user_id"],
            ["users.id"],
            name="fk_applicability_rule_reviews_reviewer_user_id_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_applicability_rule_reviews"),
        sa.CheckConstraint(
            "decision IN ('approved','rejected','review_required')",
            name="ck_applicability_rule_reviews_decision_valid",
        ),
    )
    op.create_index(
        "ix_applicability_rule_reviews_rule_id",
        "applicability_rule_reviews",
        ["rule_id"],
    )
    op.create_index(
        "ix_applicability_rule_reviews_reviewer",
        "applicability_rule_reviews",
        ["reviewer_user_id"],
    )

    # ── Row-level security (defence in depth) ──────────────────────────
    # applicability_rules carries organisation_id directly. applicability_conditions
    # is transitively scoped via its rule and relies on application-layer
    # scoping plus the parent table's RLS (mirroring the policy_clause_versions /
    # extraction_reviews pattern in migration 0025).
    for table in ("applicability_rules",):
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
    for table in ("applicability_rules",):
        op.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("applicability_rule_reviews")
    op.drop_table("applicability_rule_versions")
    op.drop_table("applicability_conditions")
    op.drop_table("applicability_rules")
