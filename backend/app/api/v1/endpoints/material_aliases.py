"""API endpoints for material alias management.

Endpoints:
- GET/POST /material-intelligence/aliases/
- GET/PATCH/DELETE /material-intelligence/aliases/{id}
- GET /material-intelligence/aliases/concepts/{concept_id}
"""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import ForbiddenError
from app.modules.material_intelligence.services.material_alias_service import (
    _WRITE_ROLES,
    MaterialAliasService,
)
from app.schemas.material_alias import (
    MaterialAliasCreate,
    MaterialAliasListResponse,
    MaterialAliasRead,
    MaterialAliasUpdate,
    serialize_alias,
)

router = APIRouter(prefix="/material-intelligence", tags=["material-intelligence"])


def _require_write(user: Any) -> None:
    if user.role not in _WRITE_ROLES:
        raise ForbiddenError(
            "insufficient_permissions",
            "You do not have permission to perform this action.",
        )


@router.get(
    "/aliases",
    response_model=MaterialAliasListResponse,
    summary="List material aliases for the caller's organisation",
)
def list_aliases(
    current_user: CurrentUser,
    session: DbSession,
    search: Annotated[str | None, Query()] = None,
    concept_id: Annotated[uuid.UUID | None, Query()] = None,
    verified_only: Annotated[bool, Query()] = False,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> MaterialAliasListResponse:
    """List material aliases visible to the caller's organisation.

    Returns org-scoped aliases plus global-reference aliases.
    """
    service = MaterialAliasService(session)
    items, total = service.list_aliases(
        organisation_id=current_user.organisation_id,
        search=search,
        concept_id=concept_id,
        verified_only=verified_only,
        page=page,
        page_size=page_size,
    )
    total_pages = (total + page_size - 1) // page_size if total else 0
    return MaterialAliasListResponse(
        items=[serialize_alias(a) for a in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post(
    "/aliases",
    response_model=MaterialAliasRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a material alias",
)
def create_alias(
    payload: MaterialAliasCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> MaterialAliasRead:
    """Create a new material alias."""
    _require_write(current_user)
    service = MaterialAliasService(session)
    alias = service.create_alias(
        material_concept_id=payload.material_concept_id,
        alias_name=payload.alias_name,
        alias_type=payload.alias_type,
        description=payload.description,
        source_reference=payload.source_reference,
        organisation_id=payload.organisation_id,
        current_user=current_user,
    )
    return serialize_alias(alias)


@router.get(
    "/aliases/{alias_id}",
    response_model=MaterialAliasRead,
    summary="Get a material alias by ID",
)
def get_alias(
    alias_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> MaterialAliasRead:
    """Get a material alias by ID."""
    service = MaterialAliasService(session)
    alias = service.get_alias(alias_id, current_user.organisation_id)
    return serialize_alias(alias)


@router.patch(
    "/aliases/{alias_id}",
    response_model=MaterialAliasRead,
    summary="Update a material alias",
)
def update_alias(
    alias_id: uuid.UUID,
    payload: MaterialAliasUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> MaterialAliasRead:
    """Update a material alias."""
    _require_write(current_user)
    service = MaterialAliasService(session)
    alias = service.get_alias(alias_id, current_user.organisation_id)
    updates = payload.model_dump(exclude_unset=True)
    alias = service.update_alias(alias, current_user=current_user, **updates)
    return serialize_alias(alias)


@router.delete(
    "/aliases/{alias_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a material alias",
)
def delete_alias(
    alias_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> None:
    """Delete a material alias."""
    _require_write(current_user)
    service = MaterialAliasService(session)
    alias = service.get_alias(alias_id, current_user.organisation_id)
    service.delete_alias(alias, current_user=current_user)


@router.get(
    "/aliases/concepts/{concept_id}",
    response_model=list[MaterialAliasRead],
    summary="List aliases for a material concept",
)
def list_aliases_for_concept(
    concept_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> list[MaterialAliasRead]:
    """List all aliases for a specific material concept."""
    service = MaterialAliasService(session)
    aliases = service.list_aliases_for_concept(
        concept_id=concept_id,
        organisation_id=current_user.organisation_id,
    )
    return [serialize_alias(a) for a in aliases]
