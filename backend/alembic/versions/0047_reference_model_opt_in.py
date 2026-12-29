"""Tenant opt-in pins approved reference model versions.

Revision ID: 0047_reference_model_opt_in
Revises: 0046_ml_updated_at
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0047_reference_model_opt_in"
down_revision = "0046_ml_updated_at"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "reference_model_subscriptions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("model_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("model_version", sa.String(64), nullable=False),
        sa.Column("enabled_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "enabled_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"], ["organisations.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["model_id"], ["model_registry.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["enabled_by_user_id"], ["users.id"], ondelete="RESTRICT"
        ),
        sa.UniqueConstraint("organisation_id", "model_id", name="uq_reference_model_org"),
    )
    op.create_index(
        "ix_reference_model_subscriptions_organisation",
        "reference_model_subscriptions",
        ["organisation_id"],
    )
    op.execute("ALTER TABLE reference_model_subscriptions ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE reference_model_subscriptions FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY reference_model_subscriptions_tenant_select "
        "ON reference_model_subscriptions FOR SELECT "
        "USING (organisation_id = circuit_current_tenant_org_id())"
    )
    for action in ("INSERT", "UPDATE", "DELETE"):
        predicate = "WITH CHECK" if action == "INSERT" else "USING"
        op.execute(
            f"CREATE POLICY reference_model_subscriptions_tenant_{action.lower()} "
            f"ON reference_model_subscriptions FOR {action} "
            f"{predicate} (organisation_id = circuit_current_tenant_org_id())"
        )
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON reference_model_subscriptions "
        "TO circuit_app, circuit_worker"
    )


def downgrade() -> None:
    op.drop_table("reference_model_subscriptions")
