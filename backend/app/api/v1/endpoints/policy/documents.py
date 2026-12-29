"""Policy document API endpoints."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.user import UserRole
from app.modules.policy.schemas.policy_document import (
    PolicyDocumentCreate,
    PolicyDocumentRead,
    PolicyDocumentUpdate,
    serialize_document,
)
from app.modules.policy.services import PolicyDocumentService

router = APIRouter(prefix="/policy/documents", tags=["policy-documents"])

_WRITE_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR})
_REVIEW_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST})


def _service(session: DbSession) -> PolicyDocumentService:
    return PolicyDocumentService(session)


def _require_write(current_user: CurrentUser) -> None:
    if current_user.role not in _WRITE_ROLES:
        raise ForbiddenError(
            "insufficient_permissions",
            "You do not have permission to modify policy registry records.",
        )


def _require_review(current_user: CurrentUser) -> None:
    if current_user.role not in _REVIEW_ROLES:
        raise ForbiddenError(
            "insufficient_permissions",
            "Only administrators and analysts may review or publish policy records.",
        )


class DocumentVersionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    snapshot_data: dict[str, Any] = Field(default_factory=dict)
    version_number: int | None = None
    effective_period_start: date | None = None
    effective_period_end: date | None = None
    change_summary: str | None = None


class DocumentVersionOut(BaseModel):
    id: str
    document_id: str
    version_number: int
    snapshot_data: dict[str, Any]
    effective_period_start: str | None
    effective_period_end: str | None
    change_summary: str | None
    created_at: str


class AmendmentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amended_document_id: uuid.UUID
    amendment_type: str
    changed_clauses_summary: str | None = None
    legal_significance: str | None = None


class AmendmentOut(BaseModel):
    id: str
    amends_document_id: str
    amended_document_id: str
    amendment_type: str
    changed_clauses_summary: str | None
    legal_significance: str | None
    reviewer_user_id: str | None
    created_at: str


@router.post(
    "",
    response_model=PolicyDocumentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a policy document",
)
def create_document(
    payload: PolicyDocumentCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyDocumentRead:
    _require_write(current_user)
    service = _service(session)
    document = service.create_document(
        current_user=current_user,
        document_id=payload.document_id,
        title=payload.title,
        issuing_authority_id=payload.issuing_authority_id,
        document_type=payload.document_type,
        jurisdiction=payload.jurisdiction,
        publication_date=payload.publication_date,
        effective_date=payload.effective_date,
        source_url=payload.source_url,
        sha256_checksum=payload.sha256_checksum,
        storage_key=payload.storage_key,
        verification_status=payload.verification_status,
        review_status=payload.review_status,
        supersedes_document_id=payload.supersedes_document_id,
    )
    return serialize_document(document)


@router.get(
    "",
    response_model=list[PolicyDocumentRead],
    summary="List policy documents",
)
def list_documents(
    current_user: CurrentUser,
    session: DbSession,
    search: str | None = None,
    document_type: str | None = None,
    jurisdiction: str | None = None,
    verification_status: str | None = None,
    review_status: str | None = None,
    issuing_authority_id: uuid.UUID | None = None,
    effective_from: date | None = None,
    effective_to: date | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[PolicyDocumentRead]:
    service = _service(session)
    documents = service.list_documents(
        organisation_id=current_user.organisation_id,
        search=search,
        document_type=document_type,
        jurisdiction=jurisdiction,
        verification_status=verification_status,
        review_status=review_status,
        issuing_authority_id=issuing_authority_id,
        effective_from=effective_from,
        effective_to=effective_to,
        limit=limit,
        offset=offset,
    )
    return [serialize_document(d) for d in documents]


@router.get(
    "/{document_id}",
    response_model=PolicyDocumentRead,
    summary="Get a policy document",
)
def get_document(
    document_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyDocumentRead:
    service = _service(session)
    document = service.get_document(
        organisation_id=current_user.organisation_id,
        document_id=document_id,
    )
    if document is None:
        raise NotFoundError("document_not_found", "Policy document not found.")
    return serialize_document(document)


@router.patch(
    "/{document_id}",
    response_model=PolicyDocumentRead,
    summary="Update a policy document",
)
def update_document(
    document_id: uuid.UUID,
    payload: PolicyDocumentUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyDocumentRead:
    _require_write(current_user)
    service = _service(session)
    document = service.update_document(
        current_user=current_user,
        document_id=document_id,
        updates=payload.model_dump(exclude_unset=True),
    )
    return serialize_document(document)


@router.post(
    "/{document_id}/versions",
    response_model=DocumentVersionOut,
    status_code=status.HTTP_201_CREATED,
    summary="Record a new policy document version",
)
def record_document_version(
    document_id: uuid.UUID,
    payload: DocumentVersionIn,
    current_user: CurrentUser,
    session: DbSession,
) -> DocumentVersionOut:
    _require_write(current_user)
    service = _service(session)
    document = service.get_document(
        organisation_id=current_user.organisation_id, document_id=document_id
    )
    if document is None:
        raise NotFoundError("document_not_found", "Policy document not found.")
    version = service.record_document_version(
        current_user=current_user,
        document_id=document_id,
        snapshot_data=payload.snapshot_data,
        version_number=payload.version_number,
        effective_period_start=payload.effective_period_start,
        effective_period_end=payload.effective_period_end,
        change_summary=payload.change_summary,
    )
    return DocumentVersionOut(
        id=str(version.id),
        document_id=str(version.document_id),
        version_number=version.version_number,
        snapshot_data=version.snapshot_data or {},
        effective_period_start=(
            version.effective_period_start.isoformat()
            if version.effective_period_start
            else None
        ),
        effective_period_end=(
            version.effective_period_end.isoformat()
            if version.effective_period_end
            else None
        ),
        change_summary=version.change_summary,
        created_at=version.created_at.isoformat(),
    )


@router.post(
    "/{document_id}/amendments",
    response_model=AmendmentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Link an amendment / supersession relationship",
)
def link_amendment(
    document_id: uuid.UUID,
    payload: AmendmentIn,
    current_user: CurrentUser,
    session: DbSession,
) -> AmendmentOut:
    _require_review(current_user)
    service = _service(session)
    amendment = service.link_amendment(
        current_user=current_user,
        amends_document_id=document_id,
        amended_document_id=payload.amended_document_id,
        amendment_type=payload.amendment_type,
        changed_clauses_summary=payload.changed_clauses_summary,
        legal_significance=payload.legal_significance,
    )
    return AmendmentOut(
        id=str(amendment.id),
        amends_document_id=str(amendment.amends_document_id),
        amended_document_id=str(amendment.amended_document_id),
        amendment_type=amendment.amendment_type,
        changed_clauses_summary=amendment.changed_clauses_summary,
        legal_significance=amendment.legal_significance,
        reviewer_user_id=(
            str(amendment.reviewer_user_id) if amendment.reviewer_user_id else None
        ),
        created_at=amendment.created_at.isoformat(),
    )
