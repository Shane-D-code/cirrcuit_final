"""Repository for standards, editions and clauses.

All reads are organisation-scoped: organisation-scoped records are visible only
to their owning organisation; global reference records (organisation_id is NULL)
are visible to all organisations. The organisation is always derived from the
caller, never from client input.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.standard import Standard, StandardClause, StandardEdition


class StandardRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    # ---- Standards ----

    def get_by_id(
        self,
        standard_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> Standard | None:
        standard = self._session.get(Standard, standard_id)
        if standard is None:
            return None
        if not self._visible(standard, organisation_id):
            return None
        return standard

    def list(
        self,
        organisation_id: uuid.UUID | None,
        search: str | None = None,
        status: str | None = None,
        verification_status: str | None = None,
        industry: str | None = None,
        material_category: str | None = None,
        application_category: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Standard]:
        stmt = select(Standard)
        stmt = stmt.where(
            or_(
                Standard.organisation_id.is_(None),
                Standard.organisation_id == organisation_id,
            )
        )
        if search and search.strip():
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                Standard.standard_id.ilike(pattern)
                | Standard.title.ilike(pattern)
                | Standard.publisher.ilike(pattern)
            )
        if status is not None:
            stmt = stmt.where(Standard.status == status)
        if verification_status is not None:
            stmt = stmt.where(Standard.verification_status == verification_status)
        if industry is not None:
            stmt = stmt.where(Standard.industry == industry)
        if material_category is not None:
            stmt = stmt.where(Standard.material_category == material_category)
        if application_category is not None:
            stmt = stmt.where(Standard.application_category == application_category)
        stmt = stmt.order_by(Standard.standard_id.asc()).offset(offset).limit(limit)
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        search: str | None = None,
        status: str | None = None,
        verification_status: str | None = None,
        industry: str | None = None,
        material_category: str | None = None,
        application_category: str | None = None,
    ) -> int:
        stmt = select(Standard)
        stmt = stmt.where(
            or_(
                Standard.organisation_id.is_(None),
                Standard.organisation_id == organisation_id,
            )
        )
        if search and search.strip():
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                Standard.standard_id.ilike(pattern)
                | Standard.title.ilike(pattern)
                | Standard.publisher.ilike(pattern)
            )
        if status is not None:
            stmt = stmt.where(Standard.status == status)
        if verification_status is not None:
            stmt = stmt.where(Standard.verification_status == verification_status)
        if industry is not None:
            stmt = stmt.where(Standard.industry == industry)
        if material_category is not None:
            stmt = stmt.where(Standard.material_category == material_category)
        if application_category is not None:
            stmt = stmt.where(Standard.application_category == application_category)
        return len(list(self._session.scalars(stmt).all()))

    def create(self, standard: Standard) -> Standard:
        self._session.add(standard)
        self._session.commit()
        return standard

    def update(self, standard: Standard) -> Standard:
        self._session.commit()
        return standard

    def delete(self, standard: Standard) -> None:
        self._session.delete(standard)
        self._session.commit()

    # ---- Editions ----

    def get_edition_by_id(
        self,
        edition_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> StandardEdition | None:
        edition = self._session.get(StandardEdition, edition_id)
        if edition is None:
            return None
        # Visibility is inherited from the parent standard.
        if not self._visible_standard(edition.standard_id, organisation_id):
            return None
        return edition

    def list_editions(
        self,
        standard_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[StandardEdition]:
        if not self._visible_standard(standard_id, organisation_id):
            return []
        stmt = select(StandardEdition).where(StandardEdition.standard_id == standard_id)
        if status is not None:
            stmt = stmt.where(StandardEdition.status == status)
        stmt = stmt.order_by(StandardEdition.edition.asc()).offset(offset).limit(limit)
        return list(self._session.scalars(stmt).all())

    def create_edition(self, edition: StandardEdition) -> StandardEdition:
        self._session.add(edition)
        self._session.commit()
        return edition

    def update_edition(self, edition: StandardEdition) -> StandardEdition:
        self._session.commit()
        return edition

    # ---- Clauses ----

    def get_clause_by_id(
        self,
        clause_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> StandardClause | None:
        clause = self._session.get(StandardClause, clause_id)
        if clause is None:
            return None
        # Visibility is inherited from the parent edition -> standard.
        if not self._visible_edition(clause.edition_id, organisation_id):
            return None
        return clause

    def list_clauses(
        self,
        edition_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
        verification_status: str | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> list[StandardClause]:
        if not self._visible_edition(edition_id, organisation_id):
            return []
        stmt = select(StandardClause).where(StandardClause.edition_id == edition_id)
        if verification_status is not None:
            stmt = stmt.where(StandardClause.verification_status == verification_status)
        stmt = (
            stmt.order_by(StandardClause.clause_number.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def create_clause(self, clause: StandardClause) -> StandardClause:
        self._session.add(clause)
        self._session.commit()
        return clause

    def update_clause(self, clause: StandardClause) -> StandardClause:
        self._session.commit()
        return clause

    # ---- Helpers ----

    def _visible(self, record: Any, organisation_id: uuid.UUID | None) -> bool:
        if record.organisation_id is None:
            return True
        return record.organisation_id == organisation_id

    def _visible_standard(
        self, standard_id: uuid.UUID, organisation_id: uuid.UUID | None
    ) -> bool:
        standard = self._session.get(Standard, standard_id)
        if standard is None:
            return False
        return self._visible(standard, organisation_id)

    def _visible_edition(
        self, edition_id: uuid.UUID, organisation_id: uuid.UUID | None
    ) -> bool:
        edition = self._session.get(StandardEdition, edition_id)
        if edition is None:
            return False
        return self._visible_standard(edition.standard_id, organisation_id)

    def _valid_date(self, value: Any) -> date | None:
        if value is None:
            return None
        if isinstance(value, date):
            return value
        text = str(value).strip()
        if not text:
            return None
        return date.fromisoformat(text)
