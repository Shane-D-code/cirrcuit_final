"""Service layer for policy obligations.

Owns the obligation lifecycle state machine, version snapshots, reviewer
decisions and audit events.  The organisation is always derived from
``current_user.organisation_id``; never from client input.

Only an approved extraction of a verified clause can support an authoritative
obligation.  Obligations are not created automatically for every extracted
clause.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.user import User, UserRole
from app.modules.policy.models.policy_obligation import PolicyObligation
from app.modules.policy.models.policy_obligation_review import PolicyObligationReview
from app.modules.policy.models.policy_obligation_version import PolicyObligationVersion
from app.modules.policy.repositories import PolicyObligationRepository
from app.services.audit_service import record_audit_event

# Roles authorised to approve / reject obligations (not every ADMIN).
_OBLIGATION_REVIEW_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST})
_OBLIGATION_WRITE_ROLES = frozenset(
    {UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR}
)

# Obligation lifecycle transitions.
# Key = current approval_state, value = set of allowed next states.
ALLOWED_OBLIGATION_TRANSITIONS: dict[str, frozenset[str]] = {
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

# States that require a reviewer decision.
REVIEWER_DECISION_STATES = frozenset(
    {"APPROVED", "REJECTED", "SUPERSEDED", "WITHDRAWN", "EXPIRED"}
)


class PolicyObligationService:
    """Obligation CRUD, lifecycle transitions and reviews."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._obligations = PolicyObligationRepository(session)

    # ---- authorisation helpers ----

    @staticmethod
    def _require_write(user: User) -> None:
        if user.role not in _OBLIGATION_WRITE_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to modify policy obligations.",
            )

    @staticmethod
    def _require_review(user: User) -> None:
        if user.role not in _OBLIGATION_REVIEW_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only administrators and analysts may review or approve obligations.",
            )

    # ---- lifecycle validation ----

    @staticmethod
    def _validate_transition(current_state: str, new_state: str) -> None:
        allowed = ALLOWED_OBLIGATION_TRANSITIONS.get(current_state, frozenset())
        if new_state not in allowed:
            raise ConflictError(
                "invalid_state_transition",
                f"Cannot transition obligation from '{current_state}' to '{new_state}'.",
                details={"current_state": current_state, "new_state": new_state},
            )

    @staticmethod
    def _snapshot(obligation: PolicyObligation) -> dict[str, Any]:
        return {
            "obligation_id": obligation.obligation_id,
            "title": obligation.title,
            "description": obligation.description,
            "obligation_category": obligation.obligation_category,
            "source_clause_id": str(obligation.source_clause_id)
            if obligation.source_clause_id
            else None,
            "source_document_id": str(obligation.source_document_id)
            if obligation.source_document_id
            else None,
            "source_document_version_id": str(obligation.source_document_version_id)
            if obligation.source_document_version_id
            else None,
            "source_authority_id": str(obligation.source_authority_id)
            if obligation.source_authority_id
            else None,
            "responsible_entity_type_id": str(obligation.responsible_entity_type_id)
            if obligation.responsible_entity_type_id
            else None,
            "applicable_organisation_type": obligation.applicable_organisation_type,
            "applicable_facility_type": obligation.applicable_facility_type,
            "industrial_activity_id": str(obligation.industrial_activity_id)
            if obligation.industrial_activity_id
            else None,
            "material_category_id": str(obligation.material_category_id)
            if obligation.material_category_id
            else None,
            "intended_application": obligation.intended_application,
            "geographic_jurisdiction_id": str(obligation.geographic_jurisdiction_id)
            if obligation.geographic_jurisdiction_id
            else None,
            "required_evidence_type_ids": [
                str(e) for e in (obligation.required_evidence_type_ids or [])
            ],
            "effective_date": obligation.effective_date.isoformat()
            if obligation.effective_date
            else None,
            "expiry_date": obligation.expiry_date.isoformat()
            if obligation.expiry_date
            else None,
            "supersedes_obligation_id": str(obligation.supersedes_obligation_id)
            if obligation.supersedes_obligation_id
            else None,
            "severity_classification": obligation.severity_classification,
            "verification_state": obligation.verification_state,
            "approval_state": obligation.approval_state,
            "version": obligation.version,
        }

    # ---- CRUD ----

    def create_obligation(
        self,
        *,
        current_user: User,
        obligation_id: str,
        title: str,
        description: str | None = None,
        obligation_category: str = "OTHER",
        source_clause_id: UUID | None = None,
        source_document_id: UUID | None = None,
        source_document_version_id: UUID | None = None,
        source_authority_id: UUID | None = None,
        responsible_entity_type_id: UUID | None = None,
        applicable_organisation_type: str | None = None,
        applicable_facility_type: str | None = None,
        industrial_activity_id: UUID | None = None,
        material_category_id: UUID | None = None,
        intended_application: str | None = None,
        geographic_jurisdiction_id: UUID | None = None,
        required_evidence_type_ids: list[UUID] | None = None,
        effective_date: date | None = None,
        expiry_date: date | None = None,
        supersedes_obligation_id: UUID | None = None,
        severity_classification: str = "MEDIUM",
    ) -> PolicyObligation:
        """Create a new obligation in DRAFT state.

        The obligation starts as DRAFT / unverified.  It must be reviewed and
        approved before it becomes an authoritative obligation.
        """
        self._require_write(current_user)

        # Duplicate detection scoped to the caller's organisation.
        existing = self._obligations.get_by_obligation_id(
            obligation_id=obligation_id,
            organisation_id=current_user.organisation_id,
        )
        if existing is not None:
            raise ConflictError(
                "duplicate_obligation",
                "An obligation with this identifier already exists.",
                details={"obligation_id": str(existing.id)},
            )

        # If it supersedes another obligation, that obligation must be visible.
        if supersedes_obligation_id is not None:
            parent = self._obligations.get_by_id(
                obligation_id=supersedes_obligation_id,
                organisation_id=current_user.organisation_id,
            )
            if parent is None:
                raise NotFoundError(
                    "superseded_obligation_not_found",
                    "The superseded obligation was not found.",
                )

        obligation = PolicyObligation(
            organisation_id=current_user.organisation_id,
            obligation_id=obligation_id.strip(),
            title=title.strip(),
            description=description,
            obligation_category=obligation_category,
            source_clause_id=source_clause_id,
            source_document_id=source_document_id,
            source_document_version_id=source_document_version_id,
            source_authority_id=source_authority_id,
            responsible_entity_type_id=responsible_entity_type_id,
            applicable_organisation_type=applicable_organisation_type,
            applicable_facility_type=applicable_facility_type,
            industrial_activity_id=industrial_activity_id,
            material_category_id=material_category_id,
            intended_application=intended_application,
            geographic_jurisdiction_id=geographic_jurisdiction_id,
            required_evidence_type_ids=required_evidence_type_ids or [],
            effective_date=effective_date,
            expiry_date=expiry_date,
            supersedes_obligation_id=supersedes_obligation_id,
            severity_classification=severity_classification,
            verification_state="unverified",
            approval_state="DRAFT",
            version=1,
        )
        self._obligations.add(obligation)

        # Create initial version snapshot.
        version = PolicyObligationVersion(
            obligation_id=obligation.id,
            version_number=1,
            snapshot_data=self._snapshot(obligation),
            change_reason="Initial obligation version",
            created_by_user_id=current_user.id,
        )
        self._session.add(version)

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.obligation_created",
            entity_type="policy_obligation",
            entity_id=obligation.id,
            metadata={
                "obligation_id": obligation.obligation_id,
                "approval_state": obligation.approval_state,
                "verification_state": obligation.verification_state,
            },
        )
        self._session.commit()
        self._session.refresh(obligation)
        
        # Emit real-time event
        from app.core.realtime import emit_outbox_and_realtime
        emit_outbox_and_realtime(
            self._session,
            organisation_id=current_user.organisation_id,
            event_type="obligation.created",
            aggregate_type="obligation",
            aggregate_id=obligation.id,
            payload={
                "obligation_id": obligation.obligation_id,
                "title": obligation.title,
                "category": obligation.obligation_category,
                "severity": obligation.severity_classification,
                "approval_state": obligation.approval_state,
            },
        )
        
        return obligation

    def get_obligation(
        self,
        *,
        organisation_id: UUID,
        obligation_id: UUID,
    ) -> PolicyObligation | None:
        return self._obligations.get_by_id(
            obligation_id=obligation_id,
            organisation_id=organisation_id,
        )

    def list_obligations(
        self,
        *,
        organisation_id: UUID,
        document_id: UUID | None = None,
        clause_id: UUID | None = None,
        obligation_category: str | None = None,
        approval_state: str | None = None,
        verification_state: str | None = None,
        material_category_id: UUID | None = None,
        industrial_activity_id: UUID | None = None,
        jurisdiction_id: UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyObligation]:
        return self._obligations.list(
            organisation_id=organisation_id,
            document_id=document_id,
            clause_id=clause_id,
            obligation_category=obligation_category,
            approval_state=approval_state,
            verification_state=verification_state,
            material_category_id=material_category_id,
            industrial_activity_id=industrial_activity_id,
            jurisdiction_id=jurisdiction_id,
            limit=limit,
            offset=offset,
        )

    def count_obligations(
        self,
        *,
        organisation_id: UUID,
        **filters: Any,
    ) -> int:
        return self._obligations.count(organisation_id=organisation_id, **filters)

    def update_obligation(
        self,
        *,
        current_user: User,
        obligation_id: UUID,
        updates: dict[str, Any],
        create_version: bool = True,
    ) -> PolicyObligation:
        """Update an obligation's mutable fields.

        Only DRAFT obligations can be freely updated.  Approved/ACTIVE
        obligations require a new version through the review workflow.
        """
        self._require_write(current_user)
        obligation = self._obligations.get_by_id(
            obligation_id=obligation_id,
            organisation_id=current_user.organisation_id,
        )
        if obligation is None:
            raise NotFoundError("obligation_not_found", "Policy obligation not found.")

        if obligation.approval_state not in ("DRAFT", "EXTRACTION_PENDING"):
            raise ConflictError(
                "obligation_not_editable",
                f"Obligation in state '{obligation.approval_state}' cannot be "
                f"updated directly. Use the review workflow.",
                details={"approval_state": obligation.approval_state},
            )

        changed_fields: list[str] = []
        for field, value in updates.items():
            if hasattr(obligation, field) and getattr(obligation, field) != value:
                setattr(obligation, field, value)
                changed_fields.append(field)

        if changed_fields:
            if create_version:
                obligation.version = (obligation.version or 1) + 1
                version = PolicyObligationVersion(
                    obligation_id=obligation.id,
                    version_number=obligation.version,
                    snapshot_data=self._snapshot(obligation),
                    change_reason="Updated obligation fields: "
                    + ", ".join(changed_fields),
                    created_by_user_id=current_user.id,
                )
                self._session.add(version)
            record_audit_event(
                self._session,
                organisation_id=current_user.organisation_id,
                actor_user_id=current_user.id,
                action="policy.obligation_updated",
                entity_type="policy_obligation",
                entity_id=obligation.id,
                metadata={
                    "changed_fields": changed_fields,
                    "version": obligation.version,
                },
            )
            self._session.commit()
            self._session.refresh(obligation)
        return obligation

    # ---- Lifecycle transitions ----

    def transition_state(
        self,
        *,
        current_user: User,
        obligation_id: UUID,
        new_state: str,
        reason: str | None = None,
    ) -> PolicyObligation:
        """Transition an obligation through its lifecycle.

        Transitions to APPROVED, REJECTED, SUPERSEDED, WITHDRAWN or EXPIRED
        require reviewer authorisation and record an obligation review.
        """
        self._require_write(current_user)
        obligation = self._obligations.get_by_id(
            obligation_id=obligation_id,
            organisation_id=current_user.organisation_id,
        )
        if obligation is None:
            raise NotFoundError("obligation_not_found", "Policy obligation not found.")

        self._validate_transition(obligation.approval_state, new_state)

        requires_reviewer = new_state in REVIEWER_DECISION_STATES
        if requires_reviewer:
            self._require_review(current_user)

        previous_state = obligation.approval_state
        obligation.approval_state = new_state
        obligation.updated_at = datetime.now(UTC)

        # Record a review for reviewer-driven transitions.
        if requires_reviewer:
            review = PolicyObligationReview(
                obligation_id=obligation.id,
                reviewer_user_id=current_user.id,
                decision=new_state.lower()
                if new_state in ("APPROVED", "REJECTED")
                else "review_required",
                decision_reason=reason,
                previous_state=previous_state,
                new_state=new_state,
                original_data_snapshot=self._snapshot(obligation),
            )
            self._session.add(review)

        # Create a new version snapshot when the state changes.
        obligation.version = (obligation.version or 1) + 1
        version = PolicyObligationVersion(
            obligation_id=obligation.id,
            version_number=obligation.version,
            snapshot_data=self._snapshot(obligation),
            change_reason=f"State transition {previous_state} -> {new_state}: {reason or ''}",
            created_by_user_id=current_user.id,
        )
        self._session.add(version)

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action=f"policy.obligation_transitioned_{new_state.lower()}",
            entity_type="policy_obligation",
            entity_id=obligation.id,
            metadata={
                "obligation_id": obligation.obligation_id,
                "previous_state": previous_state,
                "new_state": new_state,
                "reason": reason,
            },
        )
        self._session.commit()
        self._session.refresh(obligation)
        return obligation

    # ---- Reviews ----

    def review_obligation(
        self,
        *,
        current_user: User,
        obligation_id: UUID,
        decision: str,
        decision_reason: str | None = None,
        new_state: str | None = None,
        corrected_data: dict[str, Any] | None = None,
    ) -> PolicyObligation:
        """Record a reviewer decision on an obligation.

        Only authorised reviewers may approve or reject obligations.
        """
        self._require_review(current_user)
        obligation = self._obligations.get_by_id(
            obligation_id=obligation_id,
            organisation_id=current_user.organisation_id,
        )
        if obligation is None:
            raise NotFoundError("obligation_not_found", "Policy obligation not found.")

        valid_decisions = frozenset({"approved", "rejected", "review_required"})
        if decision not in valid_decisions:
            raise ConflictError(
                "invalid_decision",
                f"Decision must be one of {sorted(valid_decisions)}.",
                details={"decision": decision},
            )

        # Determine the new state from the decision.
        if decision == "approved":
            target_state = new_state or "APPROVED"
        elif decision == "rejected":
            target_state = new_state or "REJECTED"
        else:
            target_state = new_state or obligation.approval_state

        previous_state = obligation.approval_state
        self._validate_transition(previous_state, target_state)
        obligation.approval_state = target_state
        obligation.updated_at = datetime.now(UTC)

        review = PolicyObligationReview(
            obligation_id=obligation.id,
            reviewer_user_id=current_user.id,
            decision=decision,
            decision_reason=decision_reason,
            previous_state=previous_state,
            new_state=target_state,
            original_data_snapshot=self._snapshot(obligation),
            corrected_data=corrected_data,
        )
        self._session.add(review)

        # Version snapshot.
        obligation.version = (obligation.version or 1) + 1
        version = PolicyObligationVersion(
            obligation_id=obligation.id,
            version_number=obligation.version,
            snapshot_data=self._snapshot(obligation),
            change_reason=f"Review decision {decision}: {previous_state} -> {target_state}",
            created_by_user_id=current_user.id,
        )
        self._session.add(version)

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action=f"policy.obligation_reviewed_{decision}",
            entity_type="policy_obligation",
            entity_id=obligation.id,
            metadata={
                "obligation_id": obligation.obligation_id,
                "decision": decision,
                "previous_state": previous_state,
                "new_state": target_state,
                "decision_reason": decision_reason,
                "has_corrections": corrected_data is not None,
            },
        )
        self._session.commit()
        self._session.refresh(obligation)
        return obligation

    def list_reviews(
        self,
        *,
        organisation_id: UUID,
        obligation_id: UUID,
    ) -> list[PolicyObligationReview]:
        obligation = self._obligations.get_by_id(
            obligation_id=obligation_id,
            organisation_id=organisation_id,
        )
        if obligation is None:
            raise NotFoundError("obligation_not_found", "Policy obligation not found.")
        return sorted(obligation.reviews, key=lambda r: r.created_at)

    def list_pending_review(
        self,
        *,
        organisation_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyObligation]:
        """Obligations awaiting human review (DRAFT / EXTRACTION_PENDING / UNDER_REVIEW)."""
        return self._obligations.list(
            organisation_id=organisation_id,
            approval_states=["DRAFT", "EXTRACTION_PENDING", "UNDER_REVIEW"],
            limit=limit,
            offset=offset,
        )
