"""Repository for data drift records."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.ml_intelligence.models.data_drift_record import DataDriftRecord


class DataDriftRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> DataDriftRecord | None:
        record = self._session.get(DataDriftRecord, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        model_id: uuid.UUID | None = None,
        feature_name: str | None = None,
        severity: str | None = None,
        resolved: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DataDriftRecord]:
        stmt = select(DataDriftRecord).where(
            or_(
                DataDriftRecord.organisation_id.is_(None),
                DataDriftRecord.organisation_id == organisation_id,
            )
        )
        if model_id is not None:
            stmt = stmt.where(DataDriftRecord.model_id == model_id)
        if feature_name is not None:
            stmt = stmt.where(DataDriftRecord.feature_name == feature_name)
        if severity is not None:
            stmt = stmt.where(DataDriftRecord.severity == severity)
        if resolved is not None:
            stmt = stmt.where(DataDriftRecord.resolved == resolved)
        stmt = (
            stmt.order_by(DataDriftRecord.detected_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(DataDriftRecord.id)).where(
            or_(
                DataDriftRecord.organisation_id.is_(None),
                DataDriftRecord.organisation_id == organisation_id,
            )
        )
        for column, value in filters.items():
            if hasattr(DataDriftRecord, column) and value is not None:
                stmt = stmt.where(getattr(DataDriftRecord, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, record: DataDriftRecord) -> DataDriftRecord:
        self._session.add(record)
        self._session.flush()
        return record

    def update(self, record: DataDriftRecord) -> DataDriftRecord:
        self._session.add(record)
        self._session.flush()
        return record

    def delete(self, record: DataDriftRecord) -> None:
        self._session.delete(record)
        self._session.flush()

    @staticmethod
    def _visible(record: DataDriftRecord, organisation_id: uuid.UUID | None) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id
