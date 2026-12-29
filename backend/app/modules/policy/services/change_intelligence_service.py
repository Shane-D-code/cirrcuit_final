"""Service layer for regulatory change intelligence (Milestone 8D).

Detects regulatory changes, classifies their impact, and manages the human
review workflow. AI-generated suggestions require human review. A detected
amendment does not automatically declare an organisation non-compliant.
Original documents and previous versions are preserved; nothing is
overwritten.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.user import User, UserRole
from app.modules.policy.models.policy_change_event import PolicyChangeEvent
from app.modules.policy.repositories import (
    PolicyChangeEventRepository,
    PolicyDocumentRepository,
)
from app.services.audit_service import record_audit_event
from app.services.outbox_service import OutboxService

_CHANGE_WRITE_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST})
_CHANGE_REVIEW_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST})


class ChangeIntelligenceService:
    """Regulatory change detection, impact classification and review."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._events = PolicyChangeEventRepository(session)
        self._documents = PolicyDocumentRepository(session)
        self._outbox = OutboxService(session)

    # ---- authorisation ----

    @staticmethod
    def _require_write(user: User) -> None:
        if user.role not in _CHANGE_WRITE_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only administrators and analysts may manage change events.",
            )

    @staticmethod
    def _require_review(user: User) -> None:
        if user.role not in _CHANGE_REVIEW_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only administrators and analysts may review change events.",
            )

    # ---- Change event creation ----

    def create_change_event(
        self,
        *,
        current_user: User,
        change_type: str,
        title: str,
        description: str | None = None,
        source_document_id: UUID | None = None,
        source_document_version_id: UUID | None = None,
        previous_document_version_id: UUID | None = None,
        affected_obligation_ids: list[UUID] | None = None,
        affected_rule_ids: list[UUID] | None = None,
        affected_profile_ids: list[UUID] | None = None,
        affected_organisation_ids: list[UUID] | None = None,
        affected_facility_ids: list[UUID] | None = None,
        affected_material_ids: list[UUID] | None = None,
        impact_classification: str = "REQUIRES_REVIEW",
        reassessment_required: bool = False,
        ai_suggested: bool = False,
    ) -> PolicyChangeEvent:
        """Create a new policy change event.

        The event starts with review_status 'pending' and requires human
        review before any reassessment is triggered.
        """
        self._require_write(current_user)

        # Verify source document visibility if provided.
        if source_document_id is not None:
            doc = self._documents.get_by_id(
                document_id=source_document_id,
                organisation_id=current_user.organisation_id,
            )
            if doc is None:
                raise NotFoundError(
                    "source_document_not_found", "Source document not found."
                )

        event = PolicyChangeEvent(
            organisation_id=current_user.organisation_id,
            change_type=change_type,
            title=title.strip(),
            description=description,
            source_document_id=source_document_id,
            source_document_version_id=source_document_version_id,
            previous_document_version_id=previous_document_version_id,
            affected_obligation_ids=affected_obligation_ids or [],
            affected_rule_ids=affected_rule_ids or [],
            affected_profile_ids=affected_profile_ids or [],
            affected_organisation_ids=affected_organisation_ids or [],
            affected_facility_ids=affected_facility_ids or [],
            affected_material_ids=affected_material_ids or [],
            impact_classification=impact_classification,
            reassessment_required=reassessment_required,
            review_status="pending",
            ai_suggested=ai_suggested,
        )
        self._events.add(event)

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.change_event_created",
            entity_type="policy_change_event",
            entity_id=event.id,
            metadata={
                "change_type": change_type,
                "impact_classification": impact_classification,
                "ai_suggested": ai_suggested,
            },
        )

        # Publish outbox event for notification subscribers.
        self._outbox.publish(
            event_type="policy.change_detected",
            aggregate_type="policy_change_event",
            aggregate_id=event.id,
            event_payload={
                "change_event_id": str(event.id),
                "change_type": change_type,
                "title": event.title,
                "impact_classification": impact_classification,
                "ai_suggested": ai_suggested,
            },
            organisation_id=current_user.organisation_id,
        )

        self._session.commit()
        self._session.refresh(event)
        return event

    def get_event(
        self,
        *,
        organisation_id: UUID,
        event_id: UUID,
    ) -> PolicyChangeEvent | None:
        return self._events.get_by_id(event_id, organisation_id)

    def list_events(
        self,
        *,
        organisation_id: UUID,
        change_type: str | None = None,
        impact_classification: str | None = None,
        review_status: str | None = None,
        ai_suggested: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyChangeEvent]:
        return self._events.list(
            organisation_id=organisation_id,
            change_type=change_type,
            impact_classification=impact_classification,
            review_status=review_status,
            ai_suggested=ai_suggested,
            limit=limit,
            offset=offset,
        )

    def count_events(
        self,
        *,
        organisation_id: UUID,
        **filters: Any,
    ) -> int:
        return self._events.count(organisation_id=organisation_id, **filters)

    # ---- Review workflow ----

    def review_event(
        self,
        *,
        current_user: User,
        event_id: UUID,
        decision: str,
        decision_reason: str | None = None,
        reviewer_notes: str | None = None,
    ) -> PolicyChangeEvent:
        """Record a reviewer decision on a change event.

        Only authorised reviewers may approve/reject change events.
        Approving a change event with reassessment_required=true triggers
        affected reassessments.
        """
        self._require_review(current_user)
        event = self._events.get_by_id(
            event_id=event_id,
            organisation_id=current_user.organisation_id,
        )
        if event is None:
            raise NotFoundError("change_event_not_found", "Change event not found.")

        valid_decisions = frozenset({"approved", "rejected", "review_required"})
        if decision not in valid_decisions:
            raise ConflictError(
                "invalid_decision",
                f"Decision must be one of {sorted(valid_decisions)}.",
                details={"decision": decision},
            )

        previous_status = event.review_status
        event.review_status = decision
        event.reviewer_decision = decision
        event.reviewer_notes = reviewer_notes

        if decision == "approved":
            event.reassessment_required = True

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action=f"policy.change_event_reviewed_{decision}",
            entity_type="policy_change_event",
            entity_id=event.id,
            metadata={
                "change_type": event.change_type,
                "previous_status": previous_status,
                "new_status": decision,
                "decision_reason": decision_reason,
            },
        )

        self._session.commit()
        self._session.refresh(event)
        return event

    # ---- Impact analysis helpers ----

    def classify_impact(
        self,
        *,
        change_type: str,
        affected_obligation_count: int,
        affected_rule_count: int,
        affected_profile_count: int,
        affected_organisation_count: int,
        ai_suggested: bool = False,
    ) -> str:
        """Classify the impact of a regulatory change.

        Classification logic:
        - CONFIRMED_IMPACT: verified change affecting obligations/rules/profiles
        - POTENTIAL_IMPACT: AI-suggested change with affected entities
        - REQUIRES_REVIEW: any change requiring human review (default)
        - NO_IDENTIFIED_IMPACT: no affected entities identified

        AI-suggested changes are never automatically classified as
        CONFIRMED_IMPACT without human review.
        """
        if ai_suggested:
            if affected_obligation_count > 0 or affected_rule_count > 0:
                return "POTENTIAL_IMPACT"
            return "REQUIRES_REVIEW"

        if (
            affected_obligation_count > 0
            or affected_rule_count > 0
            or affected_profile_count > 0
        ):
            return "CONFIRMED_IMPACT"

        if affected_organisation_count > 0:
            return "POTENTIAL_IMPACT"

        return "REQUIRES_REVIEW"

    def should_trigger_reassessment(
        self,
        *,
        event_id: UUID,
        organisation_id: UUID,
    ) -> dict[str, Any]:
        """Determine whether a change event should trigger reassessment."""
        event = self._events.get_by_id(event_id, organisation_id)
        if event is None:
            raise NotFoundError("change_event_not_found", "Change event not found.")

        triggers: list[str] = []
        if event.impact_classification in (
            "CONFIRMED_IMPACT",
            "POTENTIAL_IMPACT",
        ):
            triggers.append(f"impact classification: {event.impact_classification}")
        if event.reassessment_required:
            triggers.append("reassessment required flag set")
        if event.change_type in ("amendment", "supersession", "changed_clause"):
            triggers.append(f"change type: {event.change_type}")

        return {
            "event_id": str(event.id),
            "should_reassess": event.reassessment_required
            or event.impact_classification != "NO_IDENTIFIED_IMPACT",
            "triggers": triggers,
            "impact_classification": event.impact_classification,
            "review_status": event.review_status,
        }
