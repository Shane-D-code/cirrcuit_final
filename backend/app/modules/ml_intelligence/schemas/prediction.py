"""Pydantic v2 schemas for prediction records and ML intelligence."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PredictionRecordBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prediction_type: str = Field(min_length=1, max_length=64)
    model_id: UUID | None = None
    model_version: str | None = Field(default=None, max_length=64)
    dataset_version_id: UUID | None = None
    feature_version: str | None = Field(default=None, max_length=64)
    input_references: dict[str, Any] = Field(default_factory=dict)
    prediction_output: dict[str, Any] = Field(default_factory=dict)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    uncertainty: float | None = Field(default=None, ge=0.0)
    explanation: str | None = None
    status: str = Field(default="completed", max_length=32)


class PredictionRecordCreate(PredictionRecordBase):
    """Schema for creating a prediction record."""


class PredictionRecordUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prediction_output: dict[str, Any] | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    uncertainty: float | None = Field(default=None, ge=0.0)
    explanation: str | None = None
    status: str | None = Field(default=None, max_length=32)
    human_feedback: dict[str, Any] | None = None


class PredictionRecordRead(BaseModel):
    id: str
    organisation_id: str | None
    prediction_type: str
    model_id: str | None
    model_version: str | None
    dataset_version_id: str | None
    feature_version: str | None
    input_references: dict[str, Any]
    prediction_output: dict[str, Any]
    confidence: float | None
    uncertainty: float | None
    explanation: str | None
    prediction_timestamp: str
    status: str
    human_feedback: dict[str, Any] | None
    human_feedback_at: str | None
    human_feedback_user_id: str | None
    created_at: str
    updated_at: str


def serialize_prediction(record: Any) -> PredictionRecordRead:
    def _iso(value: Any) -> str | None:
        if value is None:
            return None
        if hasattr(value, "isoformat"):
            return value.isoformat()
        return str(value)

    def _uuid_str(value: UUID | None) -> str | None:
        return str(value) if value is not None else None

    return PredictionRecordRead(
        id=str(record.id),
        organisation_id=_uuid_str(record.organisation_id),
        prediction_type=record.prediction_type,
        model_id=_uuid_str(record.model_id),
        model_version=record.model_version,
        dataset_version_id=_uuid_str(record.dataset_version_id),
        feature_version=record.feature_version,
        input_references=record.input_references or {},
        prediction_output=record.prediction_output or {},
        confidence=record.confidence,
        uncertainty=record.uncertainty,
        explanation=record.explanation,
        prediction_timestamp=_iso(record.prediction_timestamp) or "",
        status=record.status,
        human_feedback=record.human_feedback,
        human_feedback_at=_iso(record.human_feedback_at),
        human_feedback_user_id=_uuid_str(record.human_feedback_user_id),
        created_at=_iso(record.created_at) or "",
        updated_at=_iso(record.updated_at) or "",
    )


# ── Anomaly detection schemas ──


class AnomalyDetectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    property_name: str = Field(min_length=1, max_length=255)
    method: str = Field(default="robust_zscore", max_length=32)
    threshold: float = Field(default=3.0, gt=0)
    material_profile_id: UUID | None = None


class UnivariateAnomalyResult(BaseModel):
    property_name: str
    method: str
    threshold: float | None
    observation_count: int
    numeric_count: int
    anomaly_count: int
    anomaly_observation_ids: list[str]
    anomaly_scores: dict[str, float]
    is_anomaly: dict[str, bool]
    material_profile_id: str | None


class MultivariateAnomalyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    material_profile_id: UUID
    method: str = Field(default="isolation_forest", max_length=32)
    contamination: float = Field(default=0.1, gt=0, le=0.5)


class MultivariateAnomalyResult(BaseModel):
    material_profile_id: str
    method: str
    contamination: float
    observation_count: int
    feature_count: int
    features: list[str]
    anomaly_count: int
    normal_count: int
    anomaly_observation_ids: list[str]
    anomaly_scores: dict[str, float]
    is_anomaly: dict[str, bool]


class GroupedAnomalyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    group_by: str = Field(default="material_profile_id", max_length=64)
    method: str = Field(default="robust_zscore", max_length=32)
    threshold: float = Field(default=3.0, gt=0)


# ── Property prediction schemas ──


class PropertyPredictionTrainRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_property: str = Field(min_length=1, max_length=255)
    material_profile_id: UUID | None = None
    model_type: str = Field(default="random_forest", max_length=32)
    test_size: float = Field(default=0.2, gt=0, lt=1)


class PropertyPredictionResult(BaseModel):
    target_property: str
    model_type: str
    train_samples: int
    test_samples: int
    metrics: dict[str, Any]
    feature_importance: dict[str, float]
    feature_names: list[str]
    target_mean: float
    target_std: float
    data_sufficient: bool
    model_id: str | None = None
    model_version: str | None = None
    beats_baseline: bool | None = None
    split_strategy: str | None = None
    train_sources: int | None = None
    test_sources: int | None = None
    source_group_overlap: bool | None = None
    warning: str | None = None


class PropertyValuePredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_property: str = Field(min_length=1, max_length=255)
    input_features: dict[str, Any] = Field(default_factory=dict)
    model_version: str | None = None


class PropertyValuePredictionResult(BaseModel):
    target_property: str
    predicted_value: float
    unit: str
    prediction_method: str
    model_version: str
    confidence: float
    uncertainty: float
    sample_count: int
    data_quality_warning: str | None
    prediction_timestamp: str
    explanation: str


# ── Classification schemas ──


class MaterialClassificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    material_name: str = Field(min_length=1, max_length=255)
    material_properties: dict[str, Any] | None = None


class MaterialClassificationResult(BaseModel):
    material_name: str
    classification: str
    canonical_code: str | None
    method: str
    confidence: float
    material_concept_id: str | None
    recommendation: str | None


# ── Forecasting schemas ──


class ForecastRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    material_category: str = Field(min_length=1, max_length=128)
    listing_type: str = Field(default="supply", max_length=16)
    horizon_days: int = Field(default=90, ge=1, le=365)
    model_type: str = Field(default="naive", max_length=32)


class ForecastResult(BaseModel):
    material_category: str
    listing_type: str
    model_type: str
    horizon_days: int
    forecast_start: str | None
    forecast_end: str | None
    forecast_values: list[float]
    forecast_dates: list[str]
    confidence_interval_lower: list[float]
    confidence_interval_upper: list[float]
    historical_std: float
    error_metrics: dict[str, Any]
    train_samples: int
    test_samples: int
    data_sufficient: bool
    warning: str | None


class BacktestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    material_category: str = Field(min_length=1, max_length=128)
    listing_type: str = Field(default="supply", max_length=16)
    window_days: int = Field(default=30, ge=7)
    step_days: int = Field(default=7, ge=1)


# ── Recommendation schemas ──


class MaterialRecommendationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    material_profile_id: UUID
    max_recommendations: int = Field(default=10, ge=1, le=50)


class MaterialRecommendationResult(BaseModel):
    material_profile_id: str
    material_name: str
    total_recommendations: int
    deterministic_recommendations: int
    exploratory_recommendations: int
    recommendations: list[dict[str, Any]]
    similar_materials_count: int
    methodology: str
    ai_overrides_regulatory: bool


# ── Predictive matching schemas ──


class MatchRankingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidate_matches: list[dict[str, Any]]
    use_ml_ranking: bool = False


class MatchRankingResult(BaseModel):
    total_candidates: int
    eligible_count: int
    ineligible_count: int
    ml_ranking_applied: bool
    ranked_matches: list[dict[str, Any]]
    ineligible_matches: list[dict[str, Any]]
    methodology: str
    ml_overrides_eligibility: bool


# ── Drift monitoring schemas ──


class DriftRecordRead(BaseModel):
    id: str
    organisation_id: str | None
    model_id: str | None
    dataset_version_id: str | None
    feature_name: str
    drift_metric: str
    drift_score: float
    drift_threshold: float
    severity: str
    drift_details: dict[str, Any]
    detected_at: str
    resolved: bool
    resolved_at: str | None
    created_at: str


def serialize_drift(record: Any) -> DriftRecordRead:
    def _iso(value: Any) -> str | None:
        if value is None:
            return None
        if hasattr(value, "isoformat"):
            return value.isoformat()
        return str(value)

    def _uuid_str(value: UUID | None) -> str | None:
        return str(value) if value is not None else None

    return DriftRecordRead(
        id=str(record.id),
        organisation_id=_uuid_str(record.organisation_id),
        model_id=_uuid_str(record.model_id),
        dataset_version_id=_uuid_str(record.dataset_version_id),
        feature_name=record.feature_name,
        drift_metric=record.drift_metric,
        drift_score=record.drift_score,
        drift_threshold=record.drift_threshold,
        severity=record.severity,
        drift_details=record.drift_details or {},
        detected_at=_iso(record.detected_at) or "",
        resolved=record.resolved,
        resolved_at=_iso(record.resolved_at),
        created_at=_iso(record.created_at) or "",
    )
