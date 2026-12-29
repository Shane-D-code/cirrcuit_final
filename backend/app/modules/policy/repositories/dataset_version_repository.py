"""Repository for dataset versions."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.policy.models.dataset_version import DatasetVersion


class DatasetVersionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        dataset_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> DatasetVersion | None:
        dataset = self._session.get(DatasetVersion, dataset_id)
        if dataset is None:
            return None
        if not self._visible(dataset, organisation_id):
            return None
        return dataset

    def list(
        self,
        organisation_id: uuid.UUID | None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DatasetVersion]:
        stmt = select(DatasetVersion).where(
            or_(
                DatasetVersion.organisation_id.is_(None),
                DatasetVersion.organisation_id == organisation_id,
            )
        )
        stmt = (
            stmt.order_by(DatasetVersion.created_at.desc()).offset(offset).limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(DatasetVersion.id)).where(
            or_(
                DatasetVersion.organisation_id.is_(None),
                DatasetVersion.organisation_id == organisation_id,
            )
        )
        for column, value in filters.items():
            if hasattr(DatasetVersion, column) and value is not None:
                stmt = stmt.where(getattr(DatasetVersion, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, dataset: DatasetVersion) -> DatasetVersion:
        self._session.add(dataset)
        self._session.flush()
        return dataset

    def delete(self, dataset: DatasetVersion) -> None:
        self._session.delete(dataset)
        self._session.flush()

    @staticmethod
    def _visible(dataset: DatasetVersion, organisation_id: uuid.UUID | None) -> bool:
        if dataset.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return dataset.organisation_id == organisation_id
