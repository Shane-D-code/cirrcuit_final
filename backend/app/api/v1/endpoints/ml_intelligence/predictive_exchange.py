"""Predictive exchange intelligence API endpoints (Phase 9E)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.modules.ml_intelligence.schemas.prediction import (
    MatchRankingRequest,
    MatchRankingResult,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.predictive_exchange_service import (
    PredictiveExchangeService,
)

router = APIRouter(prefix="/exchange", tags=["ml-predictive-exchange"])


def _service(session: DbSession) -> PredictiveExchangeService:
    ds = DatasetService(session)
    return PredictiveExchangeService(session, ds)


# ---- Predictive matching ranking ----


@router.post(
    "/matches/rank",
    status_code=status.HTTP_200_OK,
    summary="Rank match opportunities with deterministic eligibility first",
)
def rank_match_opportunities(
    *,
    current_user: CurrentUser,
    session: DbSession,
    payload: MatchRankingRequest,
) -> MatchRankingResult:
    service = _service(session)
    result = service.rank_match_opportunities(
        organisation_id=current_user.organisation_id,
        candidate_matches=payload.candidate_matches,
        use_ml_ranking=payload.use_ml_ranking,
    )
    return MatchRankingResult(**result)


# ---- Listing conversion prediction ----


@router.get(
    "/listings/{listing_id}/conversion-prediction",
    status_code=status.HTTP_200_OK,
    summary="Predict listing conversion probability",
)
def predict_listing_conversion(
    *,
    current_user: CurrentUser,
    session: DbSession,
    listing_id: UUID,
    listing_type: str = Query(default="supply", max_length=16),
    target_stage: str = Query(default="quote_accepted", max_length=64),
) -> Any:
    service = _service(session)
    return service.predict_listing_conversion(
        organisation_id=current_user.organisation_id,
        listing_id=listing_id,
        listing_type=listing_type,
        target_stage=target_stage,
    )


# ---- Fulfilment risk prediction ----


@router.get(
    "/orders/{order_id}/fulfilment-risk",
    status_code=status.HTTP_200_OK,
    summary="Assess fulfilment risk for an order",
)
def assess_order_fulfilment_risk(
    *,
    current_user: CurrentUser,
    session: DbSession,
    order_id: UUID,
    risk_type: str = Query(default="late_delivery", max_length=64),
) -> Any:
    service = _service(session)
    return service.assess_fulfilment_risk(
        organisation_id=current_user.organisation_id,
        order_id=order_id,
        risk_type=risk_type,
    )


@router.get(
    "/shipments/{shipment_id}/fulfilment-risk",
    status_code=status.HTTP_200_OK,
    summary="Assess fulfilment risk for a shipment",
)
def assess_shipment_fulfilment_risk(
    *,
    current_user: CurrentUser,
    session: DbSession,
    shipment_id: UUID,
    risk_type: str = Query(default="late_delivery", max_length=64),
) -> Any:
    service = _service(session)
    return service.assess_fulfilment_risk(
        organisation_id=current_user.organisation_id,
        shipment_id=shipment_id,
        risk_type=risk_type,
    )


# ---- Delivered cost estimation ----


@router.get(
    "/cost-estimate",
    status_code=status.HTTP_200_OK,
    summary="Estimate delivered cost for a supply-demand pair",
)
def estimate_delivered_cost(
    *,
    current_user: CurrentUser,
    session: DbSession,
    origin_location: str,
    destination_location: str,
    quantity_tonnes: float,
    supply_listing_id: UUID | None = None,
    demand_listing_id: UUID | None = None,
) -> Any:
    service = _service(session)
    return service.estimate_delivered_cost(
        organisation_id=current_user.organisation_id,
        origin_location=origin_location,
        destination_location=destination_location,
        quantity_tonnes=quantity_tonnes,
        supply_listing_id=supply_listing_id,
        demand_listing_id=demand_listing_id,
    )


# ---- Opportunity engine ----


@router.get(
    "/opportunities",
    status_code=status.HTTP_200_OK,
    summary="Identify exchange opportunities",
)
def identify_exchange_opportunities(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_category: str | None = Query(default=None, max_length=128),
    geographic_scope: str | None = Query(default=None, max_length=128),
) -> Any:
    service = _service(session)
    return service.identify_exchange_opportunities(
        organisation_id=current_user.organisation_id,
        material_category=material_category,
        geographic_scope=geographic_scope,
    )


# ---- List opportunities ----


@router.get(
    "/opportunities/list",
    summary="List exchange opportunities",
)
def list_exchange_opportunities(
    *,
    current_user: CurrentUser,
    session: DbSession,
    opportunity_type: str | None = Query(default=None, max_length=64),
    opportunity_status: str | None = Query(default=None, max_length=32),
    material_concept_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Any:
    service = _service(session)
    opportunities = service.list_opportunities(
        organisation_id=current_user.organisation_id,
        opportunity_type=opportunity_type,
        opportunity_status=opportunity_status,
        material_concept_id=material_concept_id,
        limit=limit,
        offset=offset,
    )
    return [
        {
            "opportunity_id": str(o.id),
            "opportunity_type": o.opportunity_type,
            "material_concept_id": str(o.material_concept_id)
            if o.material_concept_id
            else None,
            "supply_listing_id": str(o.supply_listing_id)
            if o.supply_listing_id
            else None,
            "demand_listing_id": str(o.demand_listing_id)
            if o.demand_listing_id
            else None,
            "title": o.title,
            "description": o.description,
            "explanation": o.explanation,
            "deterministic_score": o.deterministic_score,
            "predictive_score": o.predictive_score,
            "combined_score": o.combined_score,
            "confidence_score": o.confidence_score,
            "geographic_scope": o.geographic_scope,
            "estimated_quantity": o.estimated_quantity,
            "quantity_unit": o.quantity_unit,
            "estimated_delivered_cost": o.estimated_delivered_cost,
            "cost_currency": o.cost_currency,
            "opportunity_status": o.opportunity_status,
            "regulatory_readiness": o.regulatory_readiness,
            "fulfilment_feasibility": o.fulfilment_feasibility,
            "model_version": o.model_version,
            "created_at": o.created_at.isoformat() if o.created_at else None,
        }
        for o in opportunities
    ]


@router.get(
    "/opportunities/{opportunity_id}",
    summary="Get an exchange opportunity by ID",
)
def get_exchange_opportunity(
    *,
    current_user: CurrentUser,
    session: DbSession,
    opportunity_id: UUID,
) -> Any:
    service = _service(session)
    opportunity = service.get_opportunity(opportunity_id, current_user.organisation_id)
    if opportunity is None:
        raise NotFoundError("opportunity_not_found", "Opportunity not found.")
    return {
        "opportunity_id": str(opportunity.id),
        "opportunity_type": opportunity.opportunity_type,
        "material_concept_id": str(opportunity.material_concept_id)
        if opportunity.material_concept_id
        else None,
        "supply_listing_id": str(opportunity.supply_listing_id)
        if opportunity.supply_listing_id
        else None,
        "demand_listing_id": str(opportunity.demand_listing_id)
        if opportunity.demand_listing_id
        else None,
        "title": opportunity.title,
        "description": opportunity.description,
        "explanation": opportunity.explanation,
        "deterministic_score": opportunity.deterministic_score,
        "predictive_score": opportunity.predictive_score,
        "combined_score": opportunity.combined_score,
        "confidence_score": opportunity.confidence_score,
        "geographic_scope": opportunity.geographic_scope,
        "estimated_quantity": opportunity.estimated_quantity,
        "quantity_unit": opportunity.quantity_unit,
        "estimated_delivered_cost": opportunity.estimated_delivered_cost,
        "cost_currency": opportunity.cost_currency,
        "opportunity_status": opportunity.opportunity_status,
        "regulatory_readiness": opportunity.regulatory_readiness,
        "fulfilment_feasibility": opportunity.fulfilment_feasibility,
        "model_version": opportunity.model_version,
        "created_at": opportunity.created_at.isoformat()
        if opportunity.created_at
        else None,
    }


# ---- Conversion predictions ----


@router.get(
    "/conversions",
    summary="List conversion predictions",
)
def list_conversion_predictions(
    *,
    current_user: CurrentUser,
    session: DbSession,
    listing_id: UUID | None = None,
    target_stage: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Any:
    service = _service(session)
    predictions = service.list_conversion_predictions(
        organisation_id=current_user.organisation_id,
        listing_id=listing_id,
        target_stage=target_stage,
        limit=limit,
        offset=offset,
    )
    return [
        {
            "prediction_id": str(p.id),
            "listing_id": str(p.listing_id),
            "listing_type": p.listing_type,
            "target_stage": p.target_stage,
            "conversion_probability": p.conversion_probability,
            "confidence_interval_lower": p.confidence_interval_lower,
            "confidence_interval_upper": p.confidence_interval_upper,
            "model_version": p.model_version,
            "data_sufficient": p.data_sufficient,
            "warning": p.warning,
            "explanation": p.explanation,
            "prediction_timestamp": p.prediction_timestamp.isoformat()
            if p.prediction_timestamp
            else None,
        }
        for p in predictions
    ]


# ---- Risk assessments ----


@router.get(
    "/risks",
    summary="List fulfilment risk assessments",
)
def list_fulfilment_risks(
    *,
    current_user: CurrentUser,
    session: DbSession,
    order_id: UUID | None = None,
    shipment_id: UUID | None = None,
    risk_type: str | None = Query(default=None, max_length=64),
    risk_level: str | None = Query(default=None, max_length=32),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Any:
    service = _service(session)
    risks = service.list_risk_assessments(
        organisation_id=current_user.organisation_id,
        order_id=order_id,
        shipment_id=shipment_id,
        risk_type=risk_type,
        risk_level=risk_level,
        limit=limit,
        offset=offset,
    )
    return [
        {
            "assessment_id": str(r.id),
            "order_id": str(r.order_id) if r.order_id else None,
            "shipment_id": str(r.shipment_id) if r.shipment_id else None,
            "risk_type": r.risk_type,
            "risk_level": r.risk_level,
            "risk_score": r.risk_score,
            "confidence_score": r.confidence_score,
            "risk_factors": r.risk_factors,
            "explanation": r.explanation,
            "recommended_actions": r.recommended_actions,
            "model_version": r.model_version,
            "data_sufficient": r.data_sufficient,
            "warning": r.warning,
            "assessment_timestamp": r.assessment_timestamp.isoformat()
            if r.assessment_timestamp
            else None,
        }
        for r in risks
    ]


# ---- Cost estimates ----


@router.get(
    "/costs",
    summary="List cost estimates",
)
def list_cost_estimates(
    *,
    current_user: CurrentUser,
    session: DbSession,
    supply_listing_id: UUID | None = None,
    demand_listing_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Any:
    service = _service(session)
    estimates = service.list_cost_estimates(
        organisation_id=current_user.organisation_id,
        supply_listing_id=supply_listing_id,
        demand_listing_id=demand_listing_id,
        limit=limit,
        offset=offset,
    )
    return [
        {
            "estimate_id": str(e.id),
            "supply_listing_id": str(e.supply_listing_id)
            if e.supply_listing_id
            else None,
            "demand_listing_id": str(e.demand_listing_id)
            if e.demand_listing_id
            else None,
            "origin_location": e.origin_location,
            "destination_location": e.destination_location,
            "distance_km": e.distance_km,
            "quantity_tonnes": e.quantity_tonnes,
            "estimated_freight_cost": e.estimated_freight_cost,
            "estimated_handling_cost": e.estimated_handling_cost,
            "estimated_total_cost": e.estimated_total_cost,
            "cost_currency": e.cost_currency,
            "cost_breakdown": e.cost_breakdown,
            "model_version": e.model_version,
            "confidence_score": e.confidence_score,
            "data_sufficient": e.data_sufficient,
            "warning": e.warning,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
        for e in estimates
    ]


# ---- Predictive alerts ----


@router.post(
    "/alerts",
    status_code=status.HTTP_201_CREATED,
    summary="Create a predictive alert",
)
def create_alert(
    *,
    current_user: CurrentUser,
    session: DbSession,
    alert_type: str,
    severity: str,
    title: str,
    description: str | None = None,
    explanation: str | None = None,
    related_entity_type: str | None = None,
    related_entity_id: UUID | None = None,
    model_version: str | None = None,
    data_sufficient: bool = False,
) -> Any:
    service = _service(session)
    alert = service.create_alert(
        organisation_id=current_user.organisation_id,
        alert_type=alert_type,
        severity=severity,
        title=title,
        description=description,
        explanation=explanation,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
        model_version=model_version,
        data_sufficient=data_sufficient,
    )
    return {
        "alert_id": str(alert.id),
        "alert_type": alert.alert_type,
        "severity": alert.severity,
        "title": alert.title,
        "description": alert.description,
        "explanation": alert.explanation,
        "alert_status": alert.alert_status,
        "data_sufficient": alert.data_sufficient,
        "created_at": alert.created_at.isoformat() if alert.created_at else None,
    }


@router.get(
    "/alerts",
    summary="List predictive alerts",
)
def list_alerts(
    *,
    current_user: CurrentUser,
    session: DbSession,
    alert_type: str | None = Query(default=None, max_length=64),
    severity: str | None = Query(default=None, max_length=32),
    alert_status: str | None = Query(default=None, max_length=32),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Any:
    service = _service(session)
    alerts = service.list_alerts(
        organisation_id=current_user.organisation_id,
        alert_type=alert_type,
        severity=severity,
        alert_status=alert_status,
        limit=limit,
        offset=offset,
    )
    return [
        {
            "alert_id": str(a.id),
            "alert_type": a.alert_type,
            "severity": a.severity,
            "title": a.title,
            "description": a.description,
            "explanation": a.explanation,
            "related_entity_type": a.related_entity_type,
            "related_entity_id": str(a.related_entity_id)
            if a.related_entity_id
            else None,
            "alert_status": a.alert_status,
            "sent_at": a.sent_at.isoformat() if a.sent_at else None,
            "acknowledged_at": a.acknowledged_at.isoformat()
            if a.acknowledged_at
            else None,
            "dismissed_at": a.dismissed_at.isoformat() if a.dismissed_at else None,
            "model_version": a.model_version,
            "data_sufficient": a.data_sufficient,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in alerts
    ]
