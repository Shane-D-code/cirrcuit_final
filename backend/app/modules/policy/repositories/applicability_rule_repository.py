"""Repository for applicability rules.

Organisation-scoped: organisation-owned rules are visible only to their
owning organisation; global reference rules (organisation_id is NULL) are
visible to every organisation. Conditions are loaded through the rule.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.modules.policy.models.applicability_rule import ApplicabilityRule


class ApplicabilityRuleRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        rule_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> ApplicabilityRule | None:
        rule = self._session.get(ApplicabilityRule, rule_id)
        if rule is None:
            return None
        if not self._visible(rule, organisation_id):
            return None
        return rule

    def get_by_rule_id(
        self,
        rule_id: str,
        organisation_id: uuid.UUID | None,
    ) -> ApplicabilityRule | None:
        stmt = select(ApplicabilityRule).where(ApplicabilityRule.rule_id == rule_id)
        result = self._session.scalars(stmt).first()
        if result is None:
            return None
        if not self._visible(result, organisation_id):
            return None
        return result

    def list(
        self,
        organisation_id: uuid.UUID | None,
        obligation_id: uuid.UUID | None = None,
        is_active: bool | None = None,
        review_status: str | None = None,
        approval_state: str | None = None,
        approval_states: list[str] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ApplicabilityRule]:
        stmt = (
            select(ApplicabilityRule)
            .options(
                selectinload(ApplicabilityRule.conditions),
                joinedload(ApplicabilityRule.obligation),
            )
            .where(
                or_(
                    ApplicabilityRule.organisation_id.is_(None),
                    ApplicabilityRule.organisation_id == organisation_id,
                )
            )
        )
        if obligation_id is not None:
            stmt = stmt.where(ApplicabilityRule.obligation_id == obligation_id)
        if is_active is not None:
            stmt = stmt.where(ApplicabilityRule.is_active == is_active)
        if review_status is not None:
            stmt = stmt.where(ApplicabilityRule.review_status == review_status)
        if approval_states is not None:
            stmt = stmt.where(ApplicabilityRule.approval_state.in_(approval_states))
        elif approval_state is not None:
            stmt = stmt.where(ApplicabilityRule.approval_state == approval_state)
        stmt = (
            stmt.order_by(ApplicabilityRule.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(ApplicabilityRule.id)).where(
            or_(
                ApplicabilityRule.organisation_id.is_(None),
                ApplicabilityRule.organisation_id == organisation_id,
            )
        )
        for column, value in filters.items():
            if hasattr(ApplicabilityRule, column) and value is not None:
                stmt = stmt.where(getattr(ApplicabilityRule, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, rule: ApplicabilityRule) -> ApplicabilityRule:
        self._session.add(rule)
        self._session.flush()
        return rule

    def delete(self, rule: ApplicabilityRule) -> None:
        self._session.delete(rule)
        self._session.flush()

    @staticmethod
    def _visible(rule: ApplicabilityRule, organisation_id: uuid.UUID | None) -> bool:
        if rule.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return rule.organisation_id == organisation_id
