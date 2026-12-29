"""Repository for evaluation results."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.modules.policy.models.evaluation_result import EvaluationResult


class EvaluationResultRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        eval_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> EvaluationResult | None:
        stmt = (
            select(EvaluationResult)
            .options(joinedload(EvaluationResult.model))
            .where(EvaluationResult.id == eval_id)
        )
        result = self._session.scalars(stmt).first()
        if result is None:
            return None
        if not self._visible(result, organisation_id):
            return None
        return result

    def list(
        self,
        organisation_id: uuid.UUID | None,
        model_id: uuid.UUID | None = None,
        dataset_version_id: uuid.UUID | None = None,
        approval_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[EvaluationResult]:
        stmt = select(EvaluationResult).options(joinedload(EvaluationResult.model))
        if model_id is not None:
            stmt = stmt.where(EvaluationResult.model_id == model_id)
        if dataset_version_id is not None:
            stmt = stmt.where(EvaluationResult.dataset_version_id == dataset_version_id)
        if approval_status is not None:
            stmt = stmt.where(EvaluationResult.approval_status == approval_status)
        # Scope through model's organisation.
        from app.modules.policy.models.model_registry import ModelRegistry

        stmt = stmt.join(ModelRegistry).where(
            or_(
                ModelRegistry.organisation_id.is_(None),
                ModelRegistry.organisation_id == organisation_id,
            )
        )
        stmt = (
            stmt.order_by(EvaluationResult.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        **filters: Any,
    ) -> int:
        from app.modules.policy.models.model_registry import ModelRegistry

        stmt = (
            select(func.count(EvaluationResult.id))
            .join(ModelRegistry)
            .where(
                or_(
                    ModelRegistry.organisation_id.is_(None),
                    ModelRegistry.organisation_id == organisation_id,
                )
            )
        )
        for column, value in filters.items():
            if hasattr(EvaluationResult, column) and value is not None:
                stmt = stmt.where(getattr(EvaluationResult, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, evaluation: EvaluationResult) -> EvaluationResult:
        self._session.add(evaluation)
        self._session.flush()
        return evaluation

    def delete(self, evaluation: EvaluationResult) -> None:
        self._session.delete(evaluation)
        self._session.flush()

    @staticmethod
    def _visible(
        evaluation: EvaluationResult, organisation_id: uuid.UUID | None
    ) -> bool:
        if evaluation.model.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return evaluation.model.organisation_id == organisation_id
