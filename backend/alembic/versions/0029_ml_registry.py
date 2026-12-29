"""ML model registry, dataset versions and evaluation results (Phase 8, Milestone 8C).

Adds:

- model_registry: tracked ML models with name, version, type, artefact hash,
  deployment and approval status, known limitations.
- dataset_versions: versioned labelled datasets used for training / evaluation.
- evaluation_results: repeatable evaluation metrics per model/dataset
  (recall@K, MRR, citation correctness, hallucination rate, etc.).
- policy_embeddings: stored clause-level embeddings (JSONB vector) for
  semantic retrieval fallback when pgvector is unavailable.
- retrieval_queries: search history for retrieval quality monitoring.

No LLM is used to make authoritative compliance decisions; retrieval only
suggests and the deterministic policy engine decides.

Revision: 0029_ml_registry
Down revision: 0028_compliance_profiles
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0029_ml_registry"
down_revision: str | None = "0028_compliance_profiles"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MODEL_TYPE_VALUES = (
    "embedding",
    "classifier",
    "ner",
    "reranker",
    "extraction",
    "other",
)

MODEL_STATUS_VALUES = ("candidate", "evaluated", "approved", "deprecated", "retired")

EVALUATION_METRIC_KEYS = (
    "recall_at_k",
    "mrr",
    "citation_correctness",
    "retrieval_relevance",
    "version_accuracy",
    "latency_ms",
    "human_correction_rate",
    "hallucination_rate",
    "unsupported_claim_rate",
    "approval_status",
)


def upgrade() -> None:
    # ── dataset_versions ───────────────────────────────────────────────
    op.create_table(
        "dataset_versions",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("dataset_name", sa.String(length=128), nullable=False),
        sa.Column("version", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("task_definition", sa.Text(), nullable=True),
        sa.Column(
            "row_count", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column(
            "train_val_test_split",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("quality_notes", sa.Text(), nullable=True),
        sa.Column(
            "legal_reviewed",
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
            name="fk_datasetver_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_dataset_versions"),
        sa.UniqueConstraint(
            "dataset_name",
            "version",
            "organisation_id",
            name="uq_dataset_versions_name_version_org",
        ),
        sa.CheckConstraint(
            "row_count >= 0",
            name="ck_dataset_versions_row_count_non_negative",
        ),
        sa.CheckConstraint(
            "length(trim(dataset_name)) > 0",
            name="ck_dataset_versions_name_not_blank",
        ),
    )
    op.create_index(
        "ix_dataset_versions_organisation_id", "dataset_versions", ["organisation_id"]
    )
    op.create_index("ix_dataset_versions_name", "dataset_versions", ["dataset_name"])

    # ── model_registry ─────────────────────────────────────────────────
    op.create_table(
        "model_registry",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("model_name", sa.String(length=128), nullable=False),
        sa.Column("model_version", sa.String(length=64), nullable=False),
        sa.Column("model_type", sa.String(length=32), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("dataset_version_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "evaluation_config",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "evaluation_metrics",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("artefact_hash", sa.String(length=64), nullable=True),
        sa.Column("artefact_path", sa.String(length=512), nullable=True),
        sa.Column(
            "deployment_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'candidate'"),
        ),
        sa.Column(
            "approval_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'candidate'"),
        ),
        sa.Column("known_limitations", sa.Text(), nullable=True),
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
            name="fk_modelreg_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["dataset_version_id"],
            ["dataset_versions.id"],
            name="fk_modelreg_dataset_dataset_versions",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_model_registry"),
        sa.UniqueConstraint(
            "model_name",
            "model_version",
            "organisation_id",
            name="uq_model_registry_name_version_org",
        ),
        sa.CheckConstraint(
            "model_type IN "
            "('embedding','classifier','ner','reranker','extraction','other')",
            name="ck_model_registry_model_type_valid",
        ),
        sa.CheckConstraint(
            "deployment_status IN ('candidate','evaluated','approved',"
            "'deprecated','retired')",
            name="ck_model_registry_deployment_status_valid",
        ),
        sa.CheckConstraint(
            "approval_status IN ('candidate','evaluated','approved',"
            "'deprecated','retired')",
            name="ck_model_registry_approval_status_valid",
        ),
        sa.CheckConstraint(
            "length(trim(model_name)) > 0",
            name="ck_model_registry_name_not_blank",
        ),
        sa.CheckConstraint(
            "length(trim(model_version)) > 0",
            name="ck_model_registry_version_not_blank",
        ),
    )
    op.create_index(
        "ix_model_registry_organisation_id", "model_registry", ["organisation_id"]
    )
    op.create_index("ix_model_registry_name", "model_registry", ["model_name"])
    op.create_index("ix_model_registry_type", "model_registry", ["model_type"])
    op.create_index(
        "ix_model_registry_deployment", "model_registry", ["deployment_status"]
    )
    op.create_index("ix_model_registry_approval", "model_registry", ["approval_status"])

    # ── evaluation_results ─────────────────────────────────────────────
    op.create_table(
        "evaluation_results",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("model_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_version_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "evaluation_config",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "metrics",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("human_correction_rate", sa.Float(), nullable=True),
        sa.Column("hallucination_rate", sa.Float(), nullable=True),
        sa.Column("unsupported_claim_rate", sa.Float(), nullable=True),
        sa.Column("citation_correctness", sa.Float(), nullable=True),
        sa.Column(
            "approval_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
        sa.Column("reviewed_by_user_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["model_id"],
            ["model_registry.id"],
            name="fk_evalres_model_model_registry",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["dataset_version_id"],
            ["dataset_versions.id"],
            name="fk_evalres_dataset_dataset_versions",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by_user_id"],
            ["users.id"],
            name="fk_evalres_reviewer_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_evaluation_results"),
    )
    op.create_index(
        "ix_evaluation_results_model_id", "evaluation_results", ["model_id"]
    )
    op.create_index(
        "ix_evaluation_results_dataset_version",
        "evaluation_results",
        ["dataset_version_id"],
    )
    op.create_index(
        "ix_evaluation_results_approval", "evaluation_results", ["approval_status"]
    )

    # ── policy_embeddings ──────────────────────────────────────────────
    op.create_table(
        "policy_embeddings",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("clause_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("document_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("document_version_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("model_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "embedding",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "embedding_dim", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column("chunk_text", sa.Text(), nullable=True),
        sa.Column(
            "chunk_index", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("section_heading", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_pol_emb_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["clause_id"],
            ["policy_clauses.id"],
            name="fk_pol_emb_clause_policy_clauses",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["policy_documents.id"],
            name="fk_pol_emb_doc_policy_documents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["document_version_id"],
            ["policy_document_versions.id"],
            name="fk_pol_emb_docver_policy_document_versions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["model_id"],
            ["model_registry.id"],
            name="fk_pol_emb_model_model_registry",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_policy_embeddings"),
        sa.CheckConstraint(
            "embedding_dim > 0",
            name="ck_policy_embeddings_dim_positive",
        ),
        sa.CheckConstraint(
            "chunk_index >= 0",
            name="ck_policy_embeddings_chunk_non_negative",
        ),
    )
    op.create_index(
        "ix_policy_embeddings_organisation_id", "policy_embeddings", ["organisation_id"]
    )
    op.create_index(
        "ix_policy_embeddings_clause_id", "policy_embeddings", ["clause_id"]
    )
    op.create_index(
        "ix_policy_embeddings_document_id", "policy_embeddings", ["document_id"]
    )
    op.create_index("ix_policy_embeddings_model_id", "policy_embeddings", ["model_id"])

    # ── retrieval_queries ──────────────────────────────────────────────
    op.create_table(
        "retrieval_queries",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("query_text", sa.Text(), nullable=False),
        sa.Column(
            "query_type",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'semantic'"),
        ),
        sa.Column(
            "results_count", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column(
            "metadata",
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
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_retquery_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_retrieval_queries"),
        sa.CheckConstraint(
            "query_type IN ('semantic','fulltext','hybrid','metadata')",
            name="ck_retrieval_queries_query_type_valid",
        ),
        sa.CheckConstraint(
            "length(trim(query_text)) > 0",
            name="ck_retrieval_queries_query_not_blank",
        ),
    )
    op.create_index(
        "ix_retrieval_queries_organisation_id", "retrieval_queries", ["organisation_id"]
    )
    op.create_index(
        "ix_retrieval_queries_created_at", "retrieval_queries", ["created_at"]
    )

    # ── Row-level security (defence in depth) ──────────────────────────
    for table in (
        "model_registry",
        "dataset_versions",
        "policy_embeddings",
        "retrieval_queries",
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
        "model_registry",
        "dataset_versions",
        "policy_embeddings",
        "retrieval_queries",
    ):
        op.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("retrieval_queries")
    op.drop_table("policy_embeddings")
    op.drop_table("evaluation_results")
    op.drop_table("model_registry")
    op.drop_table("dataset_versions")
