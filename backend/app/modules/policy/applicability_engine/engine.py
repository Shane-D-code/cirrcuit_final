"""Deterministic applicability engine.

Evaluates whether a regulatory obligation applies to a particular
organisation, facility, material or industrial activity, using versioned
applicability rules. Evaluation is purely deterministic: no LLM is involved.

Three-valued logic (Kleene logic) is used throughout:

  TRUE     = the condition is satisfied
  FALSE    = the condition is violated
  INDETERMINATE = a required input is missing, so the outcome cannot be
                 determined from the available evidence

Missing required information never yields a false non-applicability result.
"""

from __future__ import annotations

from datetime import date
from typing import Any
from uuid import UUID

from app.modules.policy.models.applicability_condition import ApplicabilityCondition
from app.modules.policy.models.applicability_rule import ApplicabilityRule

# ---------------------------------------------------------------------------
# Three-valued logic
# ---------------------------------------------------------------------------

TRUE = "TRUE"
FALSE = "FALSE"
INDETERMINATE = "INDETERMINATE"

THREE_VALUES = frozenset({TRUE, FALSE, INDETERMINATE})


def _combine_and(values: list[str]) -> str:
    """AND logic across a list of three-valued results."""
    if FALSE in values:
        return FALSE
    if INDETERMINATE in values:
        return INDETERMINATE
    return TRUE


def _combine_or(values: list[str]) -> str:
    """OR logic across a list of three-valued results."""
    if TRUE in values:
        return TRUE
    if INDETERMINATE in values:
        return INDETERMINATE
    return FALSE


def _negate(value: str) -> str:
    if value == TRUE:
        return FALSE
    if value == FALSE:
        return TRUE
    return INDETERMINATE


# ---------------------------------------------------------------------------
# Context accessors
# ---------------------------------------------------------------------------


def _context_value(context: dict[str, Any], condition_type: str) -> Any:
    """Extract the raw value for a condition type from the evaluation context."""
    mapping = {
        "organisation_type": context.get("organisation_type"),
        "organisation_verification": context.get("organisation_verification_status"),
        "facility_type": context.get("facility_type"),
        "facility_location": {
            "state": context.get("facility_location_state"),
            "country": context.get("facility_location_country"),
        },
        "industrial_activity": context.get("industrial_activity"),
        "material_category": context.get("material_category"),
        "intended_application": context.get("intended_application"),
        "quantity_threshold": context.get("quantity"),
        "regulatory_jurisdiction": context.get("regulatory_jurisdiction"),
        "permit_statuses": context.get("permit_statuses", []),
        "effective_date": context.get("effective_date"),
        "exemption": None,
    }
    return mapping.get(condition_type)


# ---------------------------------------------------------------------------
# Operator evaluation
# ---------------------------------------------------------------------------


def _evaluate_operator(
    operator: str,
    context_value: Any,
    condition_value: list[Any],
) -> str:
    """Evaluate a single condition operator against the context value.

    Returns TRUE / FALSE / INDETERMINATE.
    """
    # If there is no context value and the operator needs one, indeterminate.
    if context_value is None and operator not in ("is_null",):
        return INDETERMINATE

    try:
        if operator == "equals":
            return TRUE if context_value in condition_value else FALSE
        if operator == "not_equals":
            return TRUE if context_value not in condition_value else FALSE
        if operator == "in":
            return TRUE if context_value in condition_value else FALSE
        if operator == "not_in":
            return TRUE if context_value not in condition_value else FALSE
        if operator == "greater_than":
            if context_value is None:
                return INDETERMINATE
            return TRUE if context_value > condition_value[0] else FALSE
        if operator == "greater_than_or_equal":
            if context_value is None:
                return INDETERMINATE
            return TRUE if context_value >= condition_value[0] else FALSE
        if operator == "less_than":
            if context_value is None:
                return INDETERMINATE
            return TRUE if context_value < condition_value[0] else FALSE
        if operator == "less_than_or_equal":
            if context_value is None:
                return INDETERMINATE
            return TRUE if context_value <= condition_value[0] else FALSE
        if operator == "contains":
            if isinstance(context_value, (str, list)):
                return TRUE if condition_value[0] in context_value else FALSE
            return INDETERMINATE
        if operator == "not_contains":
            if isinstance(context_value, (str, list)):
                return TRUE if condition_value[0] not in context_value else FALSE
            return INDETERMINATE
        if operator == "is_null":
            return TRUE if context_value is None else FALSE
        if operator == "is_not_null":
            return TRUE if context_value is not None else FALSE
    except (TypeError, IndexError):
        # Incomparable types or missing condition value → indeterminate.
        return INDETERMINATE
    return INDETERMINATE


