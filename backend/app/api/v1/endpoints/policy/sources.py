"""Regulatory source API endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.user import UserRole
from app.modules.policy.schemas.regulatory_source import (
    RegulatorySourceCreate,
    RegulatorySourceRead,
    RegulatorySourceUpdate,
    serialize_source,
)
from app.modules.policy.services import PolicyDocumentService

router = APIRouter(prefix="/policy/sources", tags=["policy-sources"])

_WRITE_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR})


def _service(session: DbSession) -> PolicyDocumentService:
    return PolicyDocumentService(session)


def _require_write(current_user: CurrentUser) -> None:
    if current_user.role not in _WRITE_ROLES:
        raise ForbiddenError(
            "insufficient_permissions",
            "You do not have permission to modify policy registry records.",
        )


@router.post(
    "",
    response_model=RegulatorySourceRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a regulatory source",
)
def create_source(
    payload: RegulatorySourceCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> RegulatorySourceRead:
    _require_write(current_user)
    service = _service(session)
    source = service.create_source(
        current_user=current_user,
        authority_id=payload.authority_id,
        name=payload.name,
        url=payload.url,
        access_terms=payload.access_terms,
        rate_limit_guidance=payload.rate_limit_guidance,
        reliability_score=payload.reliability_score,
    )
    return serialize_source(source)


@router.get(
    "",
    response_model=list[RegulatorySourceRead],
    summary="List regulatory sources",
)
def list_sources(
    current_user: CurrentUser,
    session: DbSession,
    authority_id: uuid.UUID | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[RegulatorySourceRead]:
    service = _service(session)
    sources = service.list_sources(
        organisation_id=current_user.organisation_id,
        authority_id=authority_id,
        limit=limit,
        offset=offset,
    )
    return [serialize_source(s) for s in sources]


@router.get(
    "/{source_id}",
    response_model=RegulatorySourceRead,
    summary="Get a regulatory source",
)
def get_source(
    source_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> RegulatorySourceRead:
    service = _service(session)
    source = service.get_source(
        organisation_id=current_user.organisation_id,
        source_id=source_id,
    )
    if source is None:
        raise NotFoundError("source_not_found", "Regulatory source not found.")
    return serialize_source(source)


@router.patch(
    "/{source_id}",
    response_model=RegulatorySourceRead,
    summary="Update a regulatory source",
)
def update_source(
    source_id: uuid.UUID,
    payload: RegulatorySourceUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> RegulatorySourceRead:
    _require_write(current_user)
    service = _service(session)
    source = service.update_source(
        current_user=current_user,
        source_id=source_id,
        updates=payload.model_dump(exclude_unset=True),
    )
    return serialize_source(source)
