"""Standards intelligence API endpoints.

All endpoints are organisation-scoped: the organisation is derived from the
authenticated user's record, never from client input. Global reference standards
(organisation_id is NULL) are visible to every organisation.

Endpoints:
- GET/POST /standards
- GET/PATCH/DELETE /standards/{id}
- POST /standards/{id}/review
- GET /standards/{standard_id}/editions
- POST /standards/{standard_id}/editions
- GET/PATCH /standards/{standard_id}/editions/{edition_id}
- POST /standards/{standard_id}/editions/{edition_id}/review
- GET /standards/{standard_id}/editions/{edition_id}/clauses
- POST /standards/{standard_id}/editions/{edition_id}/clauses
- GET/PATCH /standards/{standard_id}/editions/{edition_id}/clauses/{clause_id}
- GET /standards/clauses/{clause_id}
- GET /standards/reference/governance-states
- GET /standards/reference/verification-statuses
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.models.user import UserRole
from app.modules.standards.services import StandardService
from app.schemas.standard import (
    StandardClauseCreate,
    StandardClauseRead,
    StandardClauseUpdate,
    StandardCreate,
    StandardEditionCreate,
    StandardEditionRead,
    StandardEditionUpdate,
    StandardRead,
    StandardReviewAction,
    StandardUpdate,
    serialize_clause,
    serialize_edition,
    serialize_standard,
)

router = APIRouter(prefix="/standards", tags=["standards"])

_WRITE_ROLES = {UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR}
_REVIEW_ROLES = {UserRole.ADMIN, UserRole.ANALYST}


def _require_write(current_user: CurrentUser) -> None:
    if current_user.role not in _WRITE_ROLES:
        from app.core.exceptions import ForbiddenError

        raise ForbiddenError(
            "insufficient_permissions",
            "You do not have permission to modify standards intelligence records.",
        )


def _require_review(current_user: CurrentUser) -> None:
    if current_user.role not in _REVIEW_ROLES:
        from app.core.exceptions import ForbiddenError

        raise ForbiddenError(
            "insufficient_permissions",
            "Only administrators and analysts may review or publish standards.",
        )


def _parse_date(value: str | None, field_name: str) -> date | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        from app.core.exceptions import ValidationError

        raise ValidationError(
            "invalid_date",
            f"Invalid ISO 8601 date for '{field_name}'.",
        ) from exc


# ── Standards ──────────────────────────────────────────────────────────────


@router.post(
    "",
    response_model=StandardRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a standard",
)
def create_standard(
    payload: StandardCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> StandardRead:
    _require_write(current_user)
    service = StandardService(session)
    standard = service.create_standard(
        current_user=current_user,
        standard_id=payload.standard_id,
        title=payload.title,
        publisher=payload.publisher,
        jurisdiction=payload.jurisdiction,
        industry=payload.industry,
        material_category=payload.material_category,
        application_category=payload.application_category,
        source_reference=payload.source_reference,
        verification_status=payload.verification_status,
        status=payload.status,
        is_global_reference=payload.is_global_reference,
        organisation_id=payload.organisation_id,
    )
    return serialize_standard(standard)


@router.get(
    "",
    response_model=list[StandardRead],
    summary="List standards visible to the caller's organisation",
)
def list_standards(
    current_user: CurrentUser,
    session: DbSession,
    search: str | None = None,
    status: str | None = None,
    verification_status: str | None = None,
    industry: str | None = None,
    material_category: str | None = None,
    application_category: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[StandardRead]:
    service = StandardService(session)
    standards = service.list_standards(
        organisation_id=current_user.organisation_id,
        search=search,
        status=status,
        verification_status=verification_status,
        industry=industry,
        material_category=material_category,
        application_category=application_category,
        limit=limit,
        offset=offset,
    )
    return [serialize_standard(s) for s in standards]


@router.get(
    "/{standard_id}",
    response_model=StandardRead,
    summary="Get a standard by ID",
)
def get_standard(
    standard_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> StandardRead:
    service = StandardService(session)
    standard = service.get_standard(standard_id, current_user.organisation_id)
    return serialize_standard(standard)


@router.patch(
    "/{standard_id}",
    response_model=StandardRead,
    summary="Update a standard",
)
def update_standard(
    standard_id: uuid.UUID,
    payload: StandardUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> StandardRead:
    _require_write(current_user)
    service = StandardService(session)
    standard = service.update_standard(
        standard_id, current_user, **payload.model_dump(exclude_unset=True)
    )
    return serialize_standard(standard)


@router.delete(
    "/{standard_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a standard (and its editions and clauses)",
)
def delete_standard(
    standard_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> None:
    _require_write(current_user)
    service = StandardService(session)
    service.delete_standard(standard_id, current_user)


@router.post(
    "/{standard_id}/review",
    response_model=StandardRead,
    summary="Transition a standard through its governance lifecycle",
)
def review_standard(
    standard_id: uuid.UUID,
    payload: StandardReviewAction,
    current_user: CurrentUser,
    session: DbSession,
) -> StandardRead:
    _require_review(current_user)
    service = StandardService(session)
    standard = service.review_standard(
        standard_id, current_user, payload.status, payload.review_notes
    )
    return serialize_standard(standard)


# ── Editions ───────────────────────────────────────────────────────────────


@router.get(
    "/{standard_id}/editions",
    response_model=list[StandardEditionRead],
    summary="List editions of a standard",
)
def list_editions(
    standard_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
    status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[StandardEditionRead]:
    service = StandardService(session)
    # Visibility enforced by service (parent standard must be visible).
    service.get_standard(standard_id, current_user.organisation_id)
    editions = service.list_editions(
        standard_id=standard_id,
        organisation_id=current_user.organisation_id,
        status=status,
        limit=limit,
        offset=offset,
    )
    return [serialize_edition(e) for e in editions]


@router.post(
    "/{standard_id}/editions",
    response_model=StandardEditionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an edition of a standard",
)
def create_edition(
    standard_id: uuid.UUID,
    payload: StandardEditionCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> StandardEditionRead:
    _require_write(current_user)
    service = StandardService(session)
    service.get_standard(standard_id, current_user.organisation_id)
    edition = service.create_edition(
        current_user=current_user,
        standard_id=standard_id,
        edition=payload.edition,
        publication_date=_parse_date(payload.publication_date, "publication_date"),
        effective_date=_parse_date(payload.effective_date, "effective_date"),
        withdrawal_date=_parse_date(payload.withdrawal_date, "withdrawal_date"),
        status=payload.status,
        supersedes_edition_id=payload.supersedes_edition_id,
        source_reference=payload.source_reference,
    )
    return serialize_edition(edition)


@router.get(
    "/{standard_id}/editions/{edition_id}",
    response_model=StandardEditionRead,
    summary="Get an edition of a standard",
)
def get_edition(
    standard_id: uuid.UUID,
    edition_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> StandardEditionRead:
    service = StandardService(session)
    service.get_standard(standard_id, current_user.organisation_id)
    edition = service.get_edition(edition_id, current_user.organisation_id)
    return serialize_edition(edition)


@router.patch(
    "/{standard_id}/editions/{edition_id}",
    response_model=StandardEditionRead,
    summary="Update an edition of a standard",
)
def update_edition(
    standard_id: uuid.UUID,
    edition_id: uuid.UUID,
    payload: StandardEditionUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> StandardEditionRead:
    _require_write(current_user)
    service = StandardService(session)
    service.get_standard(standard_id, current_user.organisation_id)
    edition = service.update_edition(
        edition_id, current_user, **payload.model_dump(exclude_unset=True)
    )
    return serialize_edition(edition)


@router.post(
    "/{standard_id}/editions/{edition_id}/review",
    response_model=StandardEditionRead,
    summary="Transition an edition through its governance lifecycle",
)
def review_edition(
    standard_id: uuid.UUID,
    edition_id: uuid.UUID,
    payload: StandardReviewAction,
    current_user: CurrentUser,
    session: DbSession,
) -> StandardEditionRead:
    _require_review(current_user)
    service = StandardService(session)
    service.get_standard(standard_id, current_user.organisation_id)
    edition = service.review_edition(
        edition_id, current_user, payload.status, payload.review_notes
    )
    return serialize_edition(edition)


# ── Clauses ────────────────────────────────────────────────────────────────


@router.get(
    "/{standard_id}/editions/{edition_id}/clauses",
    response_model=list[StandardClauseRead],
    summary="List clauses of a standard edition",
)
def list_clauses(
    standard_id: uuid.UUID,
    edition_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
    verification_status: str | None = None,
    limit: int = Query(default=500, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> list[StandardClauseRead]:
    service = StandardService(session)
    service.get_standard(standard_id, current_user.organisation_id)
    service.get_edition(edition_id, current_user.organisation_id)
    clauses = service.list_clauses(
        edition_id=edition_id,
        organisation_id=current_user.organisation_id,
        verification_status=verification_status,
        limit=limit,
        offset=offset,
    )
    return [serialize_clause(c) for c in clauses]


@router.post(
    "/{standard_id}/editions/{edition_id}/clauses",
    response_model=StandardClauseRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a clause in a standard edition",
)
def create_clause(
    standard_id: uuid.UUID,
    edition_id: uuid.UUID,
    payload: StandardClauseCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> StandardClauseRead:
    _require_write(current_user)
    service = StandardService(session)
    service.get_standard(standard_id, current_user.organisation_id)
    service.get_edition(edition_id, current_user.organisation_id)
    clause = service.create_clause(
        current_user=current_user,
        edition_id=edition_id,
        clause_number=payload.clause_number,
        subclause_number=payload.subclause_number,
        clause_title=payload.clause_title,
        requirement_id=payload.requirement_id,
        requirement_description=payload.requirement_description,
        applicable_material=payload.applicable_material,
        applicable_application=payload.applicable_application,
        required_property_id=payload.required_property_id,
        unit=payload.unit,
        min_value=payload.min_value,
        max_value=payload.max_value,
        test_method=payload.test_method,
        test_conditions=payload.test_conditions,
        applicability=payload.applicability,
        source_reference=payload.source_reference,
        verification_status=payload.verification_status,
    )
    return serialize_clause(clause)


@router.get(
    "/clauses/{clause_id}",
    response_model=StandardClauseRead,
    summary="Get a standard clause by ID",
)
def get_clause(
    clause_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> StandardClauseRead:
    service = StandardService(session)
    clause = service.get_clause(clause_id, current_user.organisation_id)
    return serialize_clause(clause)


@router.patch(
    "/{standard_id}/editions/{edition_id}/clauses/{clause_id}",
    response_model=StandardClauseRead,
    summary="Update a standard clause",
)
def update_clause(
    standard_id: uuid.UUID,
    edition_id: uuid.UUID,
    clause_id: uuid.UUID,
    payload: StandardClauseUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> StandardClauseRead:
    _require_write(current_user)
    service = StandardService(session)
    service.get_standard(standard_id, current_user.organisation_id)
    service.get_edition(edition_id, current_user.organisation_id)
    clause = service.update_clause(
        clause_id, current_user, **payload.model_dump(exclude_unset=True)
    )
    return serialize_clause(clause)


# ── Reference metadata ─────────────────────────────────────────────────────


@router.get(
    "/reference/governance-states",
    response_model=list[str],
    summary="Supported governance states",
)
def governance_states() -> Any:
    from app.modules.standards.services.standard_service import _ALLOWED_TRANSITIONS

    return list(_ALLOWED_TRANSITIONS.keys())


@router.get(
    "/reference/verification-statuses",
    response_model=list[str],
    summary="Supported verification statuses",
)
def verification_statuses() -> Any:
    from app.schemas.standard import VERIFICATION_STATUSES

    return list(VERIFICATION_STATUSES)


__all__ = ["router"]
