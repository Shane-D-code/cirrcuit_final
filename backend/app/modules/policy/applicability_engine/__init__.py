"""Deterministic applicability engine package.

Evaluates whether regulatory obligations apply to a particular organisation,
facility, material or industrial activity using versioned applicability rules.
Evaluation is purely deterministic; no LLM is involved.
"""

from app.modules.policy.applicability_engine.engine import (
    FALSE,
    INDETERMINATE,
    TRUE,
    evaluate_obligation,
    evaluate_obligations,
    evaluate_rule,
)

__all__ = [
    "FALSE",
    "INDETERMINATE",
    "TRUE",
    "evaluate_obligation",
    "evaluate_obligations",
    "evaluate_rule",
]
