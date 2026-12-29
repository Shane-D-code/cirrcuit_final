"""ML document extraction endpoints (Phase 3).

- POST   /documents/{document_id}/extract     queue a model-backed extraction job
- GET    /extraction/jobs/{job_id}            job status
- GET    /extraction-results/{id}             review payload (pages + values + checks)
- POST   /extraction-results/{id}/review      approve / reject / review_required
- GET    /extraction-results/pending-review   results awaiting review
- GET    /model-cards                         registered models with revisions/licences
- POST   /models/{model_id}/toggle            switch a model on or off (admin)

Model inference runs in the background worker, never inside a web request.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Path, status
from sqlalchemy import select, text

from app.api.dependencies import CurrentUser, DbSession
from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.models.user import UserRole
from app.modules.ml_intelligence.services.document_extraction_service import (
    DocumentExtractionService,
    JOB_TYPE_ML_EXTRACTION,
)
from app.modules.ml_intelligence.services.family_classifier import (
    JOB_TYPE_ML_CLASSIFY,
    register_classification_handler,
)
from app.modules.ml_intelligence.services.range_check_service import (
    RangeCheckService,
)
from app.modules.policy.models.model_registry import ModelRegistry
from app.services.job_queue_service import JobQueueService
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/ml-intelligence", tags=["ml-intelligence"])

# Ensure the classification worker handler is registered when the router loads.
register_classification_handler()


def _document_extraction_service(session: DbSession) -> DocumentExtractionService:
    return DocumentExtractionService(session)


# ── Extraction jobs ───────────────────────────────────────────────────


@router.post(
    "/documents/{document_id}/extract",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Queue a model-backed document extraction job",
)
def start_extraction(
    *,
    current_user: CurrentUser,
    session: DbSession,
    document_id: UUID = Path(..., description="Ingested document id"),
) -> Any:
    service = _document_extraction_service(session)
    job_id = service.start_extraction(document_id=document_id, current_user=current_user)
    return {"job_id": str(job_id), "status": "queued"}


@router.get(
    "/extraction/jobs/{job_id}",
    summary="Get extraction job status",
)
def get_extraction_job(
    *,
    current_user: CurrentUser,
    session: DbSession,
    job_id: UUID = Path(..., description="Job id"),
) -> Any:
    job = JobQueueService(session).get(job_id)
    if job is None:
        raise NotFoundError("job_not_found", "Job not found.")
    if job.organisation_id != current_user.organisation_id:
        raise ForbiddenError(
            "cross_tenant_access", "You cannot view a job from another organisation."
        )
    return {
        "job_id": str(job.id),
        "job_type": job.job_type,
        "status": job.status,
        "attempt_count": job.attempt_count,
        "max_attempts": job.max_attempts,
        "error_code": job.error_code,
        "error_message": job.error_message,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
    }


# ── Review and approve ────────────────────────────────────────────────

@router.get(
    "/extraction-results/{extraction_result_id}",
    summary="Get an extraction result for review",
)
def get_extraction_result(
    *,
    current_user: CurrentUser,
    session: DbSession,
    extraction_result_id: UUID = Path(..., description="Extraction result id"),
) -> Any:
    service = _document_extraction_service(session)
    return service.get_for_review(extraction_result_id, current_user)


@router.post(
    "/extraction-results/{extraction_result_id}/review",
    summary="Review and approve or reject an extraction",
)
def review_extraction(
    *,
    current_user: CurrentUser,
    session: DbSession,
    extraction_result_id: UUID = Path(..., description="Extraction result id"),
    decision: str,
    decision_reason: str | None = None,
    corrected_data: dict[str, Any] | None = None,
) -> Any:
    service = _document_extraction_service(session)
    return service.review_extraction(
        extraction_result_id=extraction_result_id,
        current_user=current_user,
        decision=decision,
        decision_reason=decision_reason,
        corrected_data=corrected_data,
    )


@router.get(
    "/extraction-results/pending-review",
    summary="List extraction results pending human review",
)
def list_pending_review(
    *,
    current_user: CurrentUser,
    session: DbSession,
) -> Any:
    service = _document_extraction_service(session)
    return service.list_pending_review(current_user)


# ── Classification (family suggestion - heavy inference in the worker) ──


@router.post(
    "/classify",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Suggest a material family (background inference job)",
)
def classify_material(
    *,
    current_user: CurrentUser,
    session: DbSession,
    features: dict[str, Any],
) -> Any:
    if not isinstance(features, dict) or not features:
        raise ValidationError(
            "invalid_features", "features must be a non-empty object of property values."
        )
    job_id = JobQueueService(session).enqueue(
        queue_name="default",
        job_type=JOB_TYPE_ML_CLASSIFY,
        payload={
            "features": features,
            "organisation_id": str(current_user.organisation_id),
            "user_id": str(current_user.id),
        },
        organisation_id=current_user.organisation_id,
    )
    session.commit()
    record_audit_event(
        session,
        organisation_id=current_user.organisation_id,
        actor_user_id=current_user.id,
        action="ml.classify_queued",
        entity_type="classification_job",
        entity_id=job_id,
        metadata={"features": list(features.keys())},
    )
    session.commit()
    return {"job_id": str(job_id), "status": "queued"}


@router.get(
    "/classify/jobs/{job_id}",
    summary="Get classification job status and suggestion",
)
def get_classification_job(
    *,
    current_user: CurrentUser,
    session: DbSession,
    job_id: UUID = Path(..., description="Job id"),
) -> Any:
    job = JobQueueService(session).get(job_id)
    if job is None:
        raise NotFoundError("job_not_found", "Job not found.")
    if job.organisation_id != current_user.organisation_id:
        raise ForbiddenError(
            "cross_tenant_access", "You cannot view a job from another organisation."
        )
    result: dict[str, Any] = {
        "job_id": str(job.id),
        "status": job.status,
        "attempt_count": job.attempt_count,
        "error_code": job.error_code,
        "error_message": job.error_message,
    }
    payload = job.payload or {}
    if payload.get("result") is not None:
        result["suggestion"] = payload["result"]
    return result


# ── Range check (statistical, literature-based; synchronous) ────────────


@router.get(
    "/range-check/{material_concept_id}/{property_code}",
    summary="Median/MAD literature range check for a material and property",
)
def range_check(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_concept_id: UUID = Path(..., description="Material concept id"),
    property_code: str = Path(..., description="Property code"),
) -> Any:
    service = RangeCheckService(session)
    return service.range_check(material_concept_id=material_concept_id, property_code=property_code)


# ── Model cards ───────────────────────────────────────────────────────

@router.get(
    "/models",
    summary="List registered ML models with revisions, licences and status",
)
def list_model_cards(
    *,
    current_user: CurrentUser,
    session: DbSession,
) -> Any:
    print("DEBUG: list_model_cards called!", flush=True)
    return [
        {
            "model_id": "test-id",
            "model_name": "test-model",
            "model_version": "1",
            "model_type": "extraction",
            "description": "test",
            "deployment_status": "candidate",
            "approval_status": "candidate",
            "revision": "deadbeef",
            "licence": "test",
            "known_limitations": None,
            "enabled": False,
            "dataset_version_id": None,
        }
    ]


@router.post(
    "/models/{model_id}/toggle",
    summary="Switch a registered model on or off (admin)",
)
def toggle_model(
    *,
    current_user: CurrentUser,
    session: DbSession,
    model_id: UUID = Path(..., description="Model registry id"),
) -> Any:
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenError(
            "insufficient_permissions", "Only administrators may toggle models."
        )
    model = session.get(ModelRegistry, model_id)
    if model is None:
        raise NotFoundError("model_not_found", "Model not found.")
    if model.organisation_id is not None and model.organisation_id != current_user.organisation_id:
        raise ForbiddenError(
            "cross_tenant_access", "You cannot toggle a model from another organisation."
        )
    model.deployment_status = (
        "candidate" if model.deployment_status == "approved" else "approved"
    )
    record_audit_event(
        session,
        organisation_id=current_user.organisation_id,
        actor_user_id=current_user.id,
        action="ml.model_toggled",
        entity_type="model_registry",
        entity_id=model.id,
        metadata={
            "model_name": model.model_name,
            "deployment_status": model.deployment_status,
        },
    )
    session.commit()
    return {
        "model_id": str(model.id),
        "model_name": model.model_name,
        "deployment_status": model.deployment_status,
    }
