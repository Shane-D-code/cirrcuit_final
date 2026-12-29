"""Repositories for Phase 9C forecasting."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.ml_intelligence.models.forecast import (
    ForecastAccuracy,
    ForecastRecord,
)


class ForecastRecordRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> ForecastRecord | None:
        record = self._session.get(ForecastRecord, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        forecast_type: str | None = None,
        material_category: str | None = None,
        geographic_scope: str | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ForecastRecord]:
        stmt = select(ForecastRecord).where(
            or_(
                ForecastRecord.organisation_id.is_(None),
                ForecastRecord.organisation_id == organisation_id,
            )
        )
        if forecast_type is not None:
            stmt = stmt.where(ForecastRecord.forecast_type == forecast_type)
        if material_category is not None:
            stmt = stmt.where(ForecastRecord.material_category == material_category)
        if geographic_scope is not None:
            stmt = stmt.where(ForecastRecord.geographic_scope == geographic_scope)
        if status is not None:
            stmt = stmt.where(ForecastRecord.status == status)
        stmt = (
            stmt.order_by(ForecastRecord.generated_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(ForecastRecord.id)).where(
            or_(
                ForecastRecord.organisation_id.is_(None),
                ForecastRecord.organisation_id == organisation_id,
            )
        )
        for column, value in filters.items():
            if hasattr(ForecastRecord, column) and value is not None:
                stmt = stmt.where(getattr(ForecastRecord, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, record: ForecastRecord) -> ForecastRecord:
        self._session.add(record)
        self._session.flush()
        return record

    def update(self, record: ForecastRecord) -> ForecastRecord:
        self._session.add(record)
        self._session.flush()
        return record

    @staticmethod
    def _visible(record: ForecastRecord, organisation_id: uuid.UUID | None) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id

    def mark_stale(
        self,
        organisation_id: uuid.UUID | None,
        older_than: datetime,
    ) -> int:
        """Mark forecasts as stale if generated before older_than."""
        from sqlalchemy import update

        stmt = (
            update(ForecastRecord)
            .where(
                or_(
                    ForecastRecord.organisation_id.is_(None),
                    ForecastRecord.organisation_id == organisation_id,
                ),
                ForecastRecord.status == "current",
                ForecastRecord.generated_at < older_than,
            )
            .values(status="stale", updated_at=func.now())
        )
        result = self._session.execute(stmt)
        return result.rowcount or 0


class ForecastAccuracyRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> ForecastAccuracy | None:
        record = self._session.get(ForecastAccuracy, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        forecast_record_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ForecastAccuracy]:
        stmt = select(ForecastAccuracy).where(
            or_(
                ForecastAccuracy.organisation_id.is_(None),
                ForecastAccuracy.organisation_id == organisation_id,
            )
        )
        if forecast_record_id is not None:
            stmt = stmt.where(ForecastAccuracy.forecast_record_id == forecast_record_id)
        stmt = (
            stmt.order_by(ForecastAccuracy.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def add(self, record: ForecastAccuracy) -> ForecastAccuracy:
        self._session.add(record)
        self._session.flush()
        return record

    @staticmethod
    def _visible(record: ForecastAccuracy, organisation_id: uuid.UUID | None) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id
