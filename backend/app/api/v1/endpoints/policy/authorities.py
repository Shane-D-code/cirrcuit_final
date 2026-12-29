"""Regulatory authority API endpoints.

All endpoints are organisation-scoped: the organisation is derived from the
authenticated user's record, never from client input. Global reference
authorities (organisation_id is NULL) are visible to every organisation.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.user import UserRole
from app.modules.policy.schemas.regulatory_authority import (
    RegulatoryAuthorityCreate,
    RegulatoryAuthorityRead,
    RegulatoryAuthorityUpdate,
    serialize_authority,
)
from app.modules.policy.services import PolicyDocumentService

router = APIRouter(prefix="/policy/authorities", tags=["policy-authorities"])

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


@router.post(
    "",
    response_model=RegulatoryAuthorityRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a regulatory authority",
)
def create_authority(
    payload: RegulatoryAuthorityCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> RegulatoryAuthorityRead:
    _require_write(current_user)
    service = _service(session)
    authority = service.create_authority(
        current_user=current_user,
        name=payload.name,
        jurisdiction=payload.jurisdiction,
        authority_type=payload.authority_type,
        source_tier=payload.source_tier,
        verification_status=payload.verification_status,
        contact_metadata=payload.contact_metadata,
    )
    return serialize_authority(authority)


@router.get(
    "",
    response_model=list[RegulatoryAuthorityRead],
    summary="List regulatory authorities",
)
def list_authorities(
    current_user: CurrentUser,
    session: DbSession,
    search: str | None = None,
    jurisdiction: str | None = None,
    verification_status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[RegulatoryAuthorityRead]:
    service = _service(session)
    authorities = service.list_authorities(
        organisation_id=current_user.organisation_id,
        search=search,
        jurisdiction=jurisdiction,
        verification_status=verification_status,
        limit=limit,
        offset=offset,
    )
    return [serialize_authority(a) for a in authorities]


@router.get(
    "/{authority_id}",
    response_model=RegulatoryAuthorityRead,
    summary="Get a regulatory authority",
)
def get_authority(
    authority_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> RegulatoryAuthorityRead:
    service = _service(session)
    authority = service.get_authority(
        organisation_id=current_user.organisation_id,
        authority_id=authority_id,
    )
    if authority is None:
        raise NotFoundError("authority_not_found", "Regulatory authority not found.")
    return serialize_authority(authority)


@router.patch(
    "/{authority_id}",
    response_model=RegulatoryAuthorityRead,
    summary="Update a regulatory authority",
)
def update_authority(
    authority_id: uuid.UUID,
    payload: RegulatoryAuthorityUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> RegulatoryAuthorityRead:
    _require_write(current_user)
    service = _service(session)
    authority = service.update_authority(
        current_user=current_user,
        authority_id=authority_id,
        updates=payload.model_dump(exclude_unset=True),
    )
    return serialize_authority(authority)
