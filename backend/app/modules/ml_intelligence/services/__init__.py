"""ML intelligence services."""

from app.modules.ml_intelligence.services.anomaly_detection_service import (
    AnomalyDetectionService,
)
from app.modules.ml_intelligence.services.classification_service import (
    ClassificationService,
    MaterialClassifier,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.feature_service import FeatureService
from app.modules.ml_intelligence.services.forecasting_service import ForecastingService
from app.modules.ml_intelligence.services.predictive_exchange_service import (
    PredictiveExchangeService,
)
from app.modules.ml_intelligence.services.predictive_matching_service import (
    PredictiveMatchingService,
)
from app.modules.ml_intelligence.services.property_prediction_service import (
    PropertyPredictionService,
)
from app.modules.ml_intelligence.services.quality_service import QualityService
from app.modules.ml_intelligence.services.recommendation_service import (
    RecommendationService,
)

__all__ = [
    "AnomalyDetectionService",
    "ClassificationService",
    "DatasetService",
    "FeatureService",
    "ForecastingService",
    "MaterialClassifier",
    "PredictiveExchangeService",
    "PredictiveMatchingService",
    "PropertyPredictionService",
    "QualityService",
    "RecommendationService",
]
