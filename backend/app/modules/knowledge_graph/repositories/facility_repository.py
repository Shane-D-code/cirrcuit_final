"""Batch 04: Facility repository."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.knowledge_graph.models.facility import Facility


class FacilityRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, facility_id: UUID) -> Facility | None:
        return self._session.get(Facility, facility_id)

    def list_facilities(
        self,
        *,
        organisation_id: UUID | None = None,
        facility_type: str | None = None,
        industrial_sector: str | None = None,
        status: str | None = None,
        verification_status: str | None = None,
        search: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Facility]:
        statement = select(Facility)
        conditions: list[Any] = []
        if organisation_id is not None:
            conditions.append(Facility.organisation_id == organisation_id)
        if facility_type is not None:
            conditions.append(Facility.facility_type == facility_type)
        if industrial_sector is not None:
            conditions.append(Facility.industrial_sector == industrial_sector)
        if status is not None:
            conditions.append(Facility.status == status)
        if verification_status is not None:
            conditions.append(Facility.verification_status == verification_status)
        if search:
            like = f"%{search}%"
            conditions.append(Facility.name.ilike(like))
        if conditions:
            statement = statement.where(*conditions)
        statement = (
            statement.order_by(Facility.created_at.desc()).limit(limit).offset(offset)
        )
        return list(self._session.scalars(statement).all())

    def count_facilities(
        self,
        *,
        organisation_id: UUID | None = None,
        facility_type: str | None = None,
        industrial_sector: str | None = None,
        status: str | None = None,
        verification_status: str | None = None,
        search: str | None = None,
    ) -> int:
        statement = select(func.count()).select_from(Facility)
        conditions: list[Any] = []
        if organisation_id is not None:
            conditions.append(Facility.organisation_id == organisation_id)
        if facility_type is not None:
            conditions.append(Facility.facility_type == facility_type)
        if industrial_sector is not None:
            conditions.append(Facility.industrial_sector == industrial_sector)
        if status is not None:
            conditions.append(Facility.status == status)
        if verification_status is not None:
            conditions.append(Facility.verification_status == verification_status)
        if search:
            like = f"%{search}%"
            conditions.append(Facility.name.ilike(like))
        if conditions:
            statement = statement.where(*conditions)
        return int(self._session.scalar(statement) or 0)

    def add(self, facility: Facility) -> Facility:
        self._session.add(facility)
        self._session.flush()
        return facility

    def delete(self, facility: Facility) -> None:
        self._session.delete(facility)
        self._session.flush()
