"""Phase 2: Permit repository."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.permit import Permit


class PermitRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, permit_id: UUID) -> Permit | None:
        return self._session.get(Permit, permit_id)

    def list_for_organisation(self, organisation_id: UUID) -> list[Permit]:
        return list(
            self._session.scalars(
                select(Permit).where(Permit.organisation_id == organisation_id)
            )
        )

    def list_for_facility(self, facility_id: UUID) -> list[Permit]:
        return list(
            self._session.scalars(
                select(Permit).where(Permit.facility_id == facility_id)
            )
        )

    def list_expiring_before(self, before_date: date) -> list[Permit]:
        """Permits expiring on or before the given date that are APPROVED."""
        return list(
            self._session.scalars(
                select(Permit).where(
                    Permit.expiry_date <= before_date,
                    Permit.review_status == "APPROVED",
                )
            )
        )

    def list_expired(self) -> list[Permit]:
        """Approved permits whose expiry_date is in the past."""
        today = date.today()
        return list(
            self._session.scalars(
                select(Permit).where(
                    Permit.expiry_date < today,
                    Permit.review_status == "APPROVED",
                )
            )
        )

    def add(self, permit: Permit) -> Permit:
        self._session.add(permit)
        self._session.flush()
        return permit
