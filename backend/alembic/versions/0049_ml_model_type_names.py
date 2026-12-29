"""Support current registered ML model type names.

Revision ID: 0049_ml_model_type_names
Revises: 0048_regressor_model_type
"""

from alembic import op

revision = "0049_ml_model_type_names"
down_revision = "0048_regressor_model_type"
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
        "model_type IN ('embedding','classifier','ner','reranker','extraction','other','regressor')",
    )
