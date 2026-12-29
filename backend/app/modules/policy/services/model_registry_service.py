"""Model registry, dataset and evaluation services (Milestone 8C).

Tracks model name, version, type, dataset version, evaluation metrics,
human correction rate, hallucination rate, unsupported-claim rate, citation
correctness and approval status. Fine-tuning is conditional on adequate
reviewed data, clear task definition, dataset quality, legal permission,
evaluation baseline and measurable improvement. No foundation model is
trained from scratch.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.user import User, UserRole
from app.modules.policy.models.dataset_version import DatasetVersion
from app.modules.policy.models.evaluation_result import EvaluationResult
from app.modules.policy.models.model_registry import ModelRegistry
from app.modules.policy.repositories import (
    DatasetVersionRepository,
    EvaluationResultRepository,
    ModelRegistryRepository,
)
from app.services.audit_service import record_audit_event

_MODEL_WRITE_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST})
_MODEL_REVIEW_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST})


class ModelRegistryService:
    """ML model registry CRUD and approval workflow."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._models = ModelRegistryRepository(session)
        self._datasets = DatasetVersionRepository(session)
        self._evaluations = EvaluationResultRepository(session)

    # ---- authorisation ----

    @staticmethod
    def _require_write(user: User) -> None:
        if user.role not in _MODEL_WRITE_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only administrators and analysts may manage models.",
            )

    @staticmethod
    def _require_review(user: User) -> None:
        if user.role not in _MODEL_REVIEW_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only administrators and analysts may approve models.",
            )

    # ---- model CRUD ----

    def create_model(
        self,
        *,
        current_user: User,
        model_name: str,
        model_version: str,
        model_type: str,
        description: str | None = None,
        dataset_version_id: UUID | None = None,
        evaluation_config: dict[str, Any] | None = None,
        artefact_hash: str | None = None,
        artefact_path: str | None = None,
        deployment_status: str = "candidate",
        approval_status: str = "candidate",
        known_limitations: str | None = None,
    ) -> ModelRegistry:
        self._require_write(current_user)

        existing = self._models.list(
            organisation_id=current_user.organisation_id,
            limit=1,
            offset=0,
        )
        for m in existing:
            if (
                m.model_name == model_name
                and m.model_version == model_version
                and (
                    m.organisation_id == current_user.organisation_id
                    or m.organisation_id is None
                )
            ):
                raise ConflictError(
                    "duplicate_model",
                    "A model with this name and version already exists.",
                    details={"model_name": model_name, "model_version": model_version},
                )

        model = ModelRegistry(
            organisation_id=current_user.organisation_id,
            model_name=model_name.strip(),
            model_version=model_version.strip(),
            model_type=model_type,
            description=description,
            dataset_version_id=dataset_version_id,
            evaluation_config=evaluation_config or {},
            artefact_hash=artefact_hash,
            artefact_path=artefact_path,
            deployment_status=deployment_status,
            approval_status=approval_status,
            known_limitations=known_limitations,
        )
        self._models.add(model)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.model_registered",
            entity_type="model_registry",
            entity_id=model.id,
            metadata={
                "model_name": model.model_name,
                "model_version": model.model_version,
            },
        )
        self._session.commit()
        self._session.refresh(model)
        return model

    def get_model(
        self,
        *,
        organisation_id: UUID,
        model_id: UUID,
    ) -> ModelRegistry | None:
        return self._models.get_by_id(model_id, organisation_id)

    def list_models(
        self,
        *,
        organisation_id: UUID,
        model_type: str | None = None,
        deployment_status: str | None = None,
        approval_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ModelRegistry]:
        return self._models.list(
            organisation_id=organisation_id,
            model_type=model_type,
            deployment_status=deployment_status,
            approval_status=approval_status,
            limit=limit,
            offset=offset,
        )

    def approve_model(
        self,
        *,
        current_user: User,
        model_id: UUID,
        approval_status: str,
    ) -> ModelRegistry:
        self._require_review(current_user)
        model = self._models.get_by_id(
            model_id=model_id,
            organisation_id=current_user.organisation_id,
        )
        if model is None:
            raise NotFoundError("model_not_found", "Model not found.")
        valid = frozenset(
            {"candidate", "evaluated", "approved", "deprecated", "retired"}
        )
        if approval_status not in valid:
            raise ConflictError(
                "invalid_status",
                f"Status must be one of {sorted(valid)}.",
                details={"approval_status": approval_status},
            )
        model.approval_status = approval_status
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action=f"policy.model_{approval_status}",
            entity_type="model_registry",
            entity_id=model.id,
            metadata={"model_name": model.model_name, "new_status": approval_status},
        )
        self._session.commit()
        self._session.refresh(model)
        return model

    # ---- dataset CRUD ----

    def create_dataset(
        self,
        *,
        current_user: User,
        dataset_name: str,
        version: str,
        description: str | None = None,
        task_definition: str | None = None,
        row_count: int = 0,
        train_val_test_split: dict[str, Any] | None = None,
        quality_notes: str | None = None,
        legal_reviewed: bool = False,
    ) -> DatasetVersion:
        self._require_write(current_user)
        dataset = DatasetVersion(
            organisation_id=current_user.organisation_id,
            dataset_name=dataset_name.strip(),
            version=version.strip(),
            description=description,
            task_definition=task_definition,
            row_count=row_count,
            train_val_test_split=train_val_test_split or {},
            quality_notes=quality_notes,
            legal_reviewed=legal_reviewed,
        )
        self._datasets.add(dataset)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.dataset_created",
            entity_type="dataset_version",
            entity_id=dataset.id,
            metadata={"dataset_name": dataset.dataset_name, "version": dataset.version},
        )
        self._session.commit()
        self._session.refresh(dataset)
        return dataset

    def list_datasets(
        self,
        *,
        organisation_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DatasetVersion]:
        return self._datasets.list(
            organisation_id=organisation_id, limit=limit, offset=offset
        )

    # ---- evaluation CRUD ----

    def create_evaluation(
        self,
        *,
        current_user: User,
        model_id: UUID,
        dataset_version_id: UUID,
        evaluation_config: dict[str, Any] | None = None,
        metrics: dict[str, Any] | None = None,
        human_correction_rate: float | None = None,
        hallucination_rate: float | None = None,
        unsupported_claim_rate: float | None = None,
        citation_correctness: float | None = None,
        approval_status: str = "pending",
        review_notes: str | None = None,
    ) -> EvaluationResult:
        self._require_write(current_user)
        model = self._models.get_by_id(
            model_id=model_id,
            organisation_id=current_user.organisation_id,
        )
        if model is None:
            raise NotFoundError("model_not_found", "Model not found.")
        eval_result = EvaluationResult(
            model_id=model_id,
            dataset_version_id=dataset_version_id,
            evaluation_config=evaluation_config or {},
            metrics=metrics or {},
            human_correction_rate=human_correction_rate,
            hallucination_rate=hallucination_rate,
            unsupported_claim_rate=unsupported_claim_rate,
            citation_correctness=citation_correctness,
            approval_status=approval_status,
            review_notes=review_notes,
        )
        self._evaluations.add(eval_result)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.evaluation_created",
            entity_type="evaluation_result",
            entity_id=eval_result.id,
            metadata={"model_id": str(model_id), "approval_status": approval_status},
        )
        self._session.commit()
        self._session.refresh(eval_result)
        return eval_result

    def list_evaluations(
        self,
        *,
        organisation_id: UUID,
        model_id: UUID | None = None,
        dataset_version_id: UUID | None = None,
        approval_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[EvaluationResult]:
        return self._evaluations.list(
            organisation_id=organisation_id,
            model_id=model_id,
            dataset_version_id=dataset_version_id,
            approval_status=approval_status,
            limit=limit,
            offset=offset,
        )

    def approve_evaluation(
        self,
        *,
        current_user: User,
        evaluation_id: UUID,
        approval_status: str,
    ) -> EvaluationResult:
        self._require_review(current_user)
        eval_result = self._evaluations.get_by_id(
            eval_id=evaluation_id,
            organisation_id=current_user.organisation_id,
        )
        if eval_result is None:
            raise NotFoundError("evaluation_not_found", "Evaluation not found.")
        valid = frozenset({"pending", "evaluated", "approved", "deprecated", "retired"})
        if approval_status not in valid:
            raise ConflictError(
                "invalid_status",
                f"Status must be one of {sorted(valid)}.",
                details={"approval_status": approval_status},
            )
        eval_result.approval_status = approval_status
        eval_result.reviewed_by_user_id = current_user.id
        from datetime import UTC, datetime

        eval_result.reviewed_at = datetime.now(UTC)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action=f"policy.evaluation_{approval_status}",
            entity_type="evaluation_result",
            entity_id=eval_result.id,
            metadata={"new_status": approval_status},
        )
        self._session.commit()
        self._session.refresh(eval_result)
        return eval_result
