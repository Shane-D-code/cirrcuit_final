"""Repository for material aliases.

All reads are organisation-scoped or global-reference visible.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.material_alias import MaterialAlias


class MaterialAliasRepository:
    """Tenant-scoped repository for material aliases."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, alias_id: uuid.UUID) -> MaterialAlias | None:
        return self._session.get(MaterialAlias, alias_id)

    def get_by_concept(
        self,
        concept_id: uuid.UUID,
        *,
        organisation_id: uuid.UUID | None = None,
    ) -> list[MaterialAlias]:
        stmt = select(MaterialAlias).where(
            MaterialAlias.material_concept_id == concept_id
        )
        if organisation_id is not None:
            stmt = stmt.where(
                (MaterialAlias.organisation_id == organisation_id)
                | (MaterialAlias.organisation_id.is_(None))
            )
        stmt = stmt.order_by(MaterialAlias.alias_name.asc())
        return list(self._session.scalars(stmt).all())

    def list_aliases(
        self,
        *,
        organisation_id: uuid.UUID,
        search: str | None = None,
        concept_id: uuid.UUID | None = None,
        verified_only: bool = False,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[MaterialAlias], int]:
        stmt = select(MaterialAlias).where(
            (MaterialAlias.organisation_id == organisation_id)
            | (MaterialAlias.organisation_id.is_(None))
        )
        if concept_id is not None:
            stmt = stmt.where(MaterialAlias.material_concept_id == concept_id)
        if verified_only:
            stmt = stmt.where(MaterialAlias.is_verified.is_(True))
        if search and search.strip():
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(MaterialAlias.alias_name.ilike(pattern))

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = int(self._session.scalar(count_stmt) or 0)

        page = max(1, page)
        page_size = max(1, min(page_size, 200))
        stmt = (
            stmt.order_by(MaterialAlias.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self._session.scalars(stmt).all()), total

    def find_by_name(
        self,
        *,
        concept_id: uuid.UUID,
        alias_name: str,
        organisation_id: uuid.UUID | None = None,
    ) -> MaterialAlias | None:
        stmt = select(MaterialAlias).where(
            MaterialAlias.material_concept_id == concept_id,
            MaterialAlias.alias_name == alias_name.strip(),
        )
        if organisation_id is not None:
            stmt = stmt.where(
                (MaterialAlias.organisation_id == organisation_id)
                | (MaterialAlias.organisation_id.is_(None))
            )
        return self._session.scalar(stmt)

    def create(self, alias: MaterialAlias) -> MaterialAlias:
        self._session.add(alias)
        self._session.flush()
        return alias

    def update(self, alias: MaterialAlias) -> MaterialAlias:
        alias.updated_at = __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        )
        self._session.flush()
        return alias

    def delete(self, alias: MaterialAlias) -> None:
        self._session.delete(alias)
        self._session.flush()
