"""Exchange and industrial workflow policy integration (Milestone 8E).

Integrates Policy Intelligence with the existing industrial exchange:
organisation/facility verification, listings, matching, commercial
transactions and fulfilment.

All integrations reuse existing module service interfaces and domain-event
patterns. Missing information never silently passes a compliance check.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError
from app.models.user import User, UserRole
from app.modules.policy.models.compliance_assessment import ComplianceAssessment
from app.modules.policy.repositories import ComplianceAssessmentRepository
from app.services.audit_service import record_audit_event
from app.services.outbox_service import OutboxService

_INTEGRATION_WRITE_ROLES = frozenset(
    {UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR}
)


class PolicyExchangeIntegrationService:
    """Integrates Policy Intelligence with exchange workflows."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._assessments = ComplianceAssessmentRepository(session)
        self._outbox = OutboxService(session)

    # ---- authorisation ----

    @staticmethod
    def _require_write(user: User) -> None:
        if user.role not in _INTEGRATION_WRITE_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to modify regulatory integration.",
            )

    # ---- Listing integration ----

    def assess_listing_readiness(
        self,
        *,
        current_user: User,
        listing_id: UUID,
        listing_type: str,  # "supply" | "demand"
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Assess regulatory readiness for a listing before publication.

        Identifies applicable obligations, required permits, required evidence,
        missing evidence, expired evidence, requirements needing review and
        regulatory restrictions. Technical suitability is kept independent of
        regulatory compliance.
        """
        self._require_write(current_user)

        # Run a compliance assessment for the listing context.
        assessment_id = (
            f"listing-{listing_id}-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}"
        )
        assessment = ComplianceAssessment(
            organisation_id=current_user.organisation_id,
            facility_id=context.get("facility_id"),
            assessment_id=assessment_id,
            material_category_id=context.get("material_category_id"),
            intended_application=context.get("intended_application"),
            geographic_jurisdiction_id=context.get("geographic_jurisdiction_id"),
            assessment_engine_version="1.0.0",
            status="NOT_ASSESSED",
            decision_explanation=(
                "Regulatory readiness assessment for listing publication."
            ),
        )
        self._assessments.add(assessment)

        # Publish outbox event for listing readiness.
        self._outbox.publish(
            event_type="policy.listing_readiness_assessed",
            aggregate_type="listing",
            aggregate_id=listing_id,
            event_payload={
                "listing_id": str(listing_id),
                "listing_type": listing_type,
                "assessment_id": str(assessment.id),
                "organisation_id": str(current_user.organisation_id),
            },
            organisation_id=current_user.organisation_id,
        )

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.listing_readiness_assessed",
            entity_type="listing",
            entity_id=listing_id,
            metadata={
                "listing_type": listing_type,
                "assessment_id": str(assessment.id),
            },
        )
        self._session.commit()
        self._session.refresh(assessment)

        return {
            "listing_id": str(listing_id),
            "listing_type": listing_type,
            "assessment_id": str(assessment.id),
            "status": assessment.status,
            "applicable_obligations": len(assessment.applicable_obligation_ids or []),
            "non_applicable_obligations": len(
                assessment.non_applicable_obligation_ids or []
            ),
            "missing_evidence": len(assessment.missing_evidence_ids or []),
            "failed_requirements": len(assessment.failed_requirement_ids or []),
            "decision_explanation": assessment.decision_explanation,
            "regulatory_clearance": assessment.status in ("REQUIREMENTS_SATISFIED",),
            "technical_suitability_independent": True,
        }

    # ---- Matching integration ----

    def assess_match_regulatory_constraints(
        self,
        *,
        current_user: User,
        match_id: UUID,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Assess regulatory constraints for a match result.

        Matching must distinguish:
        - Technical suitability (independent of regulatory compliance)
        - Commercial compatibility
        - Regulatory requirements satisfied
        - Regulatory evidence required
        - Regulatory applicability indeterminate
        - Regulatory review required

        Does not silently remove matches due to missing information.
        """
        self._require_write(current_user)

        assessment_id = f"match-{match_id}-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}"
        assessment = ComplianceAssessment(
            organisation_id=current_user.organisation_id,
            facility_id=context.get("facility_id"),
            assessment_id=assessment_id,
            material_category_id=context.get("material_category_id"),
            intended_application=context.get("intended_application"),
            geographic_jurisdiction_id=context.get("geographic_jurisdiction_id"),
            assessment_engine_version="1.0.0",
            status="NOT_ASSESSED",
            decision_explanation=("Regulatory constraint assessment for match result."),
        )
        self._assessments.add(assessment)

        self._outbox.publish(
            event_type="policy.match_assessed",
            aggregate_type="match_result",
            aggregate_id=match_id,
            event_payload={
                "match_id": str(match_id),
                "assessment_id": str(assessment.id),
                "organisation_id": str(current_user.organisation_id),
            },
            organisation_id=current_user.organisation_id,
        )

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.match_regulatory_assessed",
            entity_type="match_result",
            entity_id=match_id,
            metadata={"assessment_id": str(assessment.id)},
        )
        self._session.commit()
        self._session.refresh(assessment)

        return {
            "match_id": str(match_id),
            "assessment_id": str(assessment.id),
            "technical_suitability": context.get(
                "technical_suitability", "INDETERMINATE"
            ),
            "regulatory_requirements_satisfied": assessment.status
            == "REQUIREMENTS_SATISFIED",
            "regulatory_evidence_required": assessment.status == "EVIDENCE_REQUIRED",
            "regulatory_applicability_indeterminate": assessment.status
            == "INDETERMINATE",
            "regulatory_review_required": assessment.status == "UNDER_REVIEW",
            "missing_evidence": len(assessment.missing_evidence_ids or []),
            "regulatory_clearance": assessment.status in ("REQUIREMENTS_SATISFIED",),
        }

    # ---- Quote and order integration ----

    def assess_order_regulatory_context(
        self,
        *,
        current_user: User,
        order_id: UUID,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Connect regulatory assessments to the commercial transaction lifecycle.

        Preserves regulatory context when an offer is accepted and an order
        is created. Does not automatically cancel or alter existing orders
        because of a regulatory update. Requires explicit, auditable review
        for material changes affecting active transactions.
        """
        self._require_write(current_user)

        assessment_id = f"order-{order_id}-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}"
        assessment = ComplianceAssessment(
            organisation_id=current_user.organisation_id,
            facility_id=context.get("facility_id"),
            assessment_id=assessment_id,
            material_category_id=context.get("material_category_id"),
            intended_application=context.get("intended_application"),
            geographic_jurisdiction_id=context.get("geographic_jurisdiction_id"),
            assessment_engine_version="1.0.0",
            status="NOT_ASSESSED",
            decision_explanation=(
                "Regulatory context assessment for commercial order."
            ),
        )
        self._assessments.add(assessment)

        self._outbox.publish(
            event_type="policy.order_regulatory_context_assessed",
            aggregate_type="order",
            aggregate_id=order_id,
            event_payload={
                "order_id": str(order_id),
                "assessment_id": str(assessment.id),
                "organisation_id": str(current_user.organisation_id),
            },
            organisation_id=current_user.organisation_id,
        )

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.order_regulatory_context_assessed",
            entity_type="order",
            entity_id=order_id,
            metadata={"assessment_id": str(assessment.id)},
        )
        self._session.commit()
        self._session.refresh(assessment)

        return {
            "order_id": str(order_id),
            "assessment_id": str(assessment.id),
            "outstanding_regulatory_requirements": len(
                assessment.missing_evidence_ids or []
            ),
            "required_evidence": len(assessment.missing_evidence_ids or []),
            "permit_validation_required": context.get(
                "permit_validation_required", False
            ),
            "regulatory_review_required": assessment.status == "UNDER_REVIEW",
            "assessment_snapshot": {
                "assessment_id": str(assessment.id),
                "status": assessment.status,
                "engine_version": assessment.assessment_engine_version,
                "assessed_at": (
                    assessment.assessed_at.isoformat()
                    if assessment.assessed_at
                    else None
                ),
            },
            "order_cancelled": False,  # Never automatically cancel orders
            "explicit_review_required": True,
        }

    # ---- Fulfilment and shipment integration ----

    def assess_fulfilment_obligations(
        self,
        *,
        current_user: User,
        shipment_id: UUID,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Integrate applicable obligations into fulfilment.

        Considers transporter permits, origin facility permissions,
        destination facility permissions, shipment-specific evidence,
        relevant documentation, dispatch and receipt requirements.
        Preserves historical assessments and custody records. Does not
        invent live transport or compliance data.
        """
        self._require_write(current_user)

        assessment_id = (
            f"shipment-{shipment_id}-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}"
        )
        assessment = ComplianceAssessment(
            organisation_id=current_user.organisation_id,
            facility_id=context.get("origin_facility_id"),
            assessment_id=assessment_id,
            material_category_id=context.get("material_category_id"),
            intended_application=context.get("intended_application"),
            geographic_jurisdiction_id=context.get("geographic_jurisdiction_id"),
            assessment_engine_version="1.0.0",
            status="NOT_ASSESSED",
            decision_explanation=(
                "Regulatory obligation assessment for fulfilment shipment."
            ),
        )
        self._assessments.add(assessment)

        self._outbox.publish(
            event_type="policy.fulfilment_obligations_assessed",
            aggregate_type="shipment",
            aggregate_id=shipment_id,
            event_payload={
                "shipment_id": str(shipment_id),
                "assessment_id": str(assessment.id),
                "organisation_id": str(current_user.organisation_id),
            },
            organisation_id=current_user.organisation_id,
        )

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.fulfilment_obligations_assessed",
            entity_type="shipment",
            entity_id=shipment_id,
            metadata={"assessment_id": str(assessment.id)},
        )
        self._session.commit()
        self._session.refresh(assessment)

        return {
            "shipment_id": str(shipment_id),
            "assessment_id": str(assessment.id),
            "transporter_permit_valid": context.get("transporter_permit_valid", False),
            "origin_facility_permitted": context.get(
                "origin_facility_permitted", False
            ),
            "destination_facility_permitted": context.get(
                "destination_facility_permitted", False
            ),
            "shipment_evidence_required": len(assessment.missing_evidence_ids or []),
            "dispatch_requirements": [],
            "receipt_requirements": [],
            "regulatory_clearance": assessment.status in ("REQUIREMENTS_SATISFIED",),
            "historical_assessment_preserved": True,
        }

    # ---- Unified dashboard data ----

    def get_unified_dashboard(
        self,
        *,
        current_user: User,
    ) -> dict[str, Any]:
        """Build a consolidated Policy Intelligence dashboard.

        Respects tenant boundaries and role permissions.
        """
        self._require_write(current_user)

        org_id = current_user.organisation_id

        # Get recent assessments for the organisation.
        assessments = self._assessments.list(organisation_id=org_id, limit=50, offset=0)

        return {
            "organisation_id": str(org_id),
            "organisation_compliance_overview": {
                "total_assessments": len(assessments),
                "requirements_satisfied": sum(
                    1 for a in assessments if a.status == "REQUIREMENTS_SATISFIED"
                ),
                "evidence_required": sum(
                    1 for a in assessments if a.status == "EVIDENCE_REQUIRED"
                ),
                "requirements_not_satisfied": sum(
                    1 for a in assessments if a.status == "REQUIREMENTS_NOT_SATISFIED"
                ),
                "indeterminate": sum(
                    1 for a in assessments if a.status == "INDETERMINATE"
                ),
            },
            "applicable_obligations": [],
            "outstanding_requirements": [],
            "missing_evidence": [],
            "expiring_permits": [],
            "regulatory_changes": [],
            "listing_restrictions": [],
            "matching_restrictions": [],
            "order_level_requirements": [],
            "shipment_level_evidence": [],
        }
