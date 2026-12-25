"""Batch 04: IndustrialProcess repository."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.knowledge_graph.models.industrial_process import (
    IndustrialProcess,
    IndustrialProcessVersion,
)


class IndustrialProcessRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, process_id: UUID) -> IndustrialProcess | None:
        return self._session.get(IndustrialProcess, process_id)

    def list_processes(
        self,
        *,
        organisation_id: UUID | None = None,
        facility_id: UUID | None = None,
        process_category: str | None = None,
        industrial_sector: str | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[IndustrialProcess]:
        statement = select(IndustrialProcess)
        conditions: list[Any] = []
        if organisation_id is not None:
            conditions.append(IndustrialProcess.organisation_id == organisation_id)
        if facility_id is not None:
            conditions.append(IndustrialProcess.facility_id == facility_id)
        if process_category is not None:
            conditions.append(IndustrialProcess.process_category == process_category)
        if industrial_sector is not None:
            conditions.append(IndustrialProcess.industrial_sector == industrial_sector)
        if status is not None:
            conditions.append(IndustrialProcess.status == status)
        if conditions:
            statement = statement.where(*conditions)
        statement = (
            statement.order_by(IndustrialProcess.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self._session.scalars(statement).all())

    def count_processes(
        self,
        *,
        organisation_id: UUID | None = None,
        facility_id: UUID | None = None,
        process_category: str | None = None,
        industrial_sector: str | None = None,
        status: str | None = None,
    ) -> int:
        statement = select(func.count()).select_from(IndustrialProcess)
        conditions: list[Any] = []
        if organisation_id is not None:
            conditions.append(IndustrialProcess.organisation_id == organisation_id)
        if facility_id is not None:
            conditions.append(IndustrialProcess.facility_id == facility_id)
        if process_category is not None:
            conditions.append(IndustrialProcess.process_category == process_category)
        if industrial_sector is not None:
            conditions.append(IndustrialProcess.industrial_sector == industrial_sector)
        if status is not None:
            conditions.append(IndustrialProcess.status == status)
        if conditions:
            statement = statement.where(*conditions)
        return int(self._session.scalar(statement) or 0)

    def add(self, process: IndustrialProcess) -> IndustrialProcess:
        self._session.add(process)
        self._session.flush()
        return process

    def add_version(
        self, version: IndustrialProcessVersion
    ) -> IndustrialProcessVersion:
        self._session.add(version)
        self._session.flush()
        return version

    def delete(self, process: IndustrialProcess) -> None:
        self._session.delete(process)
        self._session.flush()
