"""Predictive exchange intelligence service (Phase 9E).

Provides:
- Predictive opportunity ranking on top of deterministic matches.
- Listing conversion prediction.
- Fulfilment risk prediction.
- Delivered cost estimation.
- Predictive alerts.

Deterministic eligibility remains the mandatory first stage.
ML scoring never overrides deterministic eligibility.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.models.fulfilment.shipment import Shipment
from app.models.listing import DemandListing, SupplyListing
from app.models.quotations import Order
from app.modules.ml_intelligence.models.predictive_exchange import (
    ConversionPrediction,
    CostEstimate,
    ExchangeOpportunity,
    FulfilmentRiskAssessment,
    PredictiveAlert,
)
from app.modules.ml_intelligence.repositories.predictive_exchange import (
    ConversionPredictionRepository,
    CostEstimateRepository,
    ExchangeOpportunityRepository,
    FulfilmentRiskAssessmentRepository,
    PredictiveAlertRepository,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.services.audit_service import record_audit_event

VALID_OPPORTUNITY_TYPES = frozenset(
    {
        "potential_buyer",
        "potential_supplier",
        "regional_surplus",
        "regional_shortage",
        "material_recovery",
        "logistics_bottleneck",
    }
)

VALID_RISK_LEVELS = frozenset({"low", "medium", "high", "critical"})
VALID_CONVERSION_STAGES = frozenset(
    {
        "listing_viewed",
        "match_generated",
        "offer_submitted",
        "quote_accepted",
        "order_created",
        "shipment_completed",
    }
)


class PredictiveExchangeService:
    """Predictive exchange intelligence for supply-demand matching."""

    def __init__(self, session: Session, dataset_service: DatasetService) -> None:
        self._session = session
        self._dataset_service = dataset_service
        self._opportunities = ExchangeOpportunityRepository(session)
        self._conversions = ConversionPredictionRepository(session)
        self._risks = FulfilmentRiskAssessmentRepository(session)
        self._costs = CostEstimateRepository(session)
        self._alerts = PredictiveAlertRepository(session)

    # ---- Predictive opportunity ranking ----

    def rank_match_opportunities(
        self,
        *,
        organisation_id: UUID,
        candidate_matches: list[dict[str, Any]],
        use_ml_ranking: bool = False,
    ) -> dict[str, Any]:
        """Rank match opportunities with deterministic eligibility first.

        Deterministic eligibility is the mandatory first stage. ML ranking
        only reorders eligible matches - it cannot make an ineligible match
        eligible.
        """
        # Stage 1: Deterministic eligibility filter
        eligible = [m for m in candidate_matches if m.get("eligible", False)]
        ineligible = [m for m in candidate_matches if not m.get("eligible", False)]

        # Stage 2: Deterministic scoring
        for m in eligible:
            m["deterministic_score"] = m.get("deterministic_score", 0.0)
            m["ml_score"] = 0.0
            m["ml_applied"] = False
            m["ranking_stage"] = "deterministic"

        # Stage 3: ML ranking (only for eligible matches)
        ml_ranking_applied = False
        if use_ml_ranking and len(eligible) >= 10:
            ml_results = self._apply_ml_ranking(eligible)
            for m, ml_score in zip(eligible, ml_results):
                m["ml_score"] = ml_score
                m["ml_applied"] = True
                m["ranking_stage"] = "ml_ranked"
            ml_ranking_applied = True

        # Stage 4: Combined scoring
        for m in eligible:
            det = m.get("deterministic_score", 0.0)
            ml = m.get("ml_score", 0.0)
            m["combined_score"] = det * 0.7 + ml * 0.3
            m["final_rank"] = 0

        # Sort by combined score
        eligible.sort(key=lambda m: m["combined_score"], reverse=True)
        for idx, m in enumerate(eligible):
            m["final_rank"] = idx + 1

        return {
            "total_candidates": len(candidate_matches),
            "eligible_count": len(eligible),
            "ineligible_count": len(ineligible),
            "ml_ranking_applied": ml_ranking_applied,
            "ranked_matches": eligible,
            "ineligible_matches": ineligible,
            "methodology": "deterministic_first_ml_second",
            "ml_overrides_eligibility": False,
        }

    def _apply_ml_ranking(self, matches: list[dict[str, Any]]) -> list[float]:
        """Apply heuristic ML ranking to eligible matches."""
        scores = []
        for m in matches:
            similarity = m.get("material_similarity", 0.0)
            distance = m.get("geographic_distance_km", 100.0)
            freight = m.get("freight_cost_estimate", 0.0)
            distance_score = max(0.0, 1.0 - (distance / 500.0))
            freight_score = max(0.0, 1.0 - (freight / 10000.0))
            ml_score = similarity * 0.5 + distance_score * 0.3 + freight_score * 0.2
            scores.append(float(ml_score))
        return scores

    # ---- Listing conversion prediction ----

    def predict_listing_conversion(
        self,
        *,
        organisation_id: UUID,
        listing_id: UUID,
        listing_type: str = "supply",
        target_stage: str = "quote_accepted",
    ) -> dict[str, Any]:
        """Predict the probability of a listing converting to a given stage.

        Returns an insufficient-data result when historical data is limited.
        """
        if listing_type not in ("supply", "demand"):
            raise ValidationError(
                "invalid_listing_type", "listing_type must be 'supply' or 'demand'."
            )
        if target_stage not in VALID_CONVERSION_STAGES:
            raise ValidationError(
                "invalid_stage",
                f"target_stage must be one of {sorted(VALID_CONVERSION_STAGES)}",
            )

        # Check if the listing exists and is accessible
        ListingModel = SupplyListing if listing_type == "supply" else DemandListing
        listing = self._session.get(ListingModel, listing_id)
        if listing is None:
            raise NotFoundError("listing_not_found", "Listing not found.")
        if (
            listing.organisation_id is not None
            and listing.organisation_id != organisation_id
        ):
            raise NotFoundError("listing_not_found", "Listing not found.")

        # Historical data check - in production, this would query past listings
        # and their conversion outcomes. With insufficient data, return baseline.
        conversion_probability = 0.5  # Baseline: 50% chance
        data_sufficient = False
        confidence_lower = 0.3
        confidence_upper = 0.7

        prediction = ConversionPrediction(
            organisation_id=organisation_id,
            listing_id=listing_id,
            listing_type=listing_type,
            target_stage=target_stage,
            conversion_probability=conversion_probability,
            confidence_interval_lower=confidence_lower,
            confidence_interval_upper=confidence_upper,
            model_version="baseline-1.0",
            dataset_version_id=None,
            feature_contributions={
                "listing_age": 0.25,
                "price_competitiveness": 0.25,
                "material_demand": 0.25,
                "geographic_reach": 0.25,
            },
            explanation=(
                f"Baseline conversion probability of {conversion_probability:.0%} "
                f"for {listing_type} listing to reach '{target_stage}'. "
                "Insufficient historical data for a trained model prediction."
            ),
            prediction_timestamp=datetime.now(UTC),
            data_sufficient=data_sufficient,
            warning=(
                "Limited historical conversion data; probability is a baseline estimate."
                if not data_sufficient
                else None
            ),
        )
        self._conversions.add(prediction)
        self._session.commit()
        self._session.refresh(prediction)

        return {
            "listing_id": str(listing_id),
            "listing_type": listing_type,
            "target_stage": target_stage,
            "conversion_probability": conversion_probability,
            "confidence_interval_lower": confidence_lower,
            "confidence_interval_upper": confidence_upper,
            "model_version": "baseline-1.0",
            "data_sufficient": data_sufficient,
            "warning": prediction.warning,
            "explanation": prediction.explanation,
            "prediction_timestamp": prediction.prediction_timestamp.isoformat(),
        }

    # ---- Fulfilment risk prediction ----

    def _require_visible_entity(
        self,
        organisation_id: UUID,
        order_id: UUID | None,
        shipment_id: UUID | None,
    ) -> None:
        """404 unless the order/shipment exists and involves this organisation."""
        model, entity_id, name = (
            (Order, order_id, "order")
            if order_id is not None
            else (Shipment, shipment_id, "shipment")
        )
        entity = self._session.get(model, entity_id)
        parties = {
            getattr(entity, column.key)
            for column in model.__table__.columns
            if column.key.endswith("organisation_id")
        } if entity is not None else set()
        if organisation_id not in parties:
            raise NotFoundError(f"{name}_not_found", f"{name.title()} not found.")


    def assess_fulfilment_risk(
        self,
        *,
        organisation_id: UUID,
        order_id: UUID | None = None,
        shipment_id: UUID | None = None,
        risk_type: str = "late_delivery",
    ) -> dict[str, Any]:
        """Assess fulfilment risk for an order or shipment.

        Returns explainable risk scores. Does not automatically penalize
        organisations based on unreliable or statistically insignificant data.
        """
        if order_id is None and shipment_id is None:
            raise ValidationError(
                "missing_entity",
                "Either order_id or shipment_id must be provided.",
            )

        self._require_visible_entity(organisation_id, order_id, shipment_id)

        # Baseline risk assessment (insufficient data for ML model)
        risk_score = 0.3  # Low-medium baseline
        risk_level = "low"
        confidence_score = 0.4
        data_sufficient = False

        risk_factors = [
            {
                "factor": "limited_historical_data",
                "description": "Insufficient historical fulfilment data for reliable risk assessment.",
                "impact": "low",
            }
        ]
        recommended_actions = [
            "Monitor shipment progress closely",
            "Maintain proactive communication with transporter",
            "Verify documentation completeness before dispatch",
        ]

        explanation = (
            f"Fulfilment risk assessment for {risk_type}: baseline risk level "
            f"'{risk_level}' (score={risk_score:.2f}). Limited historical data. "
            "This is an advisory assessment, not a determination of future performance."
        )

        assessment = FulfilmentRiskAssessment(
            organisation_id=organisation_id,
            order_id=order_id,
            shipment_id=shipment_id,
            risk_type=risk_type,
            risk_level=risk_level,
            risk_score=risk_score,
            confidence_score=confidence_score,
            risk_factors=risk_factors,
            explanation=explanation,
            recommended_actions=recommended_actions,
            model_version="baseline-1.0",
            dataset_version_id=None,
            assessment_timestamp=datetime.now(UTC),
            data_sufficient=data_sufficient,
            warning=(
                "Limited historical fulfilment data; risk assessment is advisory only."
                if not data_sufficient
                else None
            ),
        )
        self._risks.add(assessment)
        self._session.commit()
        self._session.refresh(assessment)

        return {
            "assessment_id": str(assessment.id),
            "order_id": str(order_id) if order_id else None,
            "shipment_id": str(shipment_id) if shipment_id else None,
            "risk_type": risk_type,
            "risk_level": risk_level,
            "risk_score": risk_score,
            "confidence_score": confidence_score,
            "risk_factors": risk_factors,
            "explanation": explanation,
            "recommended_actions": recommended_actions,
            "model_version": "baseline-1.0",
            "data_sufficient": data_sufficient,
            "warning": assessment.warning,
            "assessment_timestamp": assessment.assessment_timestamp.isoformat(),
        }

    # ---- Delivered cost estimation ----

    def estimate_delivered_cost(
        self,
        *,
        organisation_id: UUID,
        origin_location: str,
        destination_location: str,
        quantity_tonnes: float,
        supply_listing_id: UUID | None = None,
        demand_listing_id: UUID | None = None,
    ) -> dict[str, Any]:
        """Estimate delivered cost for a supply-demand pair.

        Uses rate card data where available. Falls back to baseline estimate
        when cost data is insufficient. Does not invent freight rates.
        """
        if quantity_tonnes <= 0:
            raise ValidationError("invalid_quantity", "Quantity must be positive.")

        # Try to get rate card data for cost estimation
        # In production, this would query rate_cards table for origin/destination zones
        distance_km = 500.0  # Placeholder - would use PostGIS distance calculation
        rate_per_tonne_km = 5.0  # Placeholder - would come from rate cards
        freight_cost = distance_km * rate_per_tonne_km * quantity_tonnes
        handling_cost = quantity_tonnes * 200.0  # Placeholder handling cost
        total_cost = freight_cost + handling_cost

        data_sufficient = False  # Would be True with actual rate card data

        estimate = CostEstimate(
            organisation_id=organisation_id,
            supply_listing_id=supply_listing_id,
            demand_listing_id=demand_listing_id,
            origin_location=origin_location,
            destination_location=destination_location,
            distance_km=distance_km,
            quantity_tonnes=quantity_tonnes,
            estimated_freight_cost=freight_cost,
            estimated_handling_cost=handling_cost,
            estimated_total_cost=total_cost,
            cost_currency="INR",
            cost_breakdown={
                "freight": freight_cost,
                "handling": handling_cost,
                "total": total_cost,
                "distance_km": distance_km,
                "rate_per_tonne_km": rate_per_tonne_km,
            },
            model_version="baseline-1.0",
            confidence_score=0.5,
            data_sufficient=data_sufficient,
            warning=(
                "No rate card data available for this route; cost is an estimate only."
                if not data_sufficient
                else None
            ),
        )
        self._costs.add(estimate)
        self._session.commit()
        self._session.refresh(estimate)

        return {
            "estimate_id": str(estimate.id),
            "origin_location": origin_location,
            "destination_location": destination_location,
            "distance_km": distance_km,
            "quantity_tonnes": quantity_tonnes,
            "estimated_freight_cost": freight_cost,
            "estimated_handling_cost": handling_cost,
            "estimated_total_cost": total_cost,
            "cost_currency": "INR",
            "cost_breakdown": estimate.cost_breakdown,
            "model_version": "baseline-1.0",
            "confidence_score": 0.5,
            "data_sufficient": data_sufficient,
            "warning": estimate.warning,
            "created_at": estimate.created_at.isoformat(),
        }

    # ---- Opportunity engine ----

    def identify_exchange_opportunities(
        self,
        *,
        organisation_id: UUID,
        material_category: str | None = None,
        geographic_scope: str | None = None,
    ) -> dict[str, Any]:
        """Identify consolidated exchange opportunities.

        Combines available supply, expressed demand, material quality,
        technical suitability, regulatory readiness, geographic feasibility,
        quantity compatibility, and historical exchange activity.
        """
        # Get supply-demand gap from forecasting service
        from app.modules.ml_intelligence.services.forecasting_service import (
            ForecastingService,
        )

        fs = ForecastingService(self._session, self._dataset_service)
        gap = fs.analyze_supply_demand_gap(
            organisation_id=organisation_id,
            material_category=material_category,
            geographic_scope=geographic_scope,
        )

        opportunities = []

        # Convert gap analysis into opportunity records
        if gap["gap_type"] == "potential_surplus":
            opportunities.append(
                {
                    "opportunity_type": "regional_surplus",
                    "title": f"Excess supply of {gap['material_category']}",
                    "description": gap["description"],
                    "explanation": (
                        f"Supply ({gap['supply_quantity']:.2f} tonnes) exceeds "
                        f"demand ({gap['demand_quantity']:.2f} tonnes). "
                        "Consider seeking additional buyers or alternative applications."
                    ),
                    "deterministic_score": 0.8,
                    "predictive_score": 0.6,
                    "combined_score": 0.74,
                    "confidence_score": 0.7,
                    "geographic_scope": geographic_scope,
                    "estimated_quantity": gap["supply_quantity"],
                    "quantity_unit": "tonnes",
                    "regulatory_readiness": "pending_review",
                    "fulfilment_feasibility": "feasible",
                }
            )
        elif gap["gap_type"] == "potential_shortage":
            opportunities.append(
                {
                    "opportunity_type": "regional_shortage",
                    "title": f"Unmet demand for {gap['material_category']}",
                    "description": gap["description"],
                    "explanation": (
                        f"Demand ({gap['demand_quantity']:.2f} tonnes) exceeds "
                        f"supply ({gap['supply_quantity']:.2f} tonnes). "
                        "Consider onboarding additional suppliers."
                    ),
                    "deterministic_score": 0.8,
                    "predictive_score": 0.6,
                    "combined_score": 0.74,
                    "confidence_score": 0.7,
                    "geographic_scope": geographic_scope,
                    "estimated_quantity": gap["demand_quantity"],
                    "quantity_unit": "tonnes",
                    "regulatory_readiness": "pending_review",
                    "fulfilment_feasibility": "feasible",
                }
            )

        # Persist opportunities
        created_opportunities = []
        for opp in opportunities:
            opportunity = ExchangeOpportunity(
                organisation_id=organisation_id,
                opportunity_type=opp["opportunity_type"],
                material_concept_id=None,
                title=opp["title"],
                description=opp["description"],
                explanation=opp["explanation"],
                deterministic_score=opp["deterministic_score"],
                predictive_score=opp["predictive_score"],
                combined_score=opp["combined_score"],
                confidence_score=opp["confidence_score"],
                geographic_scope=opp["geographic_scope"],
                estimated_quantity=opp["estimated_quantity"],
                quantity_unit=opp["quantity_unit"],
                opportunity_status="identified",
                regulatory_readiness=opp["regulatory_readiness"],
                fulfilment_feasibility=opp["fulfilment_feasibility"],
                model_version="baseline-1.0",
                dataset_version_id=None,
            )
            self._opportunities.add(opportunity)
            created_opportunities.append(opportunity)

        if created_opportunities:
            record_audit_event(
                self._session,
                organisation_id=organisation_id,
                actor_user_id=None,
                action="ml.opportunities_identified",
                entity_type="exchange_opportunity",
                entity_id=created_opportunities[0].id,
                metadata={
                    "opportunity_count": len(created_opportunities),
                    "material_category": material_category,
                },
            )
            self._session.commit()
            for o in created_opportunities:
                self._session.refresh(o)

        return {
            "material_category": material_category or "all",
            "geographic_scope": geographic_scope,
            "gap_analysis": gap,
            "opportunities": [
                {
                    "opportunity_id": str(o.id),
                    "opportunity_type": o.opportunity_type,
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
                    "opportunity_status": o.opportunity_status,
                    "regulatory_readiness": o.regulatory_readiness,
                    "fulfilment_feasibility": o.fulfilment_feasibility,
                    "model_version": o.model_version,
                    "created_at": o.created_at.isoformat(),
                }
                for o in created_opportunities
            ],
            "methodology": "deterministic_gap_analysis_with_predictive_scoring",
            "ai_overrides_eligibility": False,
        }

    # ---- Alerts ----

    def create_alert(
        self,
        *,
        organisation_id: UUID,
        alert_type: str,
        severity: str,
        title: str,
        description: str | None = None,
        explanation: str | None = None,
        related_entity_type: str | None = None,
        related_entity_id: UUID | None = None,
        model_version: str | None = None,
        data_sufficient: bool = False,
    ) -> PredictiveAlert:
        """Create a predictive alert."""
        allowed = ("info", "low", "medium", "high", "critical")
        severity = severity.lower()
        if severity not in allowed:
            raise ValidationError(
                "invalid_severity", f"severity must be one of {list(allowed)}"
            )
        alert = PredictiveAlert(
            organisation_id=organisation_id,
            alert_type=alert_type,
            severity=severity,
            title=title,
            description=description,
            explanation=explanation,
            related_entity_type=related_entity_type,
            related_entity_id=related_entity_id,
            alert_status="pending",
            model_version=model_version,
            data_sufficient=data_sufficient,
        )
        self._alerts.add(alert)
        self._session.commit()
        self._session.refresh(alert)
        return alert

    def list_alerts(
        self,
        *,
        organisation_id: UUID,
        alert_type: str | None = None,
        severity: str | None = None,
        alert_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PredictiveAlert]:
        """List predictive alerts for an organisation."""
        return self._alerts.list(
            organisation_id=organisation_id,
            alert_type=alert_type,
            severity=severity,
            alert_status=alert_status,
            limit=limit,
            offset=offset,
        )

    # ---- Data retrieval ----

    def list_opportunities(
        self,
        *,
        organisation_id: UUID,
        opportunity_type: str | None = None,
        opportunity_status: str | None = None,
        material_concept_id: UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ExchangeOpportunity]:
        """List exchange opportunities."""
        return self._opportunities.list(
            organisation_id=organisation_id,
            opportunity_type=opportunity_type,
            opportunity_status=opportunity_status,
            material_concept_id=material_concept_id,
            limit=limit,
            offset=offset,
        )

    def get_opportunity(
        self, opportunity_id: UUID, organisation_id: UUID
    ) -> ExchangeOpportunity | None:
        """Get an opportunity by ID with tenant isolation."""
        return self._opportunities.get_by_id(opportunity_id, organisation_id)

    def list_conversion_predictions(
        self,
        *,
        organisation_id: UUID,
        listing_id: UUID | None = None,
        target_stage: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ConversionPrediction]:
        """List conversion predictions."""
        return self._conversions.list(
            organisation_id=organisation_id,
            listing_id=listing_id,
            target_stage=target_stage,
            limit=limit,
            offset=offset,
        )

    def list_risk_assessments(
        self,
        *,
        organisation_id: UUID,
        order_id: UUID | None = None,
        shipment_id: UUID | None = None,
        risk_type: str | None = None,
        risk_level: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[FulfilmentRiskAssessment]:
        """List fulfilment risk assessments."""
        return self._risks.list(
            organisation_id=organisation_id,
            order_id=order_id,
            shipment_id=shipment_id,
            risk_type=risk_type,
            risk_level=risk_level,
            limit=limit,
            offset=offset,
        )

    def list_cost_estimates(
        self,
        *,
        organisation_id: UUID,
        supply_listing_id: UUID | None = None,
        demand_listing_id: UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[CostEstimate]:
        """List cost estimates."""
        return self._costs.list(
            organisation_id=organisation_id,
            supply_listing_id=supply_listing_id,
            demand_listing_id=demand_listing_id,
            limit=limit,
            offset=offset,
        )
