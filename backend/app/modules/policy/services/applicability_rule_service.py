"""Service layer for applicability rules.

Owns rule CRUD, condition management, the review workflow and audit events
for applicability rules.  Rules are evaluated by the deterministic
applicability engine (app/modules/policy/applicability_engine/); no LLM is
involved in authoritative applicability decisions.

The organisation is always derived from ``current_user.organisation_id``.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.user import User, UserRole
from app.modules.policy.applicability_engine import evaluate_rule
from app.modules.policy.models.applicability_condition import ApplicabilityCondition
from app.modules.policy.models.applicability_rule import ApplicabilityRule
from app.modules.policy.models.applicability_rule_review import ApplicabilityRuleReview
from app.modules.policy.models.applicability_rule_version import (
    ApplicabilityRuleVersion,
)
from app.modules.policy.repositories import ApplicabilityRuleRepository
from app.services.audit_service import record_audit_event

_RULE_REVIEW_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST})
_RULE_WRITE_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR})

ALLOWED_RULE_TRANSITIONS: dict[str, frozenset[str]] = {
    "DRAFT": frozenset({"EXTRACTION_PENDING", "UNDER_REVIEW", "REJECTED"}),
    "EXTRACTION_PENDING": frozenset({"DRAFT", "UNDER_REVIEW", "REJECTED"}),
    "UNDER_REVIEW": frozenset({"APPROVED", "REJECTED"}),
    "APPROVED": frozenset({"ACTIVE", "REJECTED", "SUPERSEDED", "WITHDRAWN"}),
    "ACTIVE": frozenset({"EXPIRED", "SUPERSEDED", "WITHDRAWN"}),
    "SUPERSEDED": frozenset(),
    "WITHDRAWN": frozenset(),
    "EXPIRED": frozenset(),
    "REJECTED": frozenset({"DRAFT"}),
}

REVIEWER_DECISION_STATES = frozenset(
    {"APPROVED", "REJECTED", "SUPERSEDED", "WITHDRAWN", "EXPIRED"}
)


class ApplicabilityRuleService:
    """Applicability rule CRUD, conditions, reviews and evaluation."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._rules = ApplicabilityRuleRepository(session)

    # ---- authorisation helpers ----

    @staticmethod
    def _require_write(user: User) -> None:
        if user.role not in _RULE_WRITE_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to modify applicability rules.",
            )

    @staticmethod
    def _require_review(user: User) -> None:
        if user.role not in _RULE_REVIEW_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only administrators and analysts may review or approve rules.",
            )

    @staticmethod
    def _validate_transition(current_state: str, new_state: str) -> None:
        allowed = ALLOWED_RULE_TRANSITIONS.get(current_state, frozenset())
        if new_state not in allowed:
            raise ConflictError(
                "invalid_state_transition",
                f"Cannot transition rule from '{current_state}' to '{new_state}'.",
                details={"current_state": current_state, "new_state": new_state},
            )

    @staticmethod
    def _snapshot(rule: ApplicabilityRule) -> dict[str, Any]:
        return {
            "rule_id": rule.rule_id,
            "title": rule.title,
            "description": rule.description,
            "obligation_id": str(rule.obligation_id) if rule.obligation_id else None,
            "source_clause_ids": [str(c) for c in (rule.source_clause_ids or [])],
            "version": rule.version,
            "rule_logic": rule.rule_logic,
            "effective_from": rule.effective_from.isoformat()
            if rule.effective_from
            else None,
            "effective_to": rule.effective_to.isoformat()
            if rule.effective_to
            else None,
            "is_active": rule.is_active,
            "review_status": rule.review_status,
            "approval_state": rule.approval_state,
            "test_cases": rule.test_cases,
        }

    # ---- CRUD ----

    def create_rule(
        self,
        *,
        current_user: User,
        rule_id: str,
        title: str,
        description: str | None = None,
        obligation_id: UUID | None = None,
        source_clause_ids: list[UUID] | None = None,
        rule_logic: str = "AND",
        effective_from: date | None = None,
        effective_to: date | None = None,
        is_active: bool = False,
        test_cases: list[dict[str, Any]] | None = None,
        conditions: list[dict[str, Any]] | None = None,
    ) -> ApplicabilityRule:
        """Create a new applicability rule in DRAFT state.

        ``conditions`` is a list of condition dicts with keys:
        condition_group, group_logic, condition_type, operator, value,
        negation, is_required, sort_order.
        """
        self._require_write(current_user)

        # Verify the obligation is visible if provided.
        if obligation_id is not None:
            from app.modules.policy.repositories import PolicyObligationRepository

            obligations = PolicyObligationRepository(self._session)
            obligation = obligations.get_by_id(
                obligation_id=obligation_id,
                organisation_id=current_user.organisation_id,
            )
            if obligation is None:
                raise NotFoundError(
                    "obligation_not_found", "Policy obligation not found."
                )

        # Duplicate detection scoped to the caller's organisation.
        existing = self._rules.get_by_rule_id(
            rule_id=rule_id,
            organisation_id=current_user.organisation_id,
        )
        if existing is not None:
            raise ConflictError(
                "duplicate_rule",
                "A rule with this identifier already exists.",
                details={"rule_id": str(existing.id)},
            )

        rule = ApplicabilityRule(
            organisation_id=current_user.organisation_id,
            rule_id=rule_id.strip(),
            title=title.strip(),
            description=description,
            obligation_id=obligation_id,
            source_clause_ids=source_clause_ids or [],
            version=1,
            rule_logic=rule_logic,
            effective_from=effective_from,
            effective_to=effective_to,
            is_active=is_active,
            review_status="pending",
            approval_state="DRAFT",
            test_cases=test_cases or [],
        )
        self._rules.add(rule)

        # Create conditions.
        condition_list = conditions or []
        for idx, cond_data in enumerate(condition_list):
            condition = ApplicabilityCondition(
                rule_id=rule.id,
                condition_group=cond_data.get("condition_group", 1),
                group_logic=cond_data.get("group_logic", "AND"),
                condition_type=cond_data["condition_type"],
                operator=cond_data["operator"],
                value=cond_data.get("value", []),
                negation=cond_data.get("negation", False),
                is_required=cond_data.get("is_required", True),
                sort_order=cond_data.get("sort_order", idx),
            )
            self._session.add(condition)

        # Create initial version snapshot.
        version = ApplicabilityRuleVersion(
            rule_id=rule.id,
            version_number=1,
            snapshot_data=self._snapshot(rule),
            change_reason="Initial rule version",
            created_by_user_id=current_user.id,
        )
        self._session.add(version)

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.applicability_rule_created",
            entity_type="applicability_rule",
            entity_id=rule.id,
            metadata={
                "rule_id": rule.rule_id,
                "obligation_id": str(rule.obligation_id)
                if rule.obligation_id
                else None,
                "approval_state": rule.approval_state,
            },
        )
        self._session.commit()
        self._session.refresh(rule)
        return rule

    def get_rule(
        self,
        *,
        organisation_id: UUID,
        rule_id: UUID,
    ) -> ApplicabilityRule | None:
        return self._rules.get_by_id(
            rule_id=rule_id,
            organisation_id=organisation_id,
        )

    def list_rules(
        self,
        *,
        organisation_id: UUID,
        obligation_id: UUID | None = None,
        is_active: bool | None = None,
        review_status: str | None = None,
        approval_state: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ApplicabilityRule]:
        return self._rules.list(
            organisation_id=organisation_id,
            obligation_id=obligation_id,
            is_active=is_active,
            review_status=review_status,
            approval_state=approval_state,
            limit=limit,
            offset=offset,
        )

    def count_rules(
        self,
        *,
        organisation_id: UUID,
        **filters: Any,
    ) -> int:
        return self._rules.count(organisation_id=organisation_id, **filters)

    def update_rule(
        self,
        *,
        current_user: User,
        rule_id: UUID,
        updates: dict[str, Any],
        create_version: bool = True,
    ) -> ApplicabilityRule:
        """Update a rule's mutable fields. Only DRAFT rules are directly editable."""
        self._require_write(current_user)
        rule = self._rules.get_by_id(
            rule_id=rule_id,
            organisation_id=current_user.organisation_id,
        )
        if rule is None:
            raise NotFoundError("rule_not_found", "Applicability rule not found.")

        if rule.approval_state not in ("DRAFT", "EXTRACTION_PENDING"):
            raise ConflictError(
                "rule_not_editable",
                f"Rule in state '{rule.approval_state}' cannot be updated directly.",
                details={"approval_state": rule.approval_state},
            )

        changed_fields: list[str] = []
        for field, value in updates.items():
            if hasattr(rule, field) and getattr(rule, field) != value:
                setattr(rule, field, value)
                changed_fields.append(field)

        if changed_fields:
            if create_version:
                rule.version = (rule.version or 1) + 1
                version = ApplicabilityRuleVersion(
                    rule_id=rule.id,
                    version_number=rule.version,
                    snapshot_data=self._snapshot(rule),
                    change_reason="Updated rule fields: " + ", ".join(changed_fields),
                    created_by_user_id=current_user.id,
                )
                self._session.add(version)
            record_audit_event(
                self._session,
                organisation_id=current_user.organisation_id,
                actor_user_id=current_user.id,
                action="policy.applicability_rule_updated",
                entity_type="applicability_rule",
                entity_id=rule.id,
                metadata={"changed_fields": changed_fields, "version": rule.version},
            )
            self._session.commit()
            self._session.refresh(rule)
        return rule

    def replace_conditions(
        self,
        *,
        current_user: User,
        rule_id: UUID,
        conditions: list[dict[str, Any]],
    ) -> ApplicabilityRule:
        """Replace all conditions of a rule (DRAFT / EXTRACTION_PENDING only)."""
        self._require_write(current_user)
        rule = self._rules.get_by_id(
            rule_id=rule_id,
            organisation_id=current_user.organisation_id,
        )
        if rule is None:
            raise NotFoundError("rule_not_found", "Applicability rule not found.")
        if rule.approval_state not in ("DRAFT", "EXTRACTION_PENDING"):
            raise ConflictError(
                "rule_not_editable",
                f"Rule conditions cannot be replaced in state '{rule.approval_state}'.",
            )
        # Delete existing conditions.
        for condition in list(rule.conditions or []):
            self._session.delete(condition)
        # Create new conditions.
        for idx, cond_data in enumerate(conditions):
            condition = ApplicabilityCondition(
                rule_id=rule.id,
                condition_group=cond_data.get("condition_group", 1),
                group_logic=cond_data.get("group_logic", "AND"),
                condition_type=cond_data["condition_type"],
                operator=cond_data["operator"],
                value=cond_data.get("value", []),
                negation=cond_data.get("negation", False),
                is_required=cond_data.get("is_required", True),
                sort_order=cond_data.get("sort_order", idx),
            )
            self._session.add(condition)
        rule.version = (rule.version or 1) + 1
        version = ApplicabilityRuleVersion(
            rule_id=rule.id,
            version_number=rule.version,
            snapshot_data=self._snapshot(rule),
            change_reason="Replaced rule conditions",
            created_by_user_id=current_user.id,
        )
        self._session.add(version)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.applicability_rule_conditions_replaced",
            entity_type="applicability_rule",
            entity_id=rule.id,
            metadata={"condition_count": len(conditions)},
        )
        self._session.commit()
        self._session.refresh(rule)
        return rule

    # ---- Evaluation ----

    def evaluate_rule(
        self,
        *,
        organisation_id: UUID,
        rule_id: UUID,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Evaluate a single rule deterministically against a context."""
        rule = self._rules.get_by_id(
            rule_id=rule_id,
            organisation_id=organisation_id,
        )
        if rule is None:
            raise NotFoundError("rule_not_found", "Applicability rule not found.")
        result, explanation, condition_evals = evaluate_rule(rule, context)
        return {
            "rule_id": str(rule.id),
            "rule_id_code": rule.rule_id,
            "obligation_id": str(rule.obligation_id) if rule.obligation_id else None,
            "result": result,
            "explanation": explanation,
            "conditions": condition_evals,
        }

    # ---- Lifecycle transitions ----

    def transition_state(
        self,
        *,
        current_user: User,
        rule_id: UUID,
        new_state: str,
        reason: str | None = None,
    ) -> ApplicabilityRule:
        self._require_write(current_user)
        rule = self._rules.get_by_id(
            rule_id=rule_id,
            organisation_id=current_user.organisation_id,
        )
        if rule is None:
            raise NotFoundError("rule_not_found", "Applicability rule not found.")
        self._validate_transition(rule.approval_state, new_state)

        requires_reviewer = new_state in REVIEWER_DECISION_STATES
        if requires_reviewer:
            self._require_review(current_user)

        previous_state = rule.approval_state
        rule.approval_state = new_state
        rule.updated_at = datetime.now(UTC)

        if requires_reviewer:
            review = ApplicabilityRuleReview(
                rule_id=rule.id,
                reviewer_user_id=current_user.id,
                decision=new_state.lower()
                if new_state in ("APPROVED", "REJECTED")
                else "review_required",
                decision_reason=reason,
                previous_state=previous_state,
                new_state=new_state,
                original_data_snapshot=self._snapshot(rule),
            )
            self._session.add(review)

        rule.version = (rule.version or 1) + 1
        version = ApplicabilityRuleVersion(
            rule_id=rule.id,
            version_number=rule.version,
            snapshot_data=self._snapshot(rule),
            change_reason=f"State transition {previous_state} -> {new_state}: {reason or ''}",
            created_by_user_id=current_user.id,
        )
        self._session.add(version)

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action=f"policy.applicability_rule_transitioned_{new_state.lower()}",
            entity_type="applicability_rule",
            entity_id=rule.id,
            metadata={
                "rule_id": rule.rule_id,
                "previous_state": previous_state,
                "new_state": new_state,
                "reason": reason,
            },
        )
        self._session.commit()
        self._session.refresh(rule)
        return rule

    def review_rule(
        self,
        *,
        current_user: User,
        rule_id: UUID,
        decision: str,
        decision_reason: str | None = None,
        new_state: str | None = None,
        corrected_data: dict[str, Any] | None = None,
    ) -> ApplicabilityRule:
        self._require_review(current_user)
        rule = self._rules.get_by_id(
            rule_id=rule_id,
            organisation_id=current_user.organisation_id,
        )
        if rule is None:
            raise NotFoundError("rule_not_found", "Applicability rule not found.")

        valid_decisions = frozenset({"approved", "rejected", "review_required"})
        if decision not in valid_decisions:
            raise ConflictError(
                "invalid_decision",
                f"Decision must be one of {sorted(valid_decisions)}.",
                details={"decision": decision},
            )

        if decision == "approved":
            target_state = new_state or "APPROVED"
        elif decision == "rejected":
            target_state = new_state or "REJECTED"
        else:
            target_state = new_state or rule.approval_state

        previous_state = rule.approval_state
        self._validate_transition(previous_state, target_state)
        rule.approval_state = target_state
        rule.updated_at = datetime.now(UTC)

        review = ApplicabilityRuleReview(
            rule_id=rule.id,
            reviewer_user_id=current_user.id,
            decision=decision,
            decision_reason=decision_reason,
            previous_state=previous_state,
            new_state=target_state,
            original_data_snapshot=self._snapshot(rule),
            corrected_data=corrected_data,
        )
        self._session.add(review)

        rule.version = (rule.version or 1) + 1
        version = ApplicabilityRuleVersion(
            rule_id=rule.id,
            version_number=rule.version,
            snapshot_data=self._snapshot(rule),
            change_reason=f"Review decision {decision}: {previous_state} -> {target_state}",
            created_by_user_id=current_user.id,
        )
        self._session.add(version)

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action=f"policy.applicability_rule_reviewed_{decision}",
            entity_type="applicability_rule",
            entity_id=rule.id,
            metadata={
                "rule_id": rule.rule_id,
                "decision": decision,
                "previous_state": previous_state,
                "new_state": target_state,
                "decision_reason": decision_reason,
                "has_corrections": corrected_data is not None,
            },
        )
        self._session.commit()
        self._session.refresh(rule)
        return rule

    def list_reviews(
        self,
        *,
        organisation_id: UUID,
        rule_id: UUID,
    ) -> list[ApplicabilityRuleReview]:
        rule = self._rules.get_by_id(
            rule_id=rule_id,
            organisation_id=organisation_id,
        )
        if rule is None:
            raise NotFoundError("rule_not_found", "Applicability rule not found.")
        return sorted(rule.reviews, key=lambda r: r.created_at)

    def list_pending_review(
        self,
        *,
        organisation_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ApplicabilityRule]:
        """Rules awaiting human review."""
        return self._rules.list(
            organisation_id=organisation_id,
            approval_states=["DRAFT", "EXTRACTION_PENDING", "UNDER_REVIEW"],
            limit=limit,
            offset=offset,
        )
