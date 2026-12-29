"""Pydantic v2 schemas for Milestone 8C: AI/ML Policy Intelligence.

Covers model registry, dataset versions, evaluation results, policy
embeddings, retrieval queries and RAG request/response.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _uuid_str(value: UUID | None) -> str | None:
    return str(value) if value is not None else None


# ─────────────────────────────────────────────────────────────────────────────
# Model registry schemas
# ─────────────────────────────────────────────────────────────────────────────


class ModelRegistryBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_name: str = Field(min_length=1, max_length=128)
    model_version: str = Field(min_length=1, max_length=64)
    model_type: str = Field(min_length=1, max_length=32)
    description: str | None = None
    dataset_version_id: UUID | None = None
    evaluation_config: dict[str, Any] = Field(default_factory=dict)
    artefact_hash: str | None = Field(default=None, max_length=64)
    artefact_path: str | None = Field(default=None, max_length=512)
    deployment_status: str = Field(default="candidate", max_length=32)
    approval_status: str = Field(default="candidate", max_length=32)
    known_limitations: str | None = None
    organisation_id: UUID | None = None


class ModelRegistryCreate(ModelRegistryBase):
    """Schema for registering an ML model."""


class ModelRegistryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str | None = None
    dataset_version_id: UUID | None = None
    evaluation_config: dict[str, Any] | None = None
    artefact_hash: str | None = Field(default=None, max_length=64)
    artefact_path: str | None = Field(default=None, max_length=512)
    deployment_status: str | None = Field(default=None, max_length=32)
    approval_status: str | None = Field(default=None, max_length=32)
    known_limitations: str | None = None


class ModelRegistryRead(BaseModel):
    id: str
    model_name: str
    model_version: str
    model_type: str
    description: str | None
    dataset_version_id: str | None
    evaluation_config: dict[str, Any]
    artefact_hash: str | None
    artefact_path: str | None
    deployment_status: str
    approval_status: str
    known_limitations: str | None
    organisation_id: str | None
    is_approved: bool
    created_at: str
    updated_at: str


def serialize_model(model: Any) -> ModelRegistryRead:
    return ModelRegistryRead(
        id=str(model.id),
        model_name=model.model_name,
        model_version=model.model_version,
        model_type=model.model_type,
        description=model.description,
        dataset_version_id=_uuid_str(model.dataset_version_id),
        evaluation_config=model.evaluation_config or {},
        artefact_hash=model.artefact_hash,
        artefact_path=model.artefact_path,
        deployment_status=model.deployment_status,
        approval_status=model.approval_status,
        known_limitations=model.known_limitations,
        organisation_id=_uuid_str(model.organisation_id),
        is_approved=model.is_approved,
        created_at=_iso(model.created_at) or "",
        updated_at=_iso(model.updated_at) or "",
    )


class ModelApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approval_status: str = Field(
        description="candidate | evaluated | approved | deprecated | retired"
    )


# ─────────────────────────────────────────────────────────────────────────────
# Dataset version schemas
# ─────────────────────────────────────────────────────────────────────────────


class DatasetVersionBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_name: str = Field(min_length=1, max_length=128)
    version: str = Field(min_length=1, max_length=64)
    description: str | None = None
    task_definition: str | None = None
    row_count: int = Field(default=0, ge=0)
    train_val_test_split: dict[str, Any] = Field(default_factory=dict)
    quality_notes: str | None = None
    legal_reviewed: bool = False
    organisation_id: UUID | None = None


class DatasetVersionCreate(DatasetVersionBase):
    """Schema for creating a dataset version."""


class DatasetVersionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str | None = None
    task_definition: str | None = None
    row_count: int | None = Field(default=None, ge=0)
    train_val_test_split: dict[str, Any] | None = None
    quality_notes: str | None = None
    legal_reviewed: bool | None = None


class DatasetVersionRead(BaseModel):
    id: str
    dataset_name: str
    version: str
    description: str | None
    task_definition: str | None
    row_count: int
    train_val_test_split: dict[str, Any]
    quality_notes: str | None
    legal_reviewed: bool
    organisation_id: str | None
    created_at: str
    updated_at: str


def serialize_dataset(dataset: Any) -> DatasetVersionRead:
    return DatasetVersionRead(
        id=str(dataset.id),
        dataset_name=dataset.dataset_name,
        version=dataset.version,
        description=dataset.description,
        task_definition=dataset.task_definition,
        row_count=dataset.row_count,
        train_val_test_split=dataset.train_val_test_split or {},
        quality_notes=dataset.quality_notes,
        legal_reviewed=dataset.legal_reviewed,
        organisation_id=_uuid_str(dataset.organisation_id),
        created_at=_iso(dataset.created_at) or "",
        updated_at=_iso(dataset.updated_at) or "",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Evaluation result schemas
# ─────────────────────────────────────────────────────────────────────────────


class EvaluationResultBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_id: UUID
    dataset_version_id: UUID
    evaluation_config: dict[str, Any] = Field(default_factory=dict)
    metrics: dict[str, Any] = Field(default_factory=dict)
    human_correction_rate: float | None = None
    hallucination_rate: float | None = None
    unsupported_claim_rate: float | None = None
    citation_correctness: float | None = None
    approval_status: str = Field(default="pending", max_length=32)
    review_notes: str | None = None


class EvaluationResultCreate(EvaluationResultBase):
    """Schema for creating an evaluation result."""


class EvaluationResultUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metrics: dict[str, Any] | None = None
    human_correction_rate: float | None = None
    hallucination_rate: float | None = None
    unsupported_claim_rate: float | None = None
    citation_correctness: float | None = None
    approval_status: str | None = Field(default=None, max_length=32)
    review_notes: str | None = None


class EvaluationResultRead(BaseModel):
    id: str
    model_id: str
    dataset_version_id: str
    evaluation_config: dict[str, Any]
    metrics: dict[str, Any]
    human_correction_rate: float | None
    hallucination_rate: float | None
    unsupported_claim_rate: float | None
    citation_correctness: float | None
    approval_status: str
    reviewed_by_user_id: str | None
    reviewed_at: str | None
    review_notes: str | None
    created_at: str
    updated_at: str


def serialize_evaluation(evaluation: Any) -> EvaluationResultRead:
    return EvaluationResultRead(
        id=str(evaluation.id),
        model_id=str(evaluation.model_id),
        dataset_version_id=str(evaluation.dataset_version_id),
        evaluation_config=evaluation.evaluation_config or {},
        metrics=evaluation.metrics or {},
        human_correction_rate=evaluation.human_correction_rate,
        hallucination_rate=evaluation.hallucination_rate,
        unsupported_claim_rate=evaluation.unsupported_claim_rate,
        citation_correctness=evaluation.citation_correctness,
        approval_status=evaluation.approval_status,
        reviewed_by_user_id=_uuid_str(evaluation.reviewed_by_user_id),
        reviewed_at=_iso(evaluation.reviewed_at),
        review_notes=evaluation.review_notes,
        created_at=_iso(evaluation.created_at) or "",
        updated_at=_iso(evaluation.updated_at) or "",
    )


class EvaluationApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approval_status: str = Field(
        description="pending | evaluated | approved | deprecated | retired"
    )


# ─────────────────────────────────────────────────────────────────────────────
# Policy embedding schemas
# ─────────────────────────────────────────────────────────────────────────────


class PolicyEmbeddingRead(BaseModel):
    id: str
    clause_id: str | None
    document_id: str | None
    document_version_id: str | None
    model_id: str | None
    embedding_dim: int
    chunk_text: str | None
    chunk_index: int
    page_number: int | None
    section_heading: str | None
    organisation_id: str | None
    created_at: str


def serialize_embedding(embedding: Any) -> PolicyEmbeddingRead:
    return PolicyEmbeddingRead(
        id=str(embedding.id),
        clause_id=_uuid_str(embedding.clause_id),
        document_id=_uuid_str(embedding.document_id),
        document_version_id=_uuid_str(embedding.document_version_id),
        model_id=_uuid_str(embedding.model_id),
        embedding_dim=embedding.embedding_dim,
        chunk_text=embedding.chunk_text,
        chunk_index=embedding.chunk_index,
        page_number=embedding.page_number,
        section_heading=embedding.section_heading,
        organisation_id=_uuid_str(embedding.organisation_id),
        created_at=_iso(embedding.created_at) or "",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Retrieval query schemas
# ─────────────────────────────────────────────────────────────────────────────


class RetrievalQueryRead(BaseModel):
    id: str
    query_text: str
    query_type: str
    results_count: int
    latency_ms: int | None
    metadata: dict[str, Any]
    created_at: str


def serialize_retrieval_query(query: Any) -> RetrievalQueryRead:
    return RetrievalQueryRead(
        id=str(query.id),
        query_text=query.query_text,
        query_type=query.query_type,
        results_count=query.results_count,
        latency_ms=query.latency_ms,
        metadata=query.query_metadata or {},
        created_at=_iso(query.created_at) or "",
    )


# ─────────────────────────────────────────────────────────────────────────────
# RAG request/response schemas
# ─────────────────────────────────────────────────────────────────────────────


class RagQuestionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=2000)
    search_type: str = Field(default="hybrid", max_length=32)
    limit: int = Field(default=10, ge=1, le=50)
    jurisdiction: str | None = None
    document_type: str | None = None


class RagCitation(BaseModel):
    clause_id: str | None
    clause_reference: str | None
    clause_text: str | None
    document_id: str | None
    document_title: str | None
    page_number: int | None
    section_heading: str | None
    score: float | None
    source: str  # fulltext | semantic | hybrid


class RagAnswerResponse(BaseModel):
    question: str
    answer: str
    citations: list[RagCitation]
    missing_information: list[str]
    is_authoritative: bool
    search_type: str
    engine_version: str = "1.0.0"


# ─────────────────────────────────────────────────────────────────────────────
# Embedding index request
# ─────────────────────────────────────────────────────────────────────────────


class EmbeddingIndexRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    clause_id: UUID
    model_id: UUID | None = None
    embedding_dim: int = Field(default=384, ge=1)
    chunks: list[dict[str, Any]] = Field(default_factory=list)
