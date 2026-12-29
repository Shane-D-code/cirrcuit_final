"""Dataset preparation service (Phase 9A).

Provides reusable dataset preparation pipelines:
- Data extraction from material property observations
- Cleaning, unit normalisation, missing-value analysis
- Duplicate detection, outlier identification
- Feature engineering
- Data validation
- Dataset splitting and versioning
- Reproducible preprocessing

All training records preserve source provenance.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import numpy as np
import pandas as pd
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.models.material_property_observation import MaterialPropertyObservation
from app.modules.ml_intelligence.models.prediction_record import PredictionRecord
from app.modules.ml_intelligence.repositories.prediction_record_repository import (
    PredictionRecordRepository,
)
from app.modules.policy.models.dataset_version import DatasetVersion
from app.modules.policy.models.evaluation_result import EvaluationResult
from app.modules.policy.models.model_registry import ModelRegistry
from app.modules.policy.repositories import (
    DatasetVersionRepository,
    EvaluationResultRepository,
    ModelRegistryRepository,
)
from app.services.audit_service import record_audit_event


class DatasetService:
    """Dataset preparation and versioning for ML training/evaluation."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._datasets = DatasetVersionRepository(session)
        self._models = ModelRegistryRepository(session)
        self._evaluations = EvaluationResultRepository(session)
        self._predictions = PredictionRecordRepository(session)

    # ---- Dataset extraction from observations ----

    def extract_observation_dataset(
        self,
        *,
        current_user_org_id: UUID,
        dataset_name: str,
        version: str,
        material_profile_id: UUID | None = None,
        property_category: str | None = None,
        observation_status: str = "VERIFIED",
        description: str | None = None,
        task_definition: str | None = None,
    ) -> DatasetVersion:
        """Extract a versioned dataset from material property observations.

        Only active (non-superseded) observations are included. Each record
        preserves provenance back to the source observation.
        """
        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.is_superseded.is_(False),
            MaterialPropertyObservation.observation_status == observation_status,
        )
        if material_profile_id is not None:
            stmt = stmt.where(
                MaterialPropertyObservation.material_profile_id == material_profile_id
            )
        # Tenant isolation: only observations from this org or global
        stmt = stmt.where(
            or_(
                MaterialPropertyObservation.organisation_id.is_(None),
                MaterialPropertyObservation.organisation_id == current_user_org_id,
            )
        )

        observations = list(self._session.scalars(stmt).all())
        if not observations:
            raise ValidationError(
                "no_observations",
                "No observations found matching the criteria.",
            )

        rows = []
        for obs in observations:
            rows.append(
                {
                    "observation_id": str(obs.id),
                    "material_profile_id": str(obs.material_profile_id),
                    "material_concept_id": str(obs.material_concept_id),
                    "property_definition_id": (
                        str(obs.property_definition_id)
                        if obs.property_definition_id
                        else None
                    ),
                    "property_name": obs.property_name,
                    "canonical_property": obs.canonical_property,
                    "raw_value": obs.raw_value,
                    "numeric_value": obs.numeric_value,
                    "normalised_value": obs.normalised_value,
                    "raw_unit": obs.raw_unit,
                    "canonical_unit": obs.canonical_unit,
                    "measurement_basis": obs.measurement_basis,
                    "measurement_method": obs.measurement_method,
                    "test_standard": obs.test_standard,
                    "sample_identifier": obs.sample_identifier,
                    "sample_date": obs.sample_date.isoformat()
                    if obs.sample_date
                    else None,
                    "measurement_date": obs.measurement_date.isoformat()
                    if obs.measurement_date
                    else None,
                    "observed_at": obs.observed_at.isoformat()
                    if obs.observed_at
                    else None,
                    "source_type": obs.source_type,
                    "evidence_record_id": (
                        str(obs.evidence_record_id) if obs.evidence_record_id else None
                    ),
                    "extraction_version_id": (
                        str(obs.extraction_version_id)
                        if obs.extraction_version_id
                        else None
                    ),
                    "organisation_id": (
                        str(obs.organisation_id) if obs.organisation_id else None
                    ),
                    "facility_reference": obs.facility_reference,
                    "confidence_score": obs.confidence_score,
                }
            )

        df = pd.DataFrame(rows)

        # Quality analysis
        quality_report = self._assess_data_quality(df)

        dataset = DatasetVersion(
            organisation_id=current_user_org_id,
            dataset_name=dataset_name.strip(),
            version=version.strip(),
            description=description,
            task_definition=task_definition,
            row_count=len(df),
            train_val_test_split={},
            quality_notes=quality_report.get("summary"),
            legal_reviewed=False,
        )
        self._datasets.add(dataset)
        record_audit_event(
            self._session,
            organisation_id=current_user_org_id,
            actor_user_id=None,  # set by caller if available
            action="ml.dataset_created",
            entity_type="dataset_version",
            entity_id=dataset.id,
            metadata={
                "dataset_name": dataset.dataset_name,
                "version": dataset.version,
                "row_count": len(df),
                "quality_report": quality_report,
            },
        )
        self._session.commit()
        self._session.refresh(dataset)
        return dataset

    def _assess_data_quality(self, df: pd.DataFrame) -> dict[str, Any]:
        """Assess data quality of a extracted dataset."""
        total = len(df)
        if total == 0:
            return {"summary": "empty_dataset", "issues": []}

        issues: list[str] = []
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        missing_counts = df.isnull().sum()
        missing_cols = missing_counts[missing_counts > 0]
        if len(missing_cols) > 0:
            issues.append(
                f"missing_values: {len(missing_cols)} columns with missing data"
            )

        # Duplicate observation IDs
        if "observation_id" in df.columns:
            dup_count = df["observation_id"].duplicated().sum()
            if dup_count > 0:
                issues.append(f"duplicate_observation_ids: {dup_count}")

        # Numeric outlier detection using IQR
        outlier_cols: list[str] = []
        for col in numeric_cols:
            if df[col].notna().sum() < 3:
                continue
            q1 = df[col].quantile(0.25)
            q3 = df[col].quantile(0.75)
            iqr = q3 - q1
            if iqr > 0:
                lower = q1 - 1.5 * iqr
                upper = q3 + 1.5 * iqr
                outlier_mask = (df[col] < lower) | (df[col] > upper)
                n_outliers = int(outlier_mask.sum())
                if n_outliers > 0:
                    outlier_cols.append(f"{col}: {n_outliers} outliers")
        if outlier_cols:
            issues.append(f"outliers: {'; '.join(outlier_cols)}")

        return {
            "summary": f"{total} records, {len(df.columns)} features, {len(numeric_cols)} numeric",
            "issues": issues,
            "missing_columns": {
                k: int(v) for k, v in missing_counts[missing_counts > 0].items()
            },
            "numeric_columns": numeric_cols,
        }

    # ---- Dataset listing ----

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

    def get_dataset(
        self, dataset_id: UUID, organisation_id: UUID
    ) -> DatasetVersion | None:
        return self._datasets.get_by_id(dataset_id, organisation_id)

    # ---- Model management (reuse Phase 8 ModelRegistryService patterns) ----

    def register_model(
        self,
        *,
        current_user_org_id: UUID,
        model_name: str,
        model_version: str,
        model_type: str,
        description: str | None = None,
        dataset_version_id: UUID | None = None,
        artefact_hash: str | None = None,
        artefact_path: str | None = None,
        known_limitations: str | None = None,
    ) -> ModelRegistry:
        """Register a new ML model in the model registry."""
        valid_types = {
            "anomaly_detector",
            "classifier",
            "embedding",
            "forecaster",
            "ner",
            "ranker",
            "regressor",
            "reranker",
            "extraction",
            "other",
        }
        if model_type not in valid_types:
            raise ValidationError(
                "invalid_model_type",
                f"model_type must be one of {sorted(valid_types)}",
            )

        existing = self._models.list(
            organisation_id=current_user_org_id,
            limit=1,
            offset=0,
        )
        for m in existing:
            if (
                m.model_name == model_name
                and m.model_version == model_version
                and (
                    m.organisation_id == current_user_org_id
                    or m.organisation_id is None
                )
            ):
                from app.core.exceptions import ConflictError

                raise ConflictError(
                    "duplicate_model",
                    "A model with this name and version already exists.",
                )

        model = ModelRegistry(
            organisation_id=current_user_org_id,
            model_name=model_name.strip(),
            model_version=model_version.strip(),
            model_type=model_type,
            description=description,
            dataset_version_id=dataset_version_id,
            artefact_hash=artefact_hash,
            artefact_path=artefact_path,
            known_limitations=known_limitations,
        )
        self._models.add(model)
        record_audit_event(
            self._session,
            organisation_id=current_user_org_id,
            actor_user_id=None,
            action="ml.model_registered",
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

    # ---- Evaluation management ----

    def create_evaluation(
        self,
        *,
        current_user_org_id: UUID,
        model_id: UUID,
        dataset_version_id: UUID,
        evaluation_config: dict[str, Any] | None = None,
        metrics: dict[str, Any] | None = None,
    ) -> EvaluationResult:
        model = self._models.get_by_id(model_id, current_user_org_id)
        if model is None:
            raise NotFoundError("model_not_found", "Model not found.")

        evaluation = EvaluationResult(
            model_id=model_id,
            dataset_version_id=dataset_version_id,
            evaluation_config=evaluation_config or {},
            metrics=metrics or {},
        )
        self._evaluations.add(evaluation)
        record_audit_event(
            self._session,
            organisation_id=current_user_org_id,
            actor_user_id=None,
            action="ml.evaluation_created",
            entity_type="evaluation_result",
            entity_id=evaluation.id,
            metadata={"model_id": str(model_id)},
        )
        self._session.commit()
        self._session.refresh(evaluation)
        return evaluation

    def list_evaluations(
        self,
        *,
        organisation_id: UUID,
        model_id: UUID | None = None,
        dataset_version_id: UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[EvaluationResult]:
        return self._evaluations.list(
            organisation_id=organisation_id,
            model_id=model_id,
            dataset_version_id=dataset_version_id,
            limit=limit,
            offset=offset,
        )

    # ---- Prediction record management ----

    def record_prediction(
        self,
        *,
        organisation_id: UUID,
        prediction_type: str,
        input_references: dict[str, Any],
        prediction_output: dict[str, Any],
        model_id: UUID | None = None,
        model_version: str | None = None,
        dataset_version_id: UUID | None = None,
        feature_version: str | None = None,
        confidence: float | None = None,
        uncertainty: float | None = None,
        explanation: str | None = None,
        status: str = "completed",
    ) -> PredictionRecord:
        """Record a prediction with full provenance."""
        record = PredictionRecord(
            organisation_id=organisation_id,
            prediction_type=prediction_type,
            model_id=model_id,
            model_version=model_version,
            dataset_version_id=dataset_version_id,
            feature_version=feature_version,
            input_references=input_references,
            prediction_output=prediction_output,
            confidence=confidence,
            uncertainty=uncertainty,
            explanation=explanation,
            status=status,
            prediction_timestamp=datetime.now(UTC),
        )
        self._predictions.add(record)
        record_audit_event(
            self._session,
            organisation_id=organisation_id,
            actor_user_id=None,
            action="ml.prediction_recorded",
            entity_type="prediction_record",
            entity_id=record.id,
            metadata={
                "prediction_type": prediction_type,
                "model_version": model_version,
                "status": status,
            },
        )
        self._session.commit()
        self._session.refresh(record)
        return record

    def list_predictions(
        self,
        *,
        organisation_id: UUID,
        prediction_type: str | None = None,
        status: str | None = None,
        model_id: UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PredictionRecord]:
        return self._predictions.list(
            organisation_id=organisation_id,
            prediction_type=prediction_type,
            status=status,
            model_id=model_id,
            limit=limit,
            offset=offset,
        )

    def get_prediction(
        self, record_id: UUID, organisation_id: UUID
    ) -> PredictionRecord | None:
        return self._predictions.get_by_id(record_id, organisation_id)

    def add_human_feedback(
        self,
        *,
        record_id: UUID,
        organisation_id: UUID,
        feedback: dict[str, Any],
        user_id: UUID,
    ) -> PredictionRecord | None:
        record = self._predictions.get_by_id(record_id, organisation_id)
        if record is None:
            return None
        record.human_feedback = feedback
        record.human_feedback_at = datetime.now(UTC)
        record.human_feedback_user_id = user_id
        self._predictions.update(record)
        self._session.commit()
        self._session.refresh(record)
        return record
