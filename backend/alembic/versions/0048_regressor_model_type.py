"""Allow registered property regression models.

Revision ID: 0048_regressor_model_type
Revises: 0047_reference_model_opt_in
"""

from alembic import op

revision = "0048_regressor_model_type"
down_revision = "0047_reference_model_opt_in"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint(
        "ck_model_registry_model_type_valid", "model_registry", type_="check"
    )
    op.create_check_constraint(
        "ck_model_registry_model_type_valid",
        "model_registry",
        "model_type IN ('embedding','classifier','anomaly_detector','forecaster','ranker','ner','reranker','extraction','other','regressor')",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_model_registry_model_type_valid", "model_registry", type_="check"
    )
    op.create_check_constraint(
        "ck_model_registry_model_type_valid",
        "model_registry",
        "model_type IN ('embedding','classifier','ner','reranker','extraction','other')",
    )
