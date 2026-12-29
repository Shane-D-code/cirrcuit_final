"""Session management endpoints (Module E — Security — Session revocation)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Path, status

from app.api.dependencies import CurrentUser, SessionServiceDep
from app.core.exceptions import ValidationError
from app.services.session_service import (
    SessionInfo,
)

router = APIRouter(prefix="/sessions", tags=["sessions"])


def _session_to_dict(session: SessionInfo) -> dict[str, Any]:
    return session.to_dict()


@router.get(
    "",
    response_model=list[dict[str, Any]],
    summary="List the current user's active refresh-token sessions",
)
def list_sessions(
    current_user: CurrentUser,
    service: SessionServiceDep,
) -> list[dict[str, Any]]:
    return [_session_to_dict(s) for s in service.list_sessions(current_user.id)]


@router.delete(
    "/{family_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke a single session (refresh-token family)",
)
def revoke_session(
    current_user: CurrentUser,
    service: SessionServiceDep,
    family_id: str = Path(...),
) -> None:
    try:
        target = UUID(family_id)
    except ValueError:
        raise ValidationError("invalid_session_id", "Invalid session id.")
    service.revoke_session(actor_user_id=current_user.id, family_id=target)


@router.delete(
    "",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke all of the current user's sessions",
)
def revoke_all_sessions(
    current_user: CurrentUser,
    service: SessionServiceDep,
) -> None:
    service.revoke_all_sessions(actor_user_id=current_user.id)
