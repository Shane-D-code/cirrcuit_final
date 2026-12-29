"""ML intelligence repositories."""

from app.modules.ml_intelligence.repositories.data_drift_repository import (
    DataDriftRepository,
)
from app.modules.ml_intelligence.repositories.forecast import (
    ForecastAccuracyRepository,
    ForecastRecordRepository,
)
from app.modules.ml_intelligence.repositories.prediction_record_repository import (
    PredictionRecordRepository,
)
from app.modules.ml_intelligence.repositories.predictive_exchange import (
    ConversionPredictionRepository,
    CostEstimateRepository,
    ExchangeOpportunityRepository,
    FulfilmentRiskAssessmentRepository,
    PredictiveAlertRepository,
)
from app.modules.ml_intelligence.repositories.quality import (
    AnomalyReviewRepository,
    MaterialQualityAnomalyRepository,
    QualityReviewRepository,
)
from app.modules.ml_intelligence.repositories.resource_recovery import (
    ProcessingRequirementRepository,
    RecommendationReviewRepository,
    ResourceRecoveryOpportunityRepository,
)

__all__ = [
    "AnomalyReviewRepository",
    "ConversionPredictionRepository",
    "CostEstimateRepository",
    "DataDriftRepository",
    "ExchangeOpportunityRepository",
    "ForecastAccuracyRepository",
    "ForecastRecordRepository",
    "FulfilmentRiskAssessmentRepository",
    "MaterialQualityAnomalyRepository",
    "PredictionRecordRepository",
    "PredictiveAlertRepository",
    "ProcessingRequirementRepository",
    "QualityReviewRepository",
    "RecommendationReviewRepository",
    "ResourceRecoveryOpportunityRepository",
]