# ---------------------------------------------------------------------------
# Condition evaluation
# ---------------------------------------------------------------------------


def evaluate_condition(
    condition: ApplicabilityCondition,
    context: dict[str, Any],
) -> tuple[str, str | None]:
    """Evaluate a single condition.

    Returns (result, explanation_fragment).
    """
    context_value = _context_value(context, condition.condition_type)
    is_missing = context_value is None

    if condition.condition_type == "exemption":
        # An exemption condition has no context value of its own; it is
        # evaluated against the rule's exemption semantics. Treat missing as
        # not-applicable-exemption (i.e. the exemption does not apply).
        raw = (
            FALSE
            if is_missing
            else _evaluate_operator(
                condition.operator, context_value, condition.value or []
            )
        )
    elif is_missing and condition.is_required:
        return INDETERMINATE, (
            f"required input '{condition.condition_type}' is not available"
        )
    elif is_missing and not condition.is_required:
        # Non-required condition with missing input: skip it (treated as TRUE).
        return TRUE, f"optional condition '{condition.condition_type}' not provided"

    raw = _evaluate_operator(condition.operator, context_value, condition.value or [])
    if condition.negation:
        raw = _negate(raw)

    fragment = (
        f"{condition.condition_type} {condition.operator} {condition.value} → {raw}"
    )
    if condition.negation:
        fragment = f"NOT ({fragment})"
    return raw, fragment


# ---------------------------------------------------------------------------
# Group evaluation
# ---------------------------------------------------------------------------


def evaluate_condition_group(
    conditions: list[ApplicabilityCondition],
    context: dict[str, Any],
) -> tuple[str, list[str]]:
    """Evaluate all conditions in a group using the group's logic (AND/OR).

    Returns (group_result, explanation_fragments).
    """
    if not conditions:
        return TRUE, []

    group_logic = conditions[0].group_logic if conditions else "AND"
    results: list[str] = []
    fragments: list[str] = []
    for condition in conditions:
        result, fragment = evaluate_condition(condition, context)
        results.append(result)
        fragments.append(fragment)

    if group_logic == "OR":
        return _combine_or(results), fragments
    return _combine_and(results), fragments


# ---------------------------------------------------------------------------
# Rule evaluation
# ---------------------------------------------------------------------------


def _rule_date_window_ok(
    rule: ApplicabilityRule,
    effective_date: date | None,
) -> tuple[bool, str | None]:
    """Check whether the rule is in force at the given effective date."""
    if effective_date is None:
        return True, None
    if rule.effective_from is not None and effective_date < rule.effective_from:
        return False, (
            f"rule not yet effective (starts {rule.effective_from.isoformat()})"
        )
    if rule.effective_to is not None and effective_date > rule.effective_to:
        return False, f"rule expired (ended {rule.effective_to.isoformat()})"
    return True, None


