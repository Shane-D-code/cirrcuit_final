"""Repository for model registry entries."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.policy.models.model_registry import ModelRegistry


class ModelRegistryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        model_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> ModelRegistry | None:
        model = self._session.get(ModelRegistry, model_id)
        if model is None:
            return None
        if not self._visible(model, organisation_id):
            return None
        return model

    def list(
        self,
        organisation_id: uuid.UUID | None,
        model_type: str | None = None,
        deployment_status: str | None = None,
        approval_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ModelRegistry]:
        stmt = select(ModelRegistry).where(
            or_(
                ModelRegistry.organisation_id.is_(None),
                ModelRegistry.organisation_id == organisation_id,
            )
        )
        if model_type is not None:
            stmt = stmt.where(ModelRegistry.model_type == model_type)
        if deployment_status is not None:
            stmt = stmt.where(ModelRegistry.deployment_status == deployment_status)
        if approval_status is not None:
            stmt = stmt.where(ModelRegistry.approval_status == approval_status)
        stmt = (
            stmt.order_by(ModelRegistry.created_at.desc()).offset(offset).limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(ModelRegistry.id)).where(
            or_(
                ModelRegistry.organisation_id.is_(None),
                ModelRegistry.organisation_id == organisation_id,
            )
        )
        for column, value in filters.items():
            if hasattr(ModelRegistry, column) and value is not None:
                stmt = stmt.where(getattr(ModelRegistry, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, model: ModelRegistry) -> ModelRegistry:
        self._session.add(model)
        self._session.flush()
        return model

    def delete(self, model: ModelRegistry) -> None:
        self._session.delete(model)
        self._session.flush()

    @staticmethod
    def _visible(model: ModelRegistry, organisation_id: uuid.UUID | None) -> bool:
        if model.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return model.organisation_id == organisation_id
