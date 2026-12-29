"""Repository for regulatory authorities.

Organisation-scoped: organisation-owned authorities are visible only to their
owning organisation; global reference authorities (organisation_id is NULL)
are visible to every organisation.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.policy.models.regulatory_authority import RegulatoryAuthority


class RegulatoryAuthorityRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        authority_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> RegulatoryAuthority | None:
        authority = self._session.get(RegulatoryAuthority, authority_id)
        if authority is None:
            return None
        if not self._visible(authority, organisation_id):
            return None
        return authority

    def list(
        self,
        organisation_id: uuid.UUID | None,
        search: str | None = None,
        jurisdiction: str | None = None,
        verification_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[RegulatoryAuthority]:
        stmt = select(RegulatoryAuthority).where(
            or_(
                RegulatoryAuthority.organisation_id.is_(None),
                RegulatoryAuthority.organisation_id == organisation_id,
            )
        )
        stmt = self._apply_filters(stmt, search, jurisdiction, verification_status)
        stmt = stmt.order_by(RegulatoryAuthority.name.asc()).offset(offset).limit(limit)
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        search: str | None = None,
        jurisdiction: str | None = None,
        verification_status: str | None = None,
    ) -> int:
        stmt = select(func.count(RegulatoryAuthority.id)).where(
            or_(
                RegulatoryAuthority.organisation_id.is_(None),
                RegulatoryAuthority.organisation_id == organisation_id,
            )
        )
        stmt = self._apply_filters(stmt, search, jurisdiction, verification_status)
        return self._session.scalar(stmt) or 0

    def add(self, authority: RegulatoryAuthority) -> RegulatoryAuthority:
        self._session.add(authority)
        self._session.flush()
        return authority

    def delete(self, authority: RegulatoryAuthority) -> None:
        self._session.delete(authority)
        self._session.flush()

    # ------------------------------------------------------------------ helpers

    @staticmethod
    def _visible(
        authority: RegulatoryAuthority, organisation_id: uuid.UUID | None
    ) -> bool:
        if authority.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return authority.organisation_id == organisation_id

    @staticmethod
    def _apply_filters(
        stmt: Any,
        search: str | None,
        jurisdiction: str | None,
        verification_status: str | None,
    ) -> Any:
        if search and search.strip():
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                RegulatoryAuthority.name.ilike(pattern)
                | RegulatoryAuthority.authority_type.ilike(pattern)
            )
        if jurisdiction is not None:
            stmt = stmt.where(RegulatoryAuthority.jurisdiction == jurisdiction)
        if verification_status is not None:
            stmt = stmt.where(
                RegulatoryAuthority.verification_status == verification_status
            )
        return stmt
