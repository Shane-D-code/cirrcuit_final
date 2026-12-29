"""ML intelligence API endpoints router."""

from fastapi import APIRouter

from app.api.v1.endpoints.ml_intelligence import (
    anomalies,
    datasets,
    drift,
    extraction,
    forecasts,
    matching,
    prediction_records,
    predictions,
    predictive_exchange,
    quality,
    recommendations,
)

router = APIRouter()
router.include_router(datasets.router)
router.include_router(anomalies.router)
router.include_router(predictions.router)
router.include_router(forecasts.router)
router.include_router(recommendations.router)
router.include_router(matching.router)
router.include_router(prediction_records.router)
router.include_router(extraction.router)
router.include_router(drift.router)
router.include_router(quality.router)
router.include_router(predictive_exchange.router)
