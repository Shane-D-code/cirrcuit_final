"""ML model registry, dataset, evaluation and retrieval API endpoints."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.modules.policy.schemas.policy_ml import (
    EmbeddingIndexRequest,
    EvaluationApprovalRequest,
    EvaluationResultCreate,
    EvaluationResultRead,
    ModelApprovalRequest,
    ModelRegistryCreate,
    ModelRegistryRead,
    ModelRegistryUpdate,
    PolicyEmbeddingRead,
    RagAnswerResponse,
    RagCitation,
    RagQuestionRequest,
    serialize_dataset,
    serialize_embedding,
    serialize_evaluation,
    serialize_model,
    serialize_retrieval_query,
)
from app.modules.policy.services import (
    EmbeddingService,
    ModelRegistryService,
    RetrievalService,
)

router = APIRouter(prefix="/policy/ml", tags=["policy-ml"])


# ── services ──────────────────────────────────────────────────────────────


def _model_service(session: DbSession) -> ModelRegistryService:
    return ModelRegistryService(session)


def _embedding_service(session: DbSession) -> EmbeddingService:
    return EmbeddingService(session)


def _retrieval_service(session: DbSession) -> RetrievalService:
    return RetrievalService(session)


# ── Model registry ───────────────────────────────────────────────────────


@router.post(
    "/models",
    response_model=ModelRegistryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register an ML model",
)
def register_model(
    payload: ModelRegistryCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> ModelRegistryRead:
    service = _model_service(session)
    model = service.create_model(
        current_user=current_user,
        model_name=payload.model_name,
        model_version=payload.model_version,
        model_type=payload.model_type,
        description=payload.description,
        dataset_version_id=payload.dataset_version_id,
        evaluation_config=payload.evaluation_config,
        artefact_hash=payload.artefact_hash,
        artefact_path=payload.artefact_path,
        deployment_status=payload.deployment_status,
        approval_status=payload.approval_status,
        known_limitations=payload.known_limitations,
    )
    return serialize_model(model)


@router.get(
    "/models",
    response_model=list[ModelRegistryRead],
    summary="List ML models",
)
def list_models(
    current_user: CurrentUser,
    session: DbSession,
    model_type: str | None = None,
    deployment_status: str | None = None,
    approval_status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[ModelRegistryRead]:
    service = _model_service(session)
    models = service.list_models(
        organisation_id=current_user.organisation_id,
        model_type=model_type,
        deployment_status=deployment_status,
        approval_status=approval_status,
        limit=limit,
        offset=offset,
    )
    return [serialize_model(m) for m in models]


@router.get(
    "/models/{model_id}",
    response_model=ModelRegistryRead,
    summary="Get an ML model",
)
def get_model(
    model_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> ModelRegistryRead:
    service = _model_service(session)
    model = service.get_model(
        organisation_id=current_user.organisation_id,
        model_id=model_id,
    )
    if model is None:
        raise NotFoundError("model_not_found", "Model not found.")
    return serialize_model(model)


@router.patch(
    "/models/{model_id}",
    response_model=ModelRegistryRead,
    summary="Update an ML model",
)
def update_model(
    model_id: UUID,
    payload: ModelRegistryUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> ModelRegistryRead:
    service = _model_service(session)
    model = service.get_model(
        organisation_id=current_user.organisation_id,
        model_id=model_id,
    )
    if model is None:
        raise NotFoundError("model_not_found", "Model not found.")
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if hasattr(model, field) and getattr(model, field) != value:
            setattr(model, field, value)
    from app.services.audit_service import record_audit_event

    record_audit_event(
        session,
        organisation_id=current_user.organisation_id,
        actor_user_id=current_user.id,
        action="policy.model_updated",
        entity_type="model_registry",
        entity_id=model.id,
        metadata={"changed_fields": list(updates.keys())},
    )
    session.commit()
    session.refresh(model)
    return serialize_model(model)


@router.post(
    "/models/{model_id}/approve",
    response_model=ModelRegistryRead,
    summary="Approve / deprecate / retire an ML model",
)
def approve_model(
    model_id: UUID,
    payload: ModelApprovalRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> ModelRegistryRead:
    service = _model_service(session)
    model = service.approve_model(
        current_user=current_user,
        model_id=model_id,
        approval_status=payload.approval_status,
    )
    return serialize_model(model)


# ── Dataset versions ─────────────────────────────────────────────────────


@router.post(
    "/datasets",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Create a dataset version",
)
def create_dataset(
    payload: dict[str, Any],
    current_user: CurrentUser,
    session: DbSession,
) -> dict:
    service = _model_service(session)
    dataset = service.create_dataset(
        current_user=current_user,
        dataset_name=payload.get("dataset_name", ""),
        version=payload.get("version", "1.0"),
        description=payload.get("description"),
        task_definition=payload.get("task_definition"),
        row_count=payload.get("row_count", 0),
        train_val_test_split=payload.get("train_val_test_split"),
        quality_notes=payload.get("quality_notes"),
        legal_reviewed=payload.get("legal_reviewed", False),
    )
    return serialize_dataset(dataset).model_dump()


@router.get(
    "/datasets",
    response_model=list[dict],
    summary="List dataset versions",
)
def list_datasets(
    current_user: CurrentUser,
    session: DbSession,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[dict]:
    service = _model_service(session)
    datasets = service.list_datasets(
        organisation_id=current_user.organisation_id,
        limit=limit,
        offset=offset,
    )
    return [serialize_dataset(d).model_dump() for d in datasets]


# ── Evaluations ──────────────────────────────────────────────────────────


@router.post(
    "/evaluations",
    response_model=EvaluationResultRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an evaluation result",
)
def create_evaluation(
    payload: EvaluationResultCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> EvaluationResultRead:
    service = _model_service(session)
    evaluation = service.create_evaluation(
        current_user=current_user,
        model_id=payload.model_id,
        dataset_version_id=payload.dataset_version_id,
        evaluation_config=payload.evaluation_config,
        metrics=payload.metrics,
        human_correction_rate=payload.human_correction_rate,
        hallucination_rate=payload.hallucination_rate,
        unsupported_claim_rate=payload.unsupported_claim_rate,
        citation_correctness=payload.citation_correctness,
        approval_status=payload.approval_status,
        review_notes=payload.review_notes,
    )
    return serialize_evaluation(evaluation)


@router.get(
    "/evaluations",
    response_model=list[EvaluationResultRead],
    summary="List evaluation results",
)
def list_evaluations(
    current_user: CurrentUser,
    session: DbSession,
    model_id: UUID | None = None,
    dataset_version_id: UUID | None = None,
    approval_status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[EvaluationResultRead]:
    service = _model_service(session)
    evaluations = service.list_evaluations(
        organisation_id=current_user.organisation_id,
        model_id=model_id,
        dataset_version_id=dataset_version_id,
        approval_status=approval_status,
        limit=limit,
        offset=offset,
    )
    return [serialize_evaluation(e) for e in evaluations]


@router.post(
    "/evaluations/{evaluation_id}/approve",
    response_model=EvaluationResultRead,
    summary="Approve / deprecate / retire an evaluation",
)
def approve_evaluation(
    evaluation_id: UUID,
    payload: EvaluationApprovalRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> EvaluationResultRead:
    service = _model_service(session)
    evaluation = service.approve_evaluation(
        current_user=current_user,
        evaluation_id=evaluation_id,
        approval_status=payload.approval_status,
    )
    return serialize_evaluation(evaluation)


# ── Embeddings ───────────────────────────────────────────────────────────


@router.post(
    "/embeddings/index",
    response_model=list[PolicyEmbeddingRead],
    status_code=status.HTTP_201_CREATED,
    summary="Index embeddings for a clause",
)
def index_embeddings(
    payload: EmbeddingIndexRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> list[PolicyEmbeddingRead]:
    service = _embedding_service(session)
    embeddings = service.index_clause(
        current_user_org_id=current_user.organisation_id,
        clause_id=payload.clause_id,
        document_id=UUID(int=0),  # placeholder; caller should supply
        document_version_id=None,
        model_id=payload.model_id,
        embedding_dim=payload.embedding_dim,
        chunks=payload.chunks,
        actor_user_id=current_user.id,
    )
    return [serialize_embedding(e) for e in embeddings]


# ── Retrieval ────────────────────────────────────────────────────────────


@router.post(
    "/retrieve",
    response_model=list[dict],
    summary="Hybrid retrieval over verified regulatory content",
)
def retrieve(
    payload: dict[str, Any],
    current_user: CurrentUser,
    session: DbSession,
) -> list[dict]:
    service = _retrieval_service(session)
    query_embedding = payload.get("query_embedding")
    results = service.hybrid_search(
        organisation_id=current_user.organisation_id,
        query=payload.get("query", ""),
        query_embedding=query_embedding,
        limit=payload.get("limit", 20),
        offset=payload.get("offset", 0),
        jurisdiction=payload.get("jurisdiction"),
        document_type=payload.get("document_type"),
        authority_id=payload.get("authority_id"),
    )
    # Record the retrieval query.
    service.record_query(
        organisation_id=current_user.organisation_id,
        query_text=payload.get("query", ""),
        query_type=payload.get("search_type", "hybrid"),
        results_count=len(results),
        actor_user_id=current_user.id,
    )
    return results


@router.post(
    "/rag",
    response_model=RagAnswerResponse,
    summary="Regulatory RAG assistant",
)
def rag_question(
    payload: RagQuestionRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> RagAnswerResponse:
    service = _retrieval_service(session)
    results = service.hybrid_search(
        organisation_id=current_user.organisation_id,
        query=payload.question,
        query_embedding=None,
        limit=payload.limit,
        jurisdiction=payload.jurisdiction,
        document_type=payload.document_type,
    )
    citations = [
        RagCitation(
            clause_id=r.get("clause_id"),
            clause_reference=r.get("clause_reference"),
            clause_text=r.get("clause_text"),
            document_id=r.get("document_id"),
            document_title=None,
            page_number=r.get("page_number"),
            section_heading=r.get("section_heading"),
            score=r.get("score"),
            source=r.get("source", "fulltext"),
        )
        for r in results
    ]
    # Determine if there is sufficient information.
    has_sources = len(citations) > 0
    answer = "Based on the available verified regulatory sources, " + (
        "the following clauses are relevant."
        if has_sources
        else "no relevant verified sources were found."
    )
    missing = []
    if not has_sources:
        missing.append("No verified regulatory sources match this query.")
    service.record_query(
        organisation_id=current_user.organisation_id,
        query_text=payload.question,
        query_type=payload.search_type,
        results_count=len(citations),
        actor_user_id=current_user.id,
    )
    return RagAnswerResponse(
        question=payload.question,
        answer=answer,
        citations=citations,
        missing_information=missing,
        is_authoritative=has_sources,
        search_type=payload.search_type,
    )


@router.get(
    "/retrieval-queries",
    response_model=list[dict],
    summary="List retrieval query history",
)
def list_retrieval_queries(
    current_user: CurrentUser,
    session: DbSession,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[dict]:
    from app.modules.policy.repositories import RetrievalQueryRepository

    repo = RetrievalQueryRepository(session)
    queries = repo.list(
        organisation_id=current_user.organisation_id,
        limit=limit,
        offset=offset,
    )
    return [serialize_retrieval_query(q).model_dump() for q in queries]
