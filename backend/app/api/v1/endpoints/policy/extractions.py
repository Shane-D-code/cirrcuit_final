"""Policy extraction API endpoints (review workspace)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.user import UserRole
from app.modules.policy.schemas.policy_extraction import (
    ExtractionReviewCreate,
    ExtractionReviewRead,
    PolicyExtractionCreate,
    PolicyExtractionRead,
    PolicyExtractionUpdate,
    serialize_extraction,
    serialize_review,
)
from app.modules.policy.services import PolicyExtractionService

router = APIRouter(prefix="/policy/extractions", tags=["policy-extractions"])

_REVIEW_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST})
_WRITE_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR})


def _service(session: DbSession) -> PolicyExtractionService:
    return PolicyExtractionService(session)


def _require_review(current_user: CurrentUser) -> None:
    if current_user.role not in _REVIEW_ROLES:
        raise ForbiddenError(
            "insufficient_permissions",
            "Only administrators and analysts may review extractions.",
        )


def _require_write(current_user: CurrentUser) -> None:
    if current_user.role not in _WRITE_ROLES:
        raise ForbiddenError(
            "insufficient_permissions",
            "You do not have permission to create extractions.",
        )


@router.post(
    "",
    response_model=PolicyExtractionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a candidate policy extraction",
)
def create_extraction(
    payload: PolicyExtractionCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyExtractionRead:
    _require_write(current_user)
    service = _service(session)
    extraction = service.create_extraction(
        current_user=current_user,
        document_id=payload.document_id,
        extractor_version=payload.extractor_version,
        extraction_version=payload.extraction_version,
        candidate_data=payload.candidate_data,
        confidence_score=payload.confidence_score,
        provenance=payload.provenance,
    )
    return serialize_extraction(extraction)


@router.get(
    "",
    response_model=list[PolicyExtractionRead],
    summary="List policy extractions",
)
def list_extractions(
    current_user: CurrentUser,
    session: DbSession,
    document_id: uuid.UUID | None = None,
    review_status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[PolicyExtractionRead]:
    service = _service(session)
    extractions = service.list_extractions(
        organisation_id=current_user.organisation_id,
        document_id=document_id,
        review_status=review_status,
        limit=limit,
        offset=offset,
    )
    return [serialize_extraction(e) for e in extractions]


@router.get(
    "/pending-review",
    response_model=list[PolicyExtractionRead],
    summary="List extractions awaiting human review",
)
def list_pending_review(
    current_user: CurrentUser,
    session: DbSession,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[PolicyExtractionRead]:
    service = _service(session)
    extractions = service.list_pending_review(
        organisation_id=current_user.organisation_id,
        limit=limit,
        offset=offset,
    )
    return [serialize_extraction(e) for e in extractions]


@router.get(
    "/{extraction_id}",
    response_model=PolicyExtractionRead,
    summary="Get a policy extraction",
)
def get_extraction(
    extraction_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyExtractionRead:
    service = _service(session)
    extraction = service.get_extraction(
        organisation_id=current_user.organisation_id,
        extraction_id=extraction_id,
    )
    if extraction is None:
        raise NotFoundError("extraction_not_found", "Policy extraction not found.")
    return serialize_extraction(extraction)


@router.patch(
    "/{extraction_id}",
    response_model=PolicyExtractionRead,
    summary="Update a candidate extraction (reviewer corrections)",
)
def update_extraction(
    extraction_id: uuid.UUID,
    payload: PolicyExtractionUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyExtractionRead:
    _require_review(current_user)
    service = _service(session)
    extraction = service.get_extraction(
        organisation_id=current_user.organisation_id,
        extraction_id=extraction_id,
    )
    if extraction is None:
        raise NotFoundError("extraction_not_found", "Policy extraction not found.")
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if hasattr(extraction, field) and getattr(extraction, field) != value:
            setattr(extraction, field, value)
    service._session.commit()
    service._session.refresh(extraction)
    return serialize_extraction(extraction)


@router.post(
    "/{extraction_id}/review",
    response_model=PolicyExtractionRead,
    status_code=status.HTTP_200_OK,
    summary="Review a candidate extraction (approve / reject / review_required)",
)
def review_extraction(
    extraction_id: uuid.UUID,
    payload: ExtractionReviewCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyExtractionRead:
    _require_review(current_user)
    service = _service(session)
    extraction = service.review_extraction(
        current_user=current_user,
        extraction_id=extraction_id,
        decision=payload.decision,
        decision_reason=payload.decision_reason,
        corrected_data=payload.corrected_data,
    )
    return serialize_extraction(extraction)


@router.get(
    "/{extraction_id}/reviews",
    response_model=list[ExtractionReviewRead],
    summary="List review decisions for an extraction",
)
def list_reviews(
    extraction_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> list[ExtractionReviewRead]:
    service = _service(session)
    extraction = service.get_extraction(
        organisation_id=current_user.organisation_id,
        extraction_id=extraction_id,
    )
    if extraction is None:
        raise NotFoundError("extraction_not_found", "Policy extraction not found.")
    return [serialize_review(r) for r in extraction.reviews]


@router.post(
    "/{extraction_id}/promote",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Promote an approved extraction to a verified policy clause",
)
def promote_extraction(
    extraction_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
    clause_reference: str = Query(...),
    clause_type: str = Query(...),
    clause_text: str = Query(...),
    clause_title: str | None = None,
    page_number: int | None = None,
    section_heading: str | None = None,
) -> dict:
    _require_review(current_user)
    service = _service(session)
    clause = service.promote_to_clause(
        current_user=current_user,
        extraction_id=extraction_id,
        clause_reference=clause_reference,
        clause_type=clause_type,
        clause_text=clause_text,
        clause_title=clause_title,
        page_number=page_number,
        section_heading=section_heading,
    )
    from app.modules.policy.schemas.policy_clause import serialize_clause

    return {"clause": serialize_clause(clause)}
