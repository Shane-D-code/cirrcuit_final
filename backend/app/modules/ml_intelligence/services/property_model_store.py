"""Save, register and serve trained property regressors.

Only artefacts written by this module are loaded, and only when the file's
SHA-256 matches the registry row (joblib files can execute code on load).
"""

from __future__ import annotations

import hashlib
import io
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import joblib
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.policy.models.model_registry import ModelRegistry
from app.services.audit_service import record_audit_event


def _model_name(target_property: str) -> str:
    return f"property:{target_property}"[:128]


def _root():
    return get_settings().document_storage_path.parent / "models"


def save_property_model(
    session: Session,
    *,
    organisation_id: UUID,
    target_property: str,
    unit: str,
    model: Any,
    feature_names: list[str],
    metrics: dict[str, float],
    beats_baseline: bool,
    sample_count: int,
    split_strategy: str,
    global_reference_model: bool = False,
) -> ModelRegistry:
    buffer = io.BytesIO()
    joblib.dump({"model": model, "features": feature_names, "unit": unit}, buffer)
    content = buffer.getvalue()
    relative = f"{organisation_id}/{uuid4()}.joblib"
    path = _root() / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)

    record = ModelRegistry(
        organisation_id=None if global_reference_model else organisation_id,
        model_name=_model_name(target_property),
        model_version=datetime.now(UTC).strftime("%Y%m%d%H%M%S%f"),
        model_type="regressor",
        description=f"Random forest predicting {target_property}.",
        artefact_hash=hashlib.sha256(content).hexdigest(),
        artefact_path=relative,
        evaluation_config={
            "licence": "organisation-trained",
            "beats_baseline": beats_baseline,
            "sample_count": sample_count,
            "split_strategy": split_strategy,
            "features": feature_names,
        },
        evaluation_metrics=metrics,
        known_limitations="Valid only within the range of the training samples.",
    )
    session.add(record)
    session.flush()
    record_audit_event(
        session,
        organisation_id=organisation_id,
        actor_user_id=None,
        action="ml.model_trained",
        entity_type="model_registry",
        entity_id=record.id,
        metadata={
            "target_property": target_property,
            "metrics": metrics,
            "global_reference_model": global_reference_model,
        },
    )
    session.commit()
    session.refresh(record)
    return record


def predict_with_approved_model(
    session: Session,
    *,
    organisation_id: UUID,
    target_property: str,
    input_features: dict[str, Any],
    model_version: str | None,
) -> dict[str, Any] | None:
    """Return a trained-model prediction, or None to use the statistical baseline."""
    local_stmt = select(ModelRegistry).where(
        ModelRegistry.organisation_id == organisation_id,
        ModelRegistry.model_name == _model_name(target_property),
        ModelRegistry.deployment_status == "approved",
        ModelRegistry.approval_status == "approved",
        ModelRegistry.artefact_path.is_not(None),
    )
    if model_version:
        local_stmt = local_stmt.where(ModelRegistry.model_version == model_version)
    record = session.scalars(local_stmt.order_by(ModelRegistry.created_at.desc())).first()
    if record is None:
        from app.modules.policy.models.reference_model_subscription import (
            ReferenceModelSubscription,
        )

        reference_stmt = (
            select(ModelRegistry)
            .join(
                ReferenceModelSubscription,
                (ReferenceModelSubscription.model_id == ModelRegistry.id)
                & (ReferenceModelSubscription.organisation_id == organisation_id)
                & (ReferenceModelSubscription.model_version == ModelRegistry.model_version),
            )
            .where(
                ModelRegistry.organisation_id.is_(None),
                ModelRegistry.model_name == _model_name(target_property),
                ModelRegistry.model_type == "regressor",
                ModelRegistry.deployment_status == "approved",
                ModelRegistry.approval_status == "approved",
                ModelRegistry.artefact_path.is_not(None),
            )
        )
        if model_version:
            reference_stmt = reference_stmt.where(
                ModelRegistry.model_version == model_version
            )
        record = session.scalars(
            reference_stmt.order_by(ModelRegistry.created_at.desc())
        ).first()
    if record is None or not record.evaluation_config.get("beats_baseline"):
        return None

    path = (_root() / record.artefact_path).resolve()
    if not path.is_relative_to(_root().resolve()) or not path.is_file():
        return None
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != record.artefact_hash:
        return None
    bundle = joblib.load(io.BytesIO(content))

    values: dict[str, float] = {}
    for name in bundle["features"]:
        value = input_features.get(name)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            values[name] = float(value)
    if len(values) * 2 < len(bundle["features"]):
        return None  # too little input to say anything sample-specific

    frame = pd.DataFrame([values], columns=bundle["features"], dtype=float)
    predicted = float(bundle["model"].predict(frame)[0])
    metrics = record.evaluation_metrics
    sample_count = record.evaluation_config["sample_count"]
    return {
        "target_property": target_property,
        "predicted_value": predicted,
        "unit": bundle["unit"],
        "prediction_method": "random_forest",
        "model_version": record.model_version,
        "confidence": max(0.0, min(1.0, metrics["r2"])),
        "uncertainty": metrics["rmse"],
        "sample_count": sample_count,
        "data_quality_warning": (
            "Trained on fewer than 30 samples." if sample_count < 30 else None
        ),
        "prediction_timestamp": None,
        "explanation": (
            f"Random forest using {len(values)} of {len(bundle['features'])} "
            f"features; holdout MAE {metrics['mae']:.3g} against "
            f"{metrics['baseline_mae']:.3g} for the mean baseline."
        ),
    }
