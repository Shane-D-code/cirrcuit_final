"""Repository for prediction records."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.ml_intelligence.models.prediction_record import PredictionRecord


class PredictionRecordRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> PredictionRecord | None:
        record = self._session.get(PredictionRecord, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        prediction_type: str | None = None,
        status: str | None = None,
        model_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PredictionRecord]:
        stmt = select(PredictionRecord).where(
            or_(
                PredictionRecord.organisation_id.is_(None),
                PredictionRecord.organisation_id == organisation_id,
            )
        )
        if prediction_type is not None:
            stmt = stmt.where(PredictionRecord.prediction_type == prediction_type)
        if status is not None:
            stmt = stmt.where(PredictionRecord.status == status)
        if model_id is not None:
            stmt = stmt.where(PredictionRecord.model_id == model_id)
        stmt = (
            stmt.order_by(PredictionRecord.prediction_timestamp.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(PredictionRecord.id)).where(
            or_(
                PredictionRecord.organisation_id.is_(None),
                PredictionRecord.organisation_id == organisation_id,
            )
        )
        for column, value in filters.items():
            if hasattr(PredictionRecord, column) and value is not None:
                stmt = stmt.where(getattr(PredictionRecord, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, record: PredictionRecord) -> PredictionRecord:
        self._session.add(record)
        self._session.flush()
        return record

    def update(self, record: PredictionRecord) -> PredictionRecord:
        self._session.add(record)
        self._session.flush()
        return record

    def delete(self, record: PredictionRecord) -> None:
        self._session.delete(record)
        self._session.flush()

    @staticmethod
    def _visible(record: PredictionRecord, organisation_id: uuid.UUID | None) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id
