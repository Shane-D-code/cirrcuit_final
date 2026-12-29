"""Module C: Commercial ranking of eligible candidates only.

S = wE(E) + wQ(Q) + wC(C) + wD(D) + wT(T) + wQf(Qf) + wDc(Dc)

All components are normalised to [0, 1] before aggregation. Cost and distance
are min-max normalised within the eligible cohort of a single run. Weights are
loaded from the active versioned scoring configuration (never hardcoded), and
unavailable components are excluded with remaining weights renormalised.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from app.models.matching import MatchResult, MatchScoringConfig
from app.modules.matching.config import (
    COMPONENT_LABELS,
    timing_ideal_lead_days,
    validate_weights,
)


@dataclass
class RankingInput:
    result: MatchResult
    evidence_completeness: float
    quality_fit: float
    quantity_ratio: float
    delivery_constraints_score: float
    supply_availability_date: date
    demand_target_delivery_date: date
    delivered_cost_total: Decimal | None
    distance_km: float | None


def _minmax(values: list[float]) -> tuple[float, float]:
    return min(values), max(values)


def _normalise_minmax(value: float, low: float, high: float) -> float:
    if high == low:
        return 1.0
    return max(0.0, min(1.0, 1.0 - (value - low) / (high - low)))


def rank_eligible_candidates(
    *,
    candidates: list[RankingInput],
    config: MatchScoringConfig,
) -> list[dict[str, Any]]:
    """Assign deterministic ranks and explainable ranking components.

    Returns a list of dicts ``{"result": MatchResult, "score": Decimal,
    "components": dict, "positive_reasons": list[str]}`` sorted by descending
    score with deterministic UUID tie-breaks.
    """
    if not candidates:
        return []
    weights = validate_weights(config.weights)
    ideal_lead = timing_ideal_lead_days(config)

    costs = [
        float(c.delivered_cost_total)
        for c in candidates
        if c.delivered_cost_total is not None
    ]
    distances = [c.distance_km for c in candidates if c.distance_km is not None]
    cost_range = _minmax(costs) if costs else None
    distance_range = _minmax(distances) if distances else None

    ranked: list[dict[str, Any]] = []
    for candidate in candidates:
        result = candidate.result
        days_early = (
            candidate.demand_target_delivery_date - candidate.supply_availability_date
        ).days
        timing_score = 0.5 + 0.5 * max(0.0, min(1.0, days_early / ideal_lead))

        components: dict[str, float] = {
            "evidence": max(0.0, min(1.0, candidate.evidence_completeness)),
            "quality": max(0.0, min(1.0, candidate.quality_fit)),
            "quantity": max(0.0, min(1.0, candidate.quantity_ratio)),
            "timing": timing_score,
            "delivery_constraints": max(
                0.0, min(1.0, candidate.delivery_constraints_score)
            ),
        }
        explanations: dict[str, str] = {
            "evidence": "Fraction of evaluated requirements with satisfied outcomes and linked evidence.",
            "quality": "Shared suitability engine score blended with buyer-specific property fit.",
            "quantity": "Requested quantity divided by available supply quantity (capped at 1).",
            "timing": f"Availability timing relative to documented {ideal_lead:g}-day ideal lead assumption.",
            "delivery_constraints": "Supply cadence compatibility with demand delivery frequency.",
        }
        unavailable: list[str] = []

        if candidate.delivered_cost_total is not None and cost_range is not None:
            components["cost"] = _normalise_minmax(
                float(candidate.delivered_cost_total), cost_range[0], cost_range[1]
            )
            explanations["cost"] = (
                "Min-max normalised delivered cost within this eligible cohort "
                "(lower cost scores higher)."
            )
        else:
            unavailable.append("cost")

        if candidate.distance_km is not None and distance_range is not None:
            components["distance"] = _normalise_minmax(
                candidate.distance_km, distance_range[0], distance_range[1]
            )
            explanations["distance"] = (
                "Min-max normalised PostGIS straight-line distance within this "
                "eligible cohort (shorter straight-line distance scores higher; "
                "not a freight route distance)."
            )
        else:
            unavailable.append("distance")

        active_weights = {
            key: weight for key, weight in weights.items() if key not in unavailable
        }
        total_active_weight = sum(active_weights.values())
        if total_active_weight <= 0:
            raise ValueError("No ranking components available for eligible candidates.")

        breakdown: dict[str, Any] = {}
        for key, weight in weights.items():
            if key in unavailable:
                breakdown[key] = {
                    "label": COMPONENT_LABELS[key],
                    "normalised_score": None,
                    "weight": weight,
                    "effective_weight": 0.0,
                    "weighted_points": None,
                    "explanation": "Component unavailable; excluded and weights renormalised.",
                }
                continue
            score_component = components[key]
            effective_weight = weight / total_active_weight
            breakdown[key] = {
                "label": COMPONENT_LABELS[key],
                "normalised_score": round(score_component, 4),
                "weight": weight,
                "effective_weight": round(effective_weight, 6),
                "weighted_points": round(effective_weight * score_component * 100.0, 3),
                "explanation": explanations[key],
            }

        final_score = round(
            sum(
                (active_weights[key] / total_active_weight) * components[key] * 100.0
                for key in active_weights
            ),
            3,
        )
        result.ranking_score = Decimal(f"{final_score:.3f}")
        result.ranking_components = {
            "config_version": config.config_version,
            "aggregation": "Weighted sum of normalised [0,1] components, scaled to 0-100",
            "unavailable_components": unavailable,
            "components": breakdown,
            "score": final_score,
        }
        ranked.append(
            {
                "result": result,
                "score": result.ranking_score,
                "components": result.ranking_components,
                "positive_reasons": [
                    f"Ranking score {final_score:.2f}/100 using {config.config_version}.",
                    "Eligible for commercial ranking after deterministic filtering.",
                ],
            }
        )

    ranked.sort(
        key=lambda item: (
            -item["score"],
            str(item["result"].supply_listing_id),
            str(item["result"].demand_listing_id),
        )
    )
    for index, item in enumerate(ranked, start=1):
        item["result"].rank = index
    return ranked
