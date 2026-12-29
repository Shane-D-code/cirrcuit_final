"""Versioned, documented commercial scoring configuration (Module C).

No commercial weighting is hardcoded in engine logic. Weights are read from
``match_scoring_configs`` and validated before every run; historical runs
reference the exact config version used at run time.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.models.matching import MatchScoringConfig
from app.models.user import User
from app.services.audit_service import record_audit_event

MATCH_VERSION = "4.0.0"

COMPONENT_KEYS: tuple[str, ...] = (
    "evidence",
    "quality",
    "cost",
    "distance",
    "quantity",
    "timing",
    "delivery_constraints",
)

COMPONENT_LABELS: dict[str, str] = {
    "evidence": "Evidence completeness (E)",
    "quality": "Material quality fit",
    "cost": "Delivered-cost competitiveness (C)",
    "distance": "Distance competitiveness (D)",
    "quantity": "Quantity fit (Q)",
    "timing": "Availability timing compatibility (T)",
    "delivery_constraints": "Delivery constraints fit",
}


def validate_weights(weights: dict[str, Any]) -> dict[str, float]:
    """Validate that weights are documented, non-negative and sum to 1.0."""
    if not isinstance(weights, dict):
        raise ValidationError("invalid_scoring_weights", "Weights must be an object.")
    unknown = set(weights) - set(COMPONENT_KEYS)
    missing = set(COMPONENT_KEYS) - set(weights)
    if unknown or missing:
        raise ValidationError(
            "invalid_scoring_weights",
            f"Weight keys must be exactly {list(COMPONENT_KEYS)}.",
        )
    result: dict[str, float] = {}
    for key in COMPONENT_KEYS:
        value = weights[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValidationError(
                "invalid_scoring_weights", f"Weight '{key}' must be numeric."
            )
        number = float(value)
        if number < 0:
            raise ValidationError(
                "invalid_scoring_weights", f"Weight '{key}' must be non-negative."
            )
        result[key] = number
    total = sum(result.values())
    if abs(total - 1.0) > 1e-6:
        raise ValidationError(
            "invalid_scoring_weights", f"Scoring weights must sum to 1.0 (got {total})."
        )
    return result


def get_active_scoring_config(session: Session) -> MatchScoringConfig:
    config = session.scalar(
        select(MatchScoringConfig)
        .where(MatchScoringConfig.is_active.is_(True))
        .order_by(MatchScoringConfig.created_at.desc())
        .limit(1)
    )
    if config is None:
        raise ValidationError(
            "scoring_config_unavailable",
            "No active scoring configuration exists. Configure one before running matches.",
        )
    validate_weights(config.weights)
    return config


def get_scoring_config_by_version(
    session: Session, config_version: str
) -> MatchScoringConfig:
    config = session.scalar(
        select(MatchScoringConfig).where(
            MatchScoringConfig.config_version == config_version
        )
    )
    if config is None:
        raise ValidationError(
            "scoring_config_not_found",
            f"Scoring configuration version '{config_version}' does not exist.",
        )
    return config


def create_scoring_config(
    session: Session,
    *,
    actor: User,
    config_version: str,
    description: str,
    weights: dict[str, Any],
    assumptions: dict[str, Any],
) -> MatchScoringConfig:
    """Create a new immutable scoring configuration version and activate it."""
    if not assumptions or not isinstance(assumptions, dict):
        raise ValidationError(
            "invalid_scoring_assumptions",
            "Documented scoring assumptions are required.",
        )
    validated = validate_weights(weights)
    existing = session.scalar(
        select(MatchScoringConfig).where(
            MatchScoringConfig.config_version == config_version
        )
    )
    if existing is not None:
        raise ValidationError(
            "scoring_config_version_exists",
            f"Scoring configuration version '{config_version}' already exists.",
        )

    now = datetime.now(UTC)
    active_configs = list(
        session.scalars(
            select(MatchScoringConfig).where(MatchScoringConfig.is_active.is_(True))
        ).all()
    )
    for active in active_configs:
        active.is_active = False
        active.updated_at = now

    config = MatchScoringConfig(
        config_version=config_version,
        description=description,
        weights=validated,
        assumptions=assumptions,
        is_active=True,
        created_by_user_id=actor.id,
    )
    session.add(config)
    record_audit_event(
        session,
        organisation_id=actor.organisation_id,
        actor_user_id=actor.id,
        action="match.scoring_config_created",
        entity_type="match_scoring_config",
        entity_id=config.id,
        metadata={
            "config_version": config_version,
            "weights": validated,
            "assumptions": assumptions,
        },
    )
    session.commit()
    session.refresh(config)
    return config


def availability_ttl_hours(config: MatchScoringConfig) -> float:
    """Read the documented run TTL without inventing a hardcoded default."""
    value = config.assumptions.get("run_ttl_hours")
    if isinstance(value, (int, float)) and value > 0:
        return float(value)
    raise ValidationError(
        "scoring_assumption_missing",
        "Active scoring configuration must document run_ttl_hours.",
    )


def timing_ideal_lead_days(config: MatchScoringConfig) -> float:
    value = config.assumptions.get("timing_ideal_lead_days")
    if isinstance(value, (int, float)) and value > 0:
        return float(value)
    raise ValidationError(
        "scoring_assumption_missing",
        "Active scoring configuration must document timing_ideal_lead_days.",
    )
