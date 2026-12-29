"""Repositories for Phase 9B material quality intelligence."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.ml_intelligence.models.quality import (
    AnomalyReview,
    MaterialQualityAnomaly,
    QualityReview,
)


class MaterialQualityAnomalyRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> MaterialQualityAnomaly | None:
        record = self._session.get(MaterialQualityAnomaly, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        material_profile_id: uuid.UUID | None = None,
        review_status: str | None = None,
        severity: str | None = None,
        detection_method: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[MaterialQualityAnomaly]:
        stmt = select(MaterialQualityAnomaly).where(
            or_(
                MaterialQualityAnomaly.organisation_id.is_(None),
                MaterialQualityAnomaly.organisation_id == organisation_id,
            )
        )
        if material_profile_id is not None:
            stmt = stmt.where(
                MaterialQualityAnomaly.material_profile_id == material_profile_id
            )
        if review_status is not None:
            stmt = stmt.where(MaterialQualityAnomaly.review_status == review_status)
        if severity is not None:
            stmt = stmt.where(MaterialQualityAnomaly.severity == severity)
        if detection_method is not None:
            stmt = stmt.where(
                MaterialQualityAnomaly.detection_method == detection_method
            )
        stmt = (
            stmt.order_by(MaterialQualityAnomaly.detection_timestamp.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(MaterialQualityAnomaly.id)).where(
            or_(
                MaterialQualityAnomaly.organisation_id.is_(None),
                MaterialQualityAnomaly.organisation_id == organisation_id,
            )
        )
        for column, value in filters.items():
            if hasattr(MaterialQualityAnomaly, column) and value is not None:
                stmt = stmt.where(getattr(MaterialQualityAnomaly, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, record: MaterialQualityAnomaly) -> MaterialQualityAnomaly:
        self._session.add(record)
        self._session.flush()
        return record

    def update(self, record: MaterialQualityAnomaly) -> MaterialQualityAnomaly:
        self._session.add(record)
        self._session.flush()
        return record

    def delete(self, record: MaterialQualityAnomaly) -> None:
        self._session.delete(record)
        self._session.flush()

    @staticmethod
    def _visible(
        record: MaterialQualityAnomaly, organisation_id: uuid.UUID | None
    ) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id


class AnomalyReviewRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> AnomalyReview | None:
        record = self._session.get(AnomalyReview, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        anomaly_id: uuid.UUID | None = None,
        review_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AnomalyReview]:
        stmt = select(AnomalyReview).where(
            or_(
                AnomalyReview.organisation_id.is_(None),
                AnomalyReview.organisation_id == organisation_id,
            )
        )
        if anomaly_id is not None:
            stmt = stmt.where(AnomalyReview.anomaly_id == anomaly_id)
        if review_status is not None:
            stmt = stmt.where(AnomalyReview.review_status == review_status)
        stmt = (
            stmt.order_by(AnomalyReview.reviewed_at.desc()).offset(offset).limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def add(self, record: AnomalyReview) -> AnomalyReview:
        self._session.add(record)
        self._session.flush()
        return record

    def update(self, record: AnomalyReview) -> AnomalyReview:
        self._session.add(record)
        self._session.flush()
        return record

    @staticmethod
    def _visible(record: AnomalyReview, organisation_id: uuid.UUID | None) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id


class QualityReviewRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> QualityReview | None:
        record = self._session.get(QualityReview, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        prediction_record_id: uuid.UUID | None = None,
        review_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[QualityReview]:
        stmt = select(QualityReview).where(
            or_(
                QualityReview.organisation_id.is_(None),
                QualityReview.organisation_id == organisation_id,
            )
        )
        if prediction_record_id is not None:
            stmt = stmt.where(
                QualityReview.prediction_record_id == prediction_record_id
            )
        if review_status is not None:
            stmt = stmt.where(QualityReview.review_status == review_status)
        stmt = (
            stmt.order_by(QualityReview.reviewed_at.desc()).offset(offset).limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def add(self, record: QualityReview) -> QualityReview:
        self._session.add(record)
        self._session.flush()
        return record

    def update(self, record: QualityReview) -> QualityReview:
        self._session.add(record)
        self._session.flush()
        return record

    @staticmethod
    def _visible(record: QualityReview, organisation_id: uuid.UUID | None) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id
