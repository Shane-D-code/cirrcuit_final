"""Repository for regulatory sources.

Sources are scoped through their authority's organisation.  The organisation
is always derived from the caller, never from client input.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.modules.policy.models.regulatory_authority import RegulatoryAuthority
from app.modules.policy.models.regulatory_source import RegulatorySource


class RegulatorySourceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        source_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> RegulatorySource | None:
        source = self._session.get(RegulatorySource, source_id)
        if source is None:
            return None
        if not self._visible(source, organisation_id):
            return None
        return source

    def list(
        self,
        organisation_id: uuid.UUID | None,
        authority_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[RegulatorySource]:
        stmt = select(RegulatorySource).options(joinedload(RegulatorySource.authority))
        # Scope through the authority's organisation.
        if organisation_id is not None:
            stmt = stmt.where(
                or_(
                    RegulatorySource.authority.has(
                        RegulatoryAuthority.organisation_id.is_(None)
                    ),
                    RegulatorySource.authority.has(
                        RegulatoryAuthority.organisation_id == organisation_id
                    ),
                )
            )
        if authority_id is not None:
            stmt = stmt.where(RegulatorySource.authority_id == authority_id)
        stmt = stmt.order_by(RegulatorySource.name.asc()).offset(offset).limit(limit)
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        authority_id: uuid.UUID | None = None,
    ) -> int:
        stmt = select(func.count(RegulatorySource.id))
        if organisation_id is not None:
            stmt = stmt.where(
                or_(
                    RegulatorySource.authority.has(
                        RegulatoryAuthority.organisation_id.is_(None)
                    ),
                    RegulatorySource.authority.has(
                        RegulatoryAuthority.organisation_id == organisation_id
                    ),
                )
            )
        if authority_id is not None:
            stmt = stmt.where(RegulatorySource.authority_id == authority_id)
        return self._session.scalar(stmt) or 0

    def add(self, source: RegulatorySource) -> RegulatorySource:
        self._session.add(source)
        self._session.flush()
        return source

    def delete(self, source: RegulatorySource) -> None:
        self._session.delete(source)
        self._session.flush()

    # ------------------------------------------------------------------ helpers

    @staticmethod
    def _visible(source: RegulatorySource, organisation_id: uuid.UUID | None) -> bool:
        if source.authority is None:
            return False
        if source.authority.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return source.authority.organisation_id == organisation_id
