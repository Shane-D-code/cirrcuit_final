"""Regulatory source registry (Phase 8, Milestone 8A).

Adds the regulatory source registry tables:

- regulatory_authorities: issuing authorities (MoEFCC, CPCB, SPCB, e-Gazette,
  BIS, ...). NULL organisation_id marks a global reference authority visible to
  every organisation.
- regulatory_sources: official source websites / document repositories per
  authority, with access terms, rate-limit guidance and reliability scoring.
- policy_documents: registered regulatory documents (Acts, Rules, Gazette
  notifications, amendments, orders, circulars, guidelines, standards, draft
  notifications, permit requirements). Publication date and effective date are
  tracked separately; a later document does not automatically repeal an earlier
  one.
- policy_document_versions: immutable version snapshots per policy document.
- policy_amendments: explicit amendment / supersession relationships between
  policy documents (never inferred from chronology or title).
- policy_ingestion_history: retrieval attempts, timestamps, hashes and outcomes
  for source monitoring / ingestion.

All tenant-owned rows carry organisation_id. RLS is enabled as defence in depth
using the existing circuit.tenant_org_id setting (application-layer scoping
remains the primary enforcement).

Revision: 0024_policy_source_registry
Down revision: 0023_notification_delivery
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0024_policy_source_registry"
down_revision: str | None = "0023_notification_delivery"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DOCUMENT_TYPE_VALUES = (
    "ACT",
    "RULE",
    "GAZETTE_NOTIFICATION",
    "AMENDMENT",
    "GOVERNMENT_ORDER",
    "DIRECTION",
    "CIRCULAR",
    "REGULATORY_GUIDELINE",
    "TECHNICAL_STANDARD",
    "DRAFT_NOTIFICATION",
    "CONSENT_PERMIT_REQUIREMENT",
    "OFFICIAL_ADMINISTRATIVE_PUBLICATION",
)

VERIFICATION_STATUS_VALUES = ("unverified", "verified")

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
    # ── regulatory_authorities ─────────────────────────────────────────
    op.create_table(
        "regulatory_authorities",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("jurisdiction", sa.String(length=100), nullable=True),
        sa.Column("authority_type", sa.String(length=64), nullable=True),
        sa.Column("source_tier", sa.String(length=64), nullable=True),
        sa.Column(
            "verification_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'unverified'"),
        ),
        sa.Column(
            "contact_metadata",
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
            ["organisation_id"],
            ["organisations.id"],
            name="fk_regulatory_authorities_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_regulatory_authorities"),
        sa.CheckConstraint(
            "verification_status IN ('unverified','verified')",
            name="ck_regulatory_authorities_verification_status",
        ),
        sa.UniqueConstraint(
            "name", "organisation_id", name="uq_regulatory_authorities_name_org"
        ),
    )
    op.create_index(
        "ix_regulatory_authorities_name", "regulatory_authorities", ["name"]
    )
    op.create_index(
        "ix_regulatory_authorities_jurisdiction",
        "regulatory_authorities",
        ["jurisdiction"],
    )
    op.create_index(
        "ix_regulatory_authorities_org_status",
        "regulatory_authorities",
        ["organisation_id", "verification_status"],
    )

    # ── regulatory_sources ─────────────────────────────────────────────
    op.create_table(
        "regulatory_sources",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "authority_id",
            sa.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("access_terms", sa.Text(), nullable=True),
        sa.Column("rate_limit_guidance", sa.Text(), nullable=True),
        sa.Column("reliability_score", sa.Float(), nullable=True),
        sa.Column("last_monitored_at", sa.DateTime(timezone=True), nullable=True),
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
            ["authority_id"],
            ["regulatory_authorities.id"],
            name="fk_regulatory_sources_authority_id_regulatory_authorities",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_regulatory_sources"),
        sa.CheckConstraint(
            "length(trim(url)) > 0",
            name="ck_regulatory_sources_url_not_blank",
        ),
    )
    op.create_index(
        "ix_regulatory_sources_authority_id", "regulatory_sources", ["authority_id"]
    )

    # ── policy_documents ───────────────────────────────────────────────
    op.create_table(
        "policy_documents",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("document_id", sa.String(length=128), nullable=False),
        sa.Column("title", sa.String(length=512), nullable=False),
        sa.Column("issuing_authority_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("document_type", sa.String(length=64), nullable=False),
        sa.Column("jurisdiction", sa.String(length=100), nullable=True),
        sa.Column("publication_date", sa.Date(), nullable=True),
        sa.Column("effective_date", sa.Date(), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("sha256_checksum", sa.String(length=64), nullable=True),
        sa.Column("storage_key", sa.String(length=512), nullable=True),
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
        sa.Column("supersedes_document_id", sa.UUID(as_uuid=True), nullable=True),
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
            ["issuing_authority_id"],
            ["regulatory_authorities.id"],
            name="fk_policy_documents_issuing_authority_id_regulatory_authorities",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_policy_documents_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["supersedes_document_id"],
            ["policy_documents.id"],
            name="fk_policy_documents_supersedes_document_id_policy_documents",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_policy_documents"),
        sa.UniqueConstraint(
            "document_id", "organisation_id", name="uq_policy_documents_document_id_org"
        ),
        sa.CheckConstraint(
            "length(trim(document_id)) > 0",
            name="ck_policy_documents_document_id_not_blank",
        ),
        sa.CheckConstraint(
            "length(trim(title)) > 0",
            name="ck_policy_documents_title_not_blank",
        ),
        sa.CheckConstraint(
            "document_type IN "
            "('ACT','RULE','GAZETTE_NOTIFICATION','AMENDMENT',"
            "'GOVERNMENT_ORDER','DIRECTION','CIRCULAR',"
            "'REGULATORY_GUIDELINE','TECHNICAL_STANDARD',"
            "'DRAFT_NOTIFICATION','CONSENT_PERMIT_REQUIREMENT',"
            "'OFFICIAL_ADMINISTRATIVE_PUBLICATION')",
            name="ck_policy_documents_document_type_valid",
        ),
        sa.CheckConstraint(
            "verification_status IN ('unverified','verified')",
            name="ck_policy_documents_verification_status",
        ),
        sa.CheckConstraint(
            "review_status IN "
            "('pending','completed','review_required','approved',"
            "'rejected','superseded','withdrawn')",
            name="ck_policy_documents_review_status",
        ),
        sa.CheckConstraint(
            "(effective_date IS NULL) OR (publication_date IS NULL) "
            "OR (effective_date >= publication_date)",
            name="ck_policy_documents_effective_after_publication",
        ),
    )
    op.create_index(
        "ix_policy_documents_document_id", "policy_documents", ["document_id"]
    )
    op.create_index(
        "ix_policy_documents_issuing_authority_id",
        "policy_documents",
        ["issuing_authority_id"],
    )
    op.create_index(
        "ix_policy_documents_document_type", "policy_documents", ["document_type"]
    )
    op.create_index(
        "ix_policy_documents_jurisdiction", "policy_documents", ["jurisdiction"]
    )
    op.create_index(
        "ix_policy_documents_org_status",
        "policy_documents",
        ["organisation_id", "review_status"],
    )
    op.create_index(
        "ix_policy_documents_org_type",
        "policy_documents",
        ["organisation_id", "document_type"],
    )
    op.create_index(
        "ix_policy_documents_org_effective",
        "policy_documents",
        ["organisation_id", "effective_date"],
    )
    op.create_index(
        "ix_policy_documents_org_sha_active",
        "policy_documents",
        ["organisation_id", "sha256_checksum"],
        postgresql_where=sa.text("sha256_checksum IS NOT NULL"),
    )
    op.create_index(
        "ix_policy_documents_supersedes_document_id",
        "policy_documents",
        ["supersedes_document_id"],
    )

    # ── policy_document_versions ───────────────────────────────────────
    op.create_table(
        "policy_document_versions",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "document_id",
            sa.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "version_number", sa.Integer(), nullable=False, server_default=sa.text("1")
        ),
        sa.Column(
            "snapshot_data",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("effective_period_start", sa.Date(), nullable=True),
        sa.Column("effective_period_end", sa.Date(), nullable=True),
        sa.Column("change_summary", sa.Text(), nullable=True),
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
            name="fk_policy_document_versions_document_id_policy_documents",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_policy_document_versions"),
        sa.UniqueConstraint(
            "document_id",
            "version_number",
            name="uq_policy_document_versions_document_version",
        ),
        sa.CheckConstraint(
            "version_number > 0",
            name="ck_policy_document_versions_version_positive",
        ),
        sa.CheckConstraint(
            "(effective_period_end IS NULL) OR (effective_period_start IS NULL) "
            "OR (effective_period_end >= effective_period_start)",
            name="ck_policy_document_versions_valid_period",
        ),
    )
    op.create_index(
        "ix_policy_document_versions_document_id",
        "policy_document_versions",
        ["document_id"],
    )

    # ── policy_amendments ──────────────────────────────────────────────
    op.create_table(
        "policy_amendments",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("amends_document_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("amended_document_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("amendment_type", sa.String(length=64), nullable=False),
        sa.Column("changed_clauses_summary", sa.Text(), nullable=True),
        sa.Column("legal_significance", sa.Text(), nullable=True),
        sa.Column(
            "reviewer_user_id",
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
            ["amends_document_id"],
            ["policy_documents.id"],
            name="fk_policy_amendments_amends_document_id_policy_documents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["amended_document_id"],
            ["policy_documents.id"],
            name="fk_policy_amendments_amended_document_id_policy_documents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_user_id"],
            ["users.id"],
            name="fk_policy_amendments_reviewer_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_policy_amendments"),
        sa.CheckConstraint(
            "length(trim(amendment_type)) > 0",
            name="ck_policy_amendments_amendment_type_not_blank",
        ),
    )
    op.create_index(
        "ix_policy_amendments_amends", "policy_amendments", ["amends_document_id"]
    )
    op.create_index(
        "ix_policy_amendments_amended", "policy_amendments", ["amended_document_id"]
    )

    # ── policy_ingestion_history ───────────────────────────────────────
    op.create_table(
        "policy_ingestion_history",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column(
            "retrieval_timestamp",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("http_status", sa.Integer(), nullable=True),
        sa.Column("hash_before", sa.String(length=64), nullable=True),
        sa.Column("hash_after", sa.String(length=64), nullable=True),
        sa.Column(
            "success", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["policy_documents.id"],
            name="fk_policy_ingestion_history_document_id_policy_documents",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_policy_ingestion_history"),
        sa.CheckConstraint(
            "length(trim(source_url)) > 0",
            name="ck_policy_ingestion_history_source_url_not_blank",
        ),
    )
    op.create_index(
        "ix_policy_ingestion_history_document_id",
        "policy_ingestion_history",
        ["document_id"],
    )
    op.create_index(
        "ix_policy_ingestion_history_retrieval",
        "policy_ingestion_history",
        ["retrieval_timestamp"],
    )

    # ── Row-level security (defence in depth) ──────────────────────────
    # Application-layer scoping (organisation_id from current_user) is the
    # primary enforcement; RLS below is defence in depth. RLS is applied only
    # to tables that directly carry organisation_id. Transitively-scoped
    # tables (regulatory_sources, policy_document_versions, policy_amendments,
    # policy_ingestion_history) rely on their parent table's RLS plus
    # application-layer scoping. FORCE RLS is intentionally deferred until a
    # non-owner runtime role exists (see docs/ARCHITECTURE.md section 9).
    for table in (
        "regulatory_authorities",
        "policy_documents",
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
        "regulatory_authorities",
        "policy_documents",
    ):
        op.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("policy_ingestion_history")
    op.drop_table("policy_amendments")
    op.drop_table("policy_document_versions")
    op.drop_table("policy_documents")
    op.drop_table("regulatory_sources")
    op.drop_table("regulatory_authorities")
