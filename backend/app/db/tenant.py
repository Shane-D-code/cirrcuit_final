"""Transaction-local PostgreSQL tenant context helpers for Row-Level Security."""

from __future__ import annotations

import logging
from contextvars import ContextVar
from uuid import UUID

from sqlalchemy import event, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

logger = logging.getLogger("circuit.db.tenant")

_TENANT_ORG_ID_KEY = "tenant_org_id"
_TENANT_ROLE_KEY = "tenant_role"
_worker_tenant_org_id: ContextVar[str | None] = ContextVar(
    "circuit_worker_tenant_org_id", default=None
)


def set_worker_tenant_org_id(organisation_id: UUID | str | None) -> None:
    """Bind the current worker execution's organisation_id to a ContextVar."""
    _worker_tenant_org_id.set(str(organisation_id) if organisation_id else None)


def get_worker_tenant_org_id() -> str | None:
    """Return the worker's current organisation_id from ContextVar, if any."""
    return _worker_tenant_org_id.get()


def set_tenant_context(session: Session, organisation_id: UUID | str) -> None:
    """Establish transaction-local RLS tenant context on the given Session.

    Uses ``set_config(..., true)`` (transaction-local / SET LOCAL semantics) so
    the setting automatically expires at COMMIT or ROLLBACK and cannot leak
    across pooled connections. An ``after_begin`` listener re-applies the
    setting if the same Session starts a subsequent transaction.
    """
    org_str = str(UUID(str(organisation_id)))
    session.info[_TENANT_ORG_ID_KEY] = org_str
    if session.in_transaction():
        session.execute(
            text("SELECT set_config('circuit.tenant_org_id', :org_id, true)"),
            {"org_id": org_str},
        )


def set_actor_role(session: Session, role: str | None) -> None:
    """Set the transaction-local database role established from the JWT/user."""
    value = (role or "").upper()
    session.info[_TENANT_ROLE_KEY] = value
    if session.in_transaction():
        session.execute(
            text("SELECT set_config('circuit.actor_role', :role, true)"),
            {"role": value},
        )


def clear_tenant_context(session: Session) -> None:
    """Clear the tenant context from the Session and current transaction."""
    session.info.pop(_TENANT_ORG_ID_KEY, None)
    session.info.pop(_TENANT_ROLE_KEY, None)
    if session.in_transaction():
        try:
            session.execute(
                text(
                    "SELECT set_config('circuit.tenant_org_id', '', true), "
                    "set_config('circuit.actor_role', '', true)"
                )
            )
        except SQLAlchemyError as exc:
            logger.warning("tenant_context_clear_failed", extra={"error": str(exc)})


@event.listens_for(Session, "after_begin")
def _apply_tenant_context_on_begin(session: Session, transaction, connection) -> None:
    """Ensure every new DB transaction on a tenant-bound Session sets LOCAL GUC."""
    org_str = session.info.get(_TENANT_ORG_ID_KEY)
    if org_str:
        connection.execute(
            text("SELECT set_config('circuit.tenant_org_id', :org_id, true)"),
            {"org_id": org_str},
        )
    role = session.info.get(_TENANT_ROLE_KEY)
    if role:
        connection.execute(
            text("SELECT set_config('circuit.actor_role', :role, true)"),
            {"role": role},
        )