def evaluate_rule(
    rule: ApplicabilityRule,
    context: dict[str, Any],
) -> tuple[str, str | None, list[dict[str, Any]]]:
    """Evaluate a single applicability rule against a context.

    Returns (result, explanation, condition_evaluations).

    result is one of APPLICABLE / NOT_APPLICABLE / INDETERMINATE.
    """
    # Rule active flag: an inactive rule never applies.
    if not rule.is_active:
        return (
            "NOT_APPLICABLE",
            "rule is not active",
            [],
        )

    # Rule effective window.
    effective_date = context.get("effective_date")
    in_window, window_reason = _rule_date_window_ok(rule, effective_date)
    if not in_window:
        return (
            "NOT_APPLICABLE",
            window_reason or "rule not in force at this date",
            [],
        )

    # Group conditions by condition_group.
    groups: dict[int, list[ApplicabilityCondition]] = {}
    for condition in rule.conditions or []:
        groups.setdefault(condition.condition_group, []).append(condition)

    # Sort groups by group number for deterministic ordering.
    group_ids = sorted(groups.keys())
    group_results: list[str] = []
    all_fragments: list[str] = []
    condition_evals: list[dict[str, Any]] = []

    for gid in group_ids:
        conditions = sorted(groups[gid], key=lambda c: c.sort_order)
        group_result, fragments = evaluate_condition_group(conditions, context)
        group_results.append(group_result)
        all_fragments.extend(fragments)
        for condition in conditions:
            condition_evals.append(
                {
                    "condition_type": condition.condition_type,
                    "operator": condition.operator,
                    "value": condition.value,
                    "condition_group": condition.condition_group,
                }
            )

    # Combine groups according to rule_logic.
    if rule.rule_logic == "OR":
        rule_result = _combine_or(group_results)
    else:
        rule_result = _combine_and(group_results)

    # Exemptions: if any exemption condition in any group is TRUE, the rule
    # does not apply.
    exemption_conditions = [
        c for c in (rule.conditions or []) if c.condition_type == "exemption"
    ]
    if exemption_conditions:
        exemption_results = []
        for condition in exemption_conditions:
            result, _ = evaluate_condition(condition, context)
            exemption_results.append(result)
        if TRUE in exemption_results:
            rule_result = "NOT_APPLICABLE"
            all_fragments.append(
                "exemption condition matched → obligation does not apply"
            )

    # Map three-valued logic to applicability result.
    if rule_result == TRUE:
        applicability = "APPLICABLE"
        explanation = "; ".join(all_fragments) or "all conditions satisfied"
    elif rule_result == FALSE:
        applicability = "NOT_APPLICABLE"
        explanation = "; ".join(all_fragments) or "at least one condition not satisfied"
    else:
        applicability = "INDETERMINATE"
        explanation = (
            "required input missing: " + "; ".join(all_fragments)
            if all_fragments
            else "insufficient information to determine applicability"
        )

    return applicability, explanation, condition_evals


# ---------------------------------------------------------------------------
# Obligation evaluation
# ---------------------------------------------------------------------------


def evaluate_obligation(
    obligation_id: UUID,
    rules: list[ApplicabilityRule],
    context: dict[str, Any],
) -> dict[str, Any]:
    """Evaluate whether an obligation applies given its rules and context.

    Returns a dict with the obligation's overall applicability result,
    explanation, and per-rule details.
    """
    if not rules:
        return {
            "obligation_id": str(obligation_id),
            "result": "INDETERMINATE",
            "explanation": "no applicability rules defined for this obligation",
            "rule_evaluations": [],
        }

    rule_results: list[dict[str, Any]] = []
    any_applicable = False
    any_indeterminate = False

    for rule in rules:
        result, explanation, cond_evals = evaluate_rule(rule, context)
        rule_results.append(
            {
                "rule_id": str(rule.id),
                "rule_id_code": rule.rule_id,
                "rule_version": rule.version,
                "result": result,
                "explanation": explanation,
                "conditions": cond_evals,
            }
        )
        if result == "APPLICABLE":
            any_applicable = True
        elif result == "INDETERMINATE":
            any_indeterminate = True

    if any_applicable:
        overall = "APPLICABLE"
        explanation = "at least one applicability rule is satisfied"
    elif any_indeterminate:
        overall = "INDETERMINATE"
        explanation = "some rules could not be fully evaluated due to missing inputs"
    else:
        overall = "NOT_APPLICABLE"
        explanation = "no applicability rule is satisfied"

    return {
        "obligation_id": str(obligation_id),
        "result": overall,
        "explanation": explanation,
        "rule_evaluations": rule_results,
    }


def evaluate_obligations(
    obligations_rules: list[tuple[UUID, list[ApplicabilityRule]]],
    context: dict[str, Any],
) -> list[dict[str, Any]]:
    """Evaluate multiple obligations against the same context.

    Returns a list of per-obligation evaluation results.
    """
    return [
        evaluate_obligation(obligation_id, rules, context)
        for obligation_id, rules in obligations_rules
    ]
