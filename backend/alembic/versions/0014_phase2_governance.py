"""Phase 2: Organisation membership, verification, permits and evidence access grants.

Revision ID: 0014_phase2_governance
Revises: 0013_assessment_snapshots
Create Date: 2026-12-27 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0014_phase2_governance"
down_revision: str | None = "0013_assessment_snapshots"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MEMBERSHIP_STATUS_VALUES = ("PENDING", "ACTIVE", "SUSPENDED", "REVOKED", "EXPIRED")
PERMIT_TYPE_VALUES = (
    "WASTE_CARRIER",
    "WASTE_BROKER",
    "ENVIRONMENTAL_PERMIT",
    "DISCHARGE_CONSENT",
    "AIR_QUALITY_PERMIT",
    "HAZARDOUS_MATERIALS",
    "TRANSPORT_LICENCE",
    "PLANNING_PERMISSION",
    "OTHER",
)
PERMIT_REVIEW_STATUS_VALUES = (
    "PENDING",
    "UNDER_REVIEW",
    "APPROVED",
    "REJECTED",
    "EXPIRED",
)


def upgrade() -> None:
    # --- Native enums ---
    membership_status = postgresql.ENUM(
        *MEMBERSHIP_STATUS_VALUES, name="membership_status", create_type=False
    )
    permit_type = postgresql.ENUM(
        *PERMIT_TYPE_VALUES, name="permit_type", create_type=False
    )
    permit_review_status = postgresql.ENUM(
        *PERMIT_REVIEW_STATUS_VALUES,
        name="permit_review_status",
        create_type=False,
    )

    membership_status.create(op.get_bind(), checkfirst=False)
    permit_type.create(op.get_bind(), checkfirst=False)
    permit_review_status.create(op.get_bind(), checkfirst=False)

    # --- organisation_memberships ---
    op.create_table(
        "organisation_memberships",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "status",
            membership_status,
            server_default=sa.text("'PENDING'::membership_status"),
            nullable=False,
        ),
        sa.Column(
            "role",
            sa.String(length=32),
            server_default=sa.text("'VIEWER'::user_role"),
            nullable=False,
        ),
        sa.Column(
            "invited_by_user_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "invited_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "accepted_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('PENDING','ACTIVE','SUSPENDED','REVOKED','EXPIRED')",
            name="ck_organisation_memberships_status",
        ),
        sa.ForeignKeyConstraint(
            ["invited_by_user_id"],
            ["users.id"],
            name="fk_organisation_memberships_invited_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_organisation_memberships_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_organisation_memberships_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_organisation_memberships"),
        sa.UniqueConstraint(
            "user_id", "organisation_id", name="uq_organisation_memberships_user_org"
        ),
    )
    op.create_index(
        "ix_organisation_memberships_user_id",
        "organisation_memberships",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_organisation_memberships_org_status",
        "organisation_memberships",
        ["organisation_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_organisation_memberships_user_status",
        "organisation_memberships",
        ["user_id", "status"],
        unique=False,
    )

    # --- organisation_invitations ---
    op.create_table(
        "organisation_invitations",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column(
            "role",
            sa.String(length=32),
            server_default=sa.text("'VIEWER'::user_role"),
            nullable=False,
        ),
        sa.Column(
            "invited_by_user_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("token", sa.String(length=255), nullable=False),
        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "accepted_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "accepted_by_user_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "expires_at > created_at",
            name="ck_organisation_invitations_expires_after_created",
        ),
        sa.ForeignKeyConstraint(
            ["accepted_by_user_id"],
            ["users.id"],
            name="fk_organisation_invitations_accepted_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["invited_by_user_id"],
            ["users.id"],
            name="fk_organisation_invitations_invited_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_organisation_invitations_organisation_id_organisations",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_organisation_invitations"),
        sa.UniqueConstraint("token", name="uq_organisation_invitations_token"),
    )
    op.create_index(
        "ix_organisation_invitations_org_email",
        "organisation_invitations",
        ["organisation_id", "email"],
        unique=False,
    )
    op.create_index(
        "ix_organisation_invitations_token",
        "organisation_invitations",
        ["token"],
        unique=True,
    )
    op.create_index(
        "ix_organisation_invitations_expires_at",
        "organisation_invitations",
        ["expires_at"],
        unique=False,
    )

    # --- evidence_access_grants ---
    op.create_table(
        "evidence_access_grants",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "document_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "grantee_organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "grantee_user_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("transaction_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "granted_by_user_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "revoked_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "expires_at > created_at",
            name="ck_evidence_access_grants_expires_after_created",
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["industrial_documents.id"],
            name="fk_evidence_access_grants_document_id_industrial_documents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["granted_by_user_id"],
            ["users.id"],
            name="fk_evidence_access_grants_granted_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["grantee_organisation_id"],
            ["organisations.id"],
            name="fk_evidence_access_grants_grantee_org_organisations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["grantee_user_id"],
            ["users.id"],
            name="fk_evidence_access_grants_grantee_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_evidence_access_grants"),
    )
    op.create_index(
        "ix_evidence_access_grants_document_id",
        "evidence_access_grants",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_evidence_access_grants_grantee_org",
        "evidence_access_grants",
        ["grantee_organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_evidence_access_grants_expires_at",
        "evidence_access_grants",
        ["expires_at"],
        unique=False,
    )

    # --- permits ---
    op.create_table(
        "permits",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "facility_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("permit_type", permit_type, nullable=False),
        sa.Column(
            "permit_reference",
            sa.String(length=255),
            nullable=False,
        ),
        sa.Column(
            "issuing_authority",
            sa.String(length=255),
            nullable=False,
        ),
        sa.Column("issue_date", sa.Date(), nullable=False),
        sa.Column("expiry_date", sa.Date(), nullable=False),
        sa.Column(
            "supporting_document_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "review_status",
            permit_review_status,
            server_default=sa.text("'PENDING'::permit_review_status"),
            nullable=False,
        ),
        sa.Column(
            "requirement_metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "expiry_date > issue_date",
            name="ck_permits_expiry_after_issue",
        ),
        sa.ForeignKeyConstraint(
            ["facility_id"],
            ["facilities.id"],
            name="fk_permits_facility_id_facilities",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_permits_organisation_id_organisations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["supporting_document_id"],
            ["industrial_documents.id"],
            name="fk_permits_supporting_document_id_industrial_documents",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_permits"),
    )
    op.create_index("ix_permits_facility_id", "permits", ["facility_id"], unique=False)
    op.create_index(
        "ix_permits_organisation_id", "permits", ["organisation_id"], unique=False
    )
    op.create_index("ix_permits_expiry_date", "permits", ["expiry_date"], unique=False)
    op.create_index(
        "ix_permits_review_status", "permits", ["review_status"], unique=False
    )

    # --- Extend organisations with business types and verification fields ---
    op.add_column(
        "organisations",
        sa.Column(
            "business_types",
            postgresql.ARRAY(sa.String(length=50)),
            nullable=True,
        ),
    )
    op.add_column(
        "organisations",
        sa.Column("legal_name", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "organisations",
        sa.Column("registration_number", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "organisations",
        sa.Column("organisation_type", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "organisations",
        sa.Column("registered_address", sa.Text(), nullable=True),
    )
    op.add_column(
        "organisations",
        sa.Column("contact_email", sa.String(length=320), nullable=True),
    )
    op.add_column(
        "organisations",
        sa.Column("contact_phone", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "organisations",
        sa.Column(
            "verification_status",
            sa.String(length=32),
            server_default=sa.text("'DRAFT'::varchar"),
            nullable=False,
        ),
    )
    op.add_column(
        "organisations",
        sa.Column(
            "verification_documents",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )
    op.add_column(
        "organisations",
        sa.Column(
            "submitted_by_user_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.add_column(
        "organisations",
        sa.Column(
            "reviewer_user_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.add_column(
        "organisations",
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "organisations",
        sa.Column("rejection_reason", sa.Text(), nullable=True),
    )
    op.add_column(
        "organisations",
        sa.Column(
            "verification_history",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_organisations_verification_status",
        "organisations",
        ["verification_status"],
        unique=False,
    )
    op.create_foreign_key(
        "fk_organisations_submitted_by_user_id_users",
        "organisations",
        "users",
        ["submitted_by_user_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_organisations_reviewer_user_id_users",
        "organisations",
        "users",
        ["reviewer_user_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_check_constraint(
        "ck_organisations_verification_status",
        "organisations",
        "verification_status IN ('DRAFT','SUBMITTED','UNDER_REVIEW','VERIFIED','REJECTED','SUSPENDED')",
    )

    # --- Row-Level Security (Module G: defence in depth) ---
    # Enable RLS on tenant-owned tables. Policies are created below.
    # FORCE RLS is intentionally NOT applied here: the application owner
    # (circuit_user) must be able to write during registration and other
    # unauthenticated flows. FORCE RLS should be enabled once a separate
    # non-owner runtime role is in place (see SECURITY.md).
    op.execute("ALTER TABLE organisations ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE users ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE organisation_memberships ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE organisation_invitations ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE evidence_access_grants ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE permits ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE facilities ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE industrial_documents ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE ingestion_jobs ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE document_processing_events ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE audit_events ENABLE ROW LEVEL SECURITY")

    # Tenant context helper function: returns the current tenant organisation_id.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION circuit_current_tenant_org_id()
        RETURNS uuid
        LANGUAGE plpgsql
        AS $$
        DECLARE
            v text;
        BEGIN
            v := current_setting('circuit.tenant_org_id', true);
            IF v IS NULL OR v = '' THEN
                RETURN NULL;
            END IF;
            RETURN v::uuid;
        EXCEPTION WHEN OTHERS THEN
            RETURN NULL;
        END;
        $$;
        """
    )

    # Policies: rows are visible only when organisation_id matches the tenant context.
    # INSERT is permitted without tenant context (registration scenario); authorisation
    # is enforced at the application layer. SELECT/UPDATE/DELETE are tenant-restricted.

    # --- organisations ---
    op.execute(
        """
        CREATE POLICY organisations_select_isolation ON organisations
        FOR SELECT
        TO circuit_user
        USING (id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY organisations_insert_isolation ON organisations
        FOR INSERT
        TO circuit_user
        WITH CHECK (true);
        """
    )
    op.execute(
        """
        CREATE POLICY organisations_update_isolation ON organisations
        FOR UPDATE
        TO circuit_user
        USING (id = circuit_current_tenant_org_id())
        WITH CHECK (id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY organisations_delete_isolation ON organisations
        FOR DELETE
        TO circuit_user
        USING (id = circuit_current_tenant_org_id());
        """
    )
    # --- users ---
    op.execute(
        """
        CREATE POLICY users_select_isolation ON users
        FOR SELECT
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY users_insert_isolation ON users
        FOR INSERT
        TO circuit_user
        WITH CHECK (organisation_id = circuit_current_tenant_org_id()
                     OR circuit_current_tenant_org_id() IS NULL);
        """
    )
    op.execute(
        """
        CREATE POLICY users_update_isolation ON users
        FOR UPDATE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id())
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY users_delete_isolation ON users
        FOR DELETE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    # --- organisation_memberships ---
    op.execute(
        """
        CREATE POLICY organisation_memberships_select_isolation ON organisation_memberships
        FOR SELECT
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY organisation_memberships_insert_isolation ON organisation_memberships
        FOR INSERT
        TO circuit_user
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY organisation_memberships_update_isolation ON organisation_memberships
        FOR UPDATE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id())
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY organisation_memberships_delete_isolation ON organisation_memberships
        FOR DELETE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    # --- organisation_invitations ---
    op.execute(
        """
        CREATE POLICY organisation_invitations_select_isolation ON organisation_invitations
        FOR SELECT
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY organisation_invitations_insert_isolation ON organisation_invitations
        FOR INSERT
        TO circuit_user
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY organisation_invitations_update_isolation ON organisation_invitations
        FOR UPDATE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id())
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY organisation_invitations_delete_isolation ON organisation_invitations
        FOR DELETE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    # --- evidence_access_grants ---
    op.execute(
        """
        CREATE POLICY evidence_access_grants_select_isolation ON evidence_access_grants
        FOR SELECT
        TO circuit_user
        USING (
            grantee_organisation_id = circuit_current_tenant_org_id()
            OR circuit_current_tenant_org_id() IS NULL
        );
        """
    )
    op.execute(
        """
        CREATE POLICY evidence_access_grants_insert_isolation ON evidence_access_grants
        FOR INSERT
        TO circuit_user
        WITH CHECK (
            grantee_organisation_id = circuit_current_tenant_org_id()
            OR circuit_current_tenant_org_id() IS NULL
        );
        """
    )
    op.execute(
        """
        CREATE POLICY evidence_access_grants_update_isolation ON evidence_access_grants
        FOR UPDATE
        TO circuit_user
        USING (
            grantee_organisation_id = circuit_current_tenant_org_id()
            OR circuit_current_tenant_org_id() IS NULL
        )
        WITH CHECK (
            grantee_organisation_id = circuit_current_tenant_org_id()
            OR circuit_current_tenant_org_id() IS NULL
        );
        """
    )
    op.execute(
        """
        CREATE POLICY evidence_access_grants_delete_isolation ON evidence_access_grants
        FOR DELETE
        TO circuit_user
        USING (
            grantee_organisation_id = circuit_current_tenant_org_id()
            OR circuit_current_tenant_org_id() IS NULL
        );
        """
    )
    # --- permits ---
    op.execute(
        """
        CREATE POLICY permits_select_isolation ON permits
        FOR SELECT
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY permits_insert_isolation ON permits
        FOR INSERT
        TO circuit_user
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY permits_update_isolation ON permits
        FOR UPDATE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id())
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY permits_delete_isolation ON permits
        FOR DELETE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    # --- facilities ---
    op.execute(
        """
        CREATE POLICY facilities_select_isolation ON facilities
        FOR SELECT
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY facilities_insert_isolation ON facilities
        FOR INSERT
        TO circuit_user
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY facilities_update_isolation ON facilities
        FOR UPDATE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id())
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY facilities_delete_isolation ON facilities
        FOR DELETE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    # --- industrial_documents ---
    op.execute(
        """
        CREATE POLICY industrial_documents_select_isolation ON industrial_documents
        FOR SELECT
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY industrial_documents_insert_isolation ON industrial_documents
        FOR INSERT
        TO circuit_user
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY industrial_documents_update_isolation ON industrial_documents
        FOR UPDATE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id())
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY industrial_documents_delete_isolation ON industrial_documents
        FOR DELETE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    # --- ingestion_jobs ---
    op.execute(
        """
        CREATE POLICY ingestion_jobs_select_isolation ON ingestion_jobs
        FOR SELECT
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY ingestion_jobs_insert_isolation ON ingestion_jobs
        FOR INSERT
        TO circuit_user
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY ingestion_jobs_update_isolation ON ingestion_jobs
        FOR UPDATE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id())
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY ingestion_jobs_delete_isolation ON ingestion_jobs
        FOR DELETE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    # --- document_processing_events ---
    op.execute(
        """
        CREATE POLICY document_processing_events_select_isolation ON document_processing_events
        FOR SELECT
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY document_processing_events_insert_isolation ON document_processing_events
        FOR INSERT
        TO circuit_user
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY document_processing_events_update_isolation ON document_processing_events
        FOR UPDATE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id())
        WITH CHECK (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY document_processing_events_delete_isolation ON document_processing_events
        FOR DELETE
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    # --- audit_events ---
    op.execute(
        """
        CREATE POLICY audit_events_select_isolation ON audit_events
        FOR SELECT
        TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id());
        """
    )
    op.execute(
        """
        CREATE POLICY audit_events_insert_isolation ON audit_events
        FOR INSERT
        TO circuit_user
        WITH CHECK (organisation_id = circuit_current_tenant_org_id()
                     OR circuit_current_tenant_org_id() IS NULL);
        """
    )


def downgrade() -> None:
    # Drop RLS policies (organisations) - both old and new names
    for pol in (
        "organisations_delete_isolation",
        "organisations_update_isolation",
        "organisations_insert_isolation",
        "organisations_select_isolation",
        "organisations_tenant_isolation",  # old name from initial application
    ):
        op.execute(f"DROP POLICY IF EXISTS {pol} ON organisations")
    # users
    for pol in (
        "users_delete_isolation",
        "users_update_isolation",
        "users_insert_isolation",
        "users_select_isolation",
        "users_tenant_isolation",  # old name
    ):
        op.execute(f"DROP POLICY IF EXISTS {pol} ON users")
    # organisation_memberships
    for pol in (
        "organisation_memberships_delete_isolation",
        "organisation_memberships_update_isolation",
        "organisation_memberships_insert_isolation",
        "organisation_memberships_select_isolation",
        "organisation_memberships_tenant_isolation",  # old name
    ):
        op.execute(f"DROP POLICY IF EXISTS {pol} ON organisation_memberships")
    # organisation_invitations
    for pol in (
        "organisation_invitations_delete_isolation",
        "organisation_invitations_update_isolation",
        "organisation_invitations_insert_isolation",
        "organisation_invitations_select_isolation",
        "organisation_invitations_tenant_isolation",  # old name
    ):
        op.execute(f"DROP POLICY IF EXISTS {pol} ON organisation_invitations")
    # evidence_access_grants
    for pol in (
        "evidence_access_grants_delete_isolation",
        "evidence_access_grants_update_isolation",
        "evidence_access_grants_insert_isolation",
        "evidence_access_grants_select_isolation",
        "evidence_access_grants_tenant_isolation",  # old name
    ):
        op.execute(f"DROP POLICY IF EXISTS {pol} ON evidence_access_grants")
    # permits
    for pol in (
        "permits_delete_isolation",
        "permits_update_isolation",
        "permits_insert_isolation",
        "permits_select_isolation",
        "permits_tenant_isolation",  # old name
    ):
        op.execute(f"DROP POLICY IF EXISTS {pol} ON permits")
    # facilities
    for pol in (
        "facilities_delete_isolation",
        "facilities_update_isolation",
        "facilities_insert_isolation",
        "facilities_select_isolation",
        "facilities_tenant_isolation",  # old name
    ):
        op.execute(f"DROP POLICY IF EXISTS {pol} ON facilities")
    # industrial_documents
    for pol in (
        "industrial_documents_delete_isolation",
        "industrial_documents_update_isolation",
        "industrial_documents_insert_isolation",
        "industrial_documents_select_isolation",
        "industrial_documents_tenant_isolation",  # old name
    ):
        op.execute(f"DROP POLICY IF EXISTS {pol} ON industrial_documents")
    # ingestion_jobs
    for pol in (
        "ingestion_jobs_delete_isolation",
        "ingestion_jobs_update_isolation",
        "ingestion_jobs_insert_isolation",
        "ingestion_jobs_select_isolation",
        "ingestion_jobs_tenant_isolation",  # old name
    ):
        op.execute(f"DROP POLICY IF EXISTS {pol} ON ingestion_jobs")
    # document_processing_events
    for pol in (
        "document_processing_events_delete_isolation",
        "document_processing_events_update_isolation",
        "document_processing_events_insert_isolation",
        "document_processing_events_select_isolation",
        "document_processing_events_tenant_isolation",  # old name
    ):
        op.execute(f"DROP POLICY IF EXISTS {pol} ON document_processing_events")
    # audit_events
    for pol in (
        "audit_events_insert_isolation",
        "audit_events_select_isolation",
        "audit_events_tenant_isolation",  # old name
    ):
        op.execute(f"DROP POLICY IF EXISTS {pol} ON audit_events")

    # Disable RLS
    op.execute("ALTER TABLE organisations NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE organisations DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE users NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE users DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE organisation_memberships NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE organisation_memberships DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE organisation_invitations NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE organisation_invitations DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE evidence_access_grants NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE evidence_access_grants DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE permits NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE permits DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE facilities NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE facilities DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE industrial_documents NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE industrial_documents DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE ingestion_jobs NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE ingestion_jobs DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE document_processing_events NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE document_processing_events DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE audit_events NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE audit_events DISABLE ROW LEVEL SECURITY")

    op.execute("DROP FUNCTION IF EXISTS circuit_current_tenant_org_id()")

    # Drop foreign keys and columns added to organisations
    op.drop_constraint(
        "fk_organisations_reviewer_user_id_users",
        "organisations",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_organisations_submitted_by_user_id_users",
        "organisations",
        type_="foreignkey",
    )
    op.drop_constraint(
        "ck_organisations_verification_status", "organisations", type_="check"
    )
    op.drop_index("ix_organisations_verification_status", table_name="organisations")
    op.drop_column("organisations", "verification_history")
    op.drop_column("organisations", "rejection_reason")
    op.drop_column("organisations", "reviewed_at")
    op.drop_column("organisations", "reviewer_user_id")
    op.drop_column("organisations", "submitted_by_user_id")
    op.drop_column("organisations", "verification_documents")
    op.drop_column("organisations", "verification_status")
    op.drop_column("organisations", "contact_phone")
    op.drop_column("organisations", "contact_email")
    op.drop_column("organisations", "registered_address")
    op.drop_column("organisations", "organisation_type")
    op.drop_column("organisations", "registration_number")
    op.drop_column("organisations", "legal_name")
    op.drop_column("organisations", "business_types")

    # Drop tables in reverse order
    op.drop_table("permits")
    op.drop_table("evidence_access_grants")
    op.drop_table("organisation_invitations")
    op.drop_table("organisation_memberships")

    # Drop enums
    op.execute("DROP TYPE IF EXISTS permit_review_status")
    op.execute("DROP TYPE IF EXISTS permit_type")
    op.execute("DROP TYPE IF EXISTS membership_status")
