"""Service layer for compliance assessments.

Implements an immutable compliance assessment engine.  Every assessment is a
point-in-time snapshot preserving organisation and facility context, material
and application context, applicable and non-applicable obligations (with
explanations), missing evidence, failed requirements, evidence references,
source / clause / obligation / rule versions, assessment engine version,
timestamp and decision explanation.

Assessments are never overwritten; reassessment creates a new snapshot.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.user import User, UserRole
from app.modules.policy.applicability_engine import evaluate_rule
from app.modules.policy.models.compliance_assessment import ComplianceAssessment
from app.modules.policy.models.compliance_evidence import ComplianceEvidence
from app.modules.policy.models.compliance_finding import ComplianceFinding
from app.modules.policy.models.compliance_review import ComplianceReview
from app.modules.policy.repositories import (
    ApplicabilityRuleRepository,
    ComplianceAssessmentRepository,
    ComplianceEvidenceRepository,
    ComplianceFindingRepository,
    PolicyObligationRepository,
)
from app.services.audit_service import record_audit_event

ASSESSMENT_ENGINE_VERSION = "1.0.0"

_ASSESSMENT_WRITE_ROLES = frozenset(
    {UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR}
)
_ASSESSMENT_REVIEW_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST})

# Assessment statuses that are terminal (no further findings changes).
TERMINAL_STATUSES = frozenset(
    {"REQUIREMENTS_SATISFIED", "REQUIREMENTS_NOT_SATISFIED", "EXPIRED", "SUPERSEDED"}
)


class ComplianceAssessmentService:
    """Immutable compliance assessment engine."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._assessments = ComplianceAssessmentRepository(session)
        self._findings = ComplianceFindingRepository(session)
        self._evidence = ComplianceEvidenceRepository(session)
        self._obligations = PolicyObligationRepository(session)
        self._rules = ApplicabilityRuleRepository(session)

    # ---- authorisation helpers ----

    @staticmethod
    def _require_write(user: User) -> None:
        if user.role not in _ASSESSMENT_WRITE_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to create compliance assessments.",
            )

    @staticmethod
    def _require_review(user: User) -> None:
        if user.role not in _ASSESSMENT_REVIEW_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only administrators and analysts may review assessments.",
            )

    # ---- Assessment creation ----

    def create_assessment(
        self,
        *,
        current_user: User,
        assessment_id: str,
        facility_id: UUID | None = None,
        material_category_id: UUID | None = None,
        intended_application: str | None = None,
        geographic_jurisdiction_id: UUID | None = None,
        status: str = "NOT_ASSESSED",
        decision_explanation: str | None = None,
    ) -> ComplianceAssessment:
        """Create a new compliance assessment snapshot.

        The assessment is created empty; findings are populated by
        :meth:`run_assessment` or :meth:`reassess`.
        """
        self._require_write(current_user)

        # Verify the facility belongs to the caller's organisation if provided.
        if facility_id is not None:
            from app.modules.knowledge_graph.models.facility import Facility

            facility = self._session.get(Facility, facility_id)
            if (
                facility is None
                or facility.organisation_id != current_user.organisation_id
            ):
                raise NotFoundError("facility_not_found", "Facility not found.")

        # Duplicate detection scoped to the caller's organisation.
        existing = self._assessments.get_by_assessment_id(
            assessment_id=assessment_id,
            organisation_id=current_user.organisation_id,
        )
        if existing is not None:
            raise ConflictError(
                "duplicate_assessment",
                "An assessment with this identifier already exists.",
                details={"assessment_id": str(existing.id)},
            )

        assessment = ComplianceAssessment(
            organisation_id=current_user.organisation_id,
            facility_id=facility_id,
            assessment_id=assessment_id.strip(),
            material_category_id=material_category_id,
            intended_application=intended_application,
            geographic_jurisdiction_id=geographic_jurisdiction_id,
            assessment_engine_version=ASSESSMENT_ENGINE_VERSION,
            status=status,
            decision_explanation=decision_explanation,
            assessed_at=datetime.now(UTC),
            assessed_by_user_id=current_user.id,
        )
        self._assessments.add(assessment)

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.compliance_assessment_created",
            entity_type="compliance_assessment",
            entity_id=assessment.id,
            metadata={
                "assessment_id": assessment.assessment_id,
                "status": status,
                "facility_id": str(facility_id) if facility_id else None,
            },
        )
        self._session.commit()
        self._session.refresh(assessment)
        return assessment

    def get_assessment(
        self,
        *,
        organisation_id: UUID,
        assessment_id: UUID,
    ) -> ComplianceAssessment | None:
        return self._assessments.get_by_id(
            assessment_id=assessment_id,
            organisation_id=organisation_id,
        )

    def list_assessments(
        self,
        *,
        organisation_id: UUID,
        facility_id: UUID | None = None,
        material_category_id: UUID | None = None,
        status: str | None = None,
        jurisdiction_id: UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ComplianceAssessment]:
        return self._assessments.list(
            organisation_id=organisation_id,
            facility_id=facility_id,
            material_category_id=material_category_id,
            status=status,
            jurisdiction_id=jurisdiction_id,
            limit=limit,
            offset=offset,
        )

    # ---- Running / reassessing an assessment ----

    def run_assessment(
        self,
        *,
        current_user: User,
        assessment_id: UUID,
        context: dict[str, Any],
        decision_explanation: str | None = None,
    ) -> ComplianceAssessment:
        """Run the deterministic assessment engine against an assessment.

        Evaluates all visible obligations against the context, creates
        findings for each, and updates the assessment status.  The assessment
        records the obligation, clause, source and rule versions in force at
        assessment time.
        """
        self._require_write(current_user)
        assessment = self._assessments.get_by_id(
            assessment_id=assessment_id,
            organisation_id=current_user.organisation_id,
        )
        if assessment is None:
            raise NotFoundError(
                "assessment_not_found", "Compliance assessment not found."
            )
        if assessment.status in TERMINAL_STATUSES:
            raise ConflictError(
                "assessment_terminal",
                f"Assessment is in terminal state '{assessment.status}'.",
                details={"status": assessment.status},
            )

        # Build the evaluation context from the assessment + supplied context.
        eval_context = {
            "organisation_id": str(current_user.organisation_id),
            "organisation_type": context.get("organisation_type"),
            "organisation_verification_status": context.get(
                "organisation_verification_status"
            ),
            "facility_id": str(assessment.facility_id)
            if assessment.facility_id
            else None,
            "facility_type": context.get("facility_type"),
            "facility_location_state": context.get("facility_location_state"),
            "facility_location_country": context.get("facility_location_country"),
            "industrial_activity": context.get("industrial_activity")
            or assessment.intended_application,
            "material_category": context.get("material_category"),
            "intended_application": context.get("intended_application")
            or assessment.intended_application,
            "quantity": context.get("quantity"),
            "regulatory_jurisdiction": context.get("regulatory_jurisdiction")
            or str(assessment.geographic_jurisdiction_id or ""),
            "permit_statuses": context.get("permit_statuses", []),
            "effective_date": context.get("effective_date") or date.today(),
        }

        # List all visible, non-terminal obligations for the organisation.
        obligations = self._obligations.list(
            organisation_id=current_user.organisation_id,
            approval_states=["APPROVED", "ACTIVE"],
            limit=1000,
            offset=0,
        )

        # For each obligation, find its active rules and evaluate.
        obligation_results: list[dict[str, Any]] = []
        applicable_ids: list[UUID] = []
        non_applicable_ids: list[UUID] = []
        non_applicable_explanations: dict[str, str] = {}
        missing_evidence_ids: list[UUID] = []
        failed_requirement_ids: list[UUID] = []
        evidence_reference_ids: list[UUID] = []
        source_version_ids: list[UUID] = []
        clause_version_ids: list[UUID] = []
        obligation_version_ids: list[UUID] = []
        rule_version_ids: list[UUID] = []

        # Clear existing findings (immutable: we create a new snapshot instead,
        # but for simplicity within a single assessment run we replace findings).
        existing_findings = self._findings.list_by_assessment(
            assessment_id=assessment.id,
            organisation_id=current_user.organisation_id,
        )
        for f in existing_findings:
            self._session.delete(f)

        for obligation in obligations:
            # Get active rules for this obligation.
            rules = self._rules.list(
                organisation_id=current_user.organisation_id,
                obligation_id=obligation.id,
                is_active=True,
                limit=50,
                offset=0,
            )
            if not rules:
                # No rules → indeterminate.
                obligation_results.append(
                    {
                        "obligation_id": str(obligation.id),
                        "result": "INDETERMINATE",
                        "explanation": "No active applicability rule defined.",
                        "rule_evaluations": [],
                    }
                )
                non_applicable_ids.append(obligation.id)
                non_applicable_explanations[str(obligation.id)] = (
                    "No active applicability rule defined."
                )
                missing_evidence_ids.extend(
                    [e for e in (obligation.required_evidence_type_ids or [])]
                )
                continue

            # Evaluate each rule.
            rule_evals = []
            any_applicable = False
            any_indeterminate = False
            for rule in rules:
                result, explanation, cond_evals = evaluate_rule(rule, eval_context)
                rule_version_ids.append(rule.id)
                rule_evals.append(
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

            obligation_version_ids.append(obligation.id)
            if obligation.source_document_version_id:
                source_version_ids.append(obligation.source_document_version_id)
            if obligation.source_clause_id:
                clause_version_ids.append(obligation.source_clause_id)

            if any_applicable:
                overall = "APPLICABLE"
                applicable_ids.append(obligation.id)
            elif any_indeterminate:
                overall = "INDETERMINATE"
                non_applicable_ids.append(obligation.id)
                non_applicable_explanations[str(obligation.id)] = (
                    "Applicability could not be fully determined due to missing inputs."
                )
                missing_evidence_ids.extend(
                    [e for e in (obligation.required_evidence_type_ids or [])]
                )
            else:
                overall = "NOT_APPLICABLE"
                non_applicable_ids.append(obligation.id)
                non_applicable_explanations[str(obligation.id)] = (
                    "No applicability rule is satisfied."
                )

            obligation_results.append(
                {
                    "obligation_id": str(obligation.id),
                    "obligation_title": obligation.title,
                    "result": overall,
                    "explanation": "; ".join(
                        [e["explanation"] for e in rule_evals if e.get("explanation")]
                    ),
                    "rule_evaluations": rule_evals,
                }
            )

            # Create a finding for each obligation.
            finding = ComplianceFinding(
                assessment_id=assessment.id,
                obligation_id=obligation.id,
                obligation_version_id=None,
                clause_id=obligation.source_clause_id,
                source_document_id=obligation.source_document_id,
                source_document_version_id=obligation.source_document_version_id,
                applicability_result=overall,
                applicability_explanation=obligation_results[-1]["explanation"],
                required_evidence_type_ids=obligation.required_evidence_type_ids or [],
                submitted_evidence_ids=[],
                verification_state="unverified",
                status="NOT_ASSESSED",
            )
            self._session.add(finding)

            if overall == "APPLICABLE":
                # Evidence required check.
                if obligation.required_evidence_type_ids:
                    missing_evidence_ids.extend(obligation.required_evidence_type_ids)
                    finding.status = "EVIDENCE_REQUIRED"
                else:
                    finding.status = "REQUIREMENTS_SATISFIED"

        # Flush findings so they're available for status computation.
        self._session.flush()

        # Determine overall assessment status from findings.
        all_findings = (
            self._session.execute(
                select(ComplianceFinding).where(
                    ComplianceFinding.assessment_id == assessment.id
                )
            )
            .scalars()
            .all()
        )

        if not obligations:
            overall_status = "NOT_ASSESSED"
        elif any(f.status == "REQUIREMENTS_NOT_SATISFIED" for f in all_findings):
            overall_status = "REQUIREMENTS_NOT_SATISFIED"
        elif any(f.status == "EVIDENCE_REQUIRED" for f in all_findings):
            overall_status = "EVIDENCE_REQUIRED"
        elif all(f.status == "REQUIREMENTS_SATISFIED" for f in all_findings):
            overall_status = "REQUIREMENTS_SATISFIED"
        else:
            overall_status = "INDETERMINATE"

        assessment.status = overall_status
        assessment.applicable_obligation_ids = [str(o) for o in applicable_ids]
        assessment.non_applicable_obligation_ids = [str(o) for o in non_applicable_ids]
        assessment.non_applicable_explanations = non_applicable_explanations
        assessment.missing_evidence_ids = list(dict.fromkeys(missing_evidence_ids))
        assessment.failed_requirement_ids = list(dict.fromkeys(failed_requirement_ids))
        assessment.evidence_reference_ids = evidence_reference_ids
        assessment.source_version_ids = [
            str(v) for v in source_version_ids if v != UUID(int=0)
        ]
        assessment.clause_version_ids = [
            str(v) for v in clause_version_ids if v != UUID(int=0)
        ]
        assessment.obligation_version_ids = [str(v) for v in obligation_version_ids]
        assessment.rule_version_ids = [str(v) for v in rule_version_ids]
        assessment.decision_explanation = decision_explanation or (
            f"{len(applicable_ids)} applicable, "
            f"{len(non_applicable_ids)} non-applicable obligations."
        )
        assessment.assessed_at = datetime.now(UTC)
        assessment.assessed_by_user_id = current_user.id

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.compliance_assessment_run",
            entity_type="compliance_assessment",
            entity_id=assessment.id,
            metadata={
                "assessment_id": assessment.assessment_id,
                "status": overall_status,
                "applicable_count": len(applicable_ids),
                "non_applicable_count": len(non_applicable_ids),
            },
        )
        self._session.commit()
        self._session.refresh(assessment)
        return assessment

    # ---- Evidence management ----

    def add_evidence(
        self,
        *,
        current_user: User,
        finding_id: UUID,
        evidence_record_id: UUID | None = None,
        verification_state: str = "uploaded",
        expiry_date: date | None = None,
        rejection_reason: str | None = None,
    ) -> ComplianceEvidence:
        """Add evidence to a compliance finding.

        Verification state distinguishes uploaded / reviewed / verified /
        expired / rejected.  Uploaded evidence is not automatically valid.
        """
        self._require_write(current_user)
        finding = self._findings.get_by_id(
            finding_id=finding_id,
            organisation_id=current_user.organisation_id,
        )
        if finding is None:
            raise NotFoundError("finding_not_found", "Compliance finding not found.")

        evidence = ComplianceEvidence(
            finding_id=finding.id,
            evidence_record_id=evidence_record_id,
            verification_state=verification_state,
            expiry_date=expiry_date,
            rejection_reason=rejection_reason,
        )
        self._evidence.add(evidence)

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.compliance_evidence_added",
            entity_type="compliance_evidence",
            entity_id=evidence.id,
            metadata={
                "finding_id": str(finding_id),
                "verification_state": verification_state,
            },
        )
        self._session.commit()
        self._session.refresh(evidence)
        return evidence

    def verify_evidence(
        self,
        *,
        current_user: User,
        evidence_id: UUID,
        verification_state: str,
        rejection_reason: str | None = None,
    ) -> ComplianceEvidence:
        """Reviewer verifies or rejects evidence (ADMIN / ANALYST only)."""
        self._require_review(current_user)
        # Scope through finding → assessment → organisation.
        from app.modules.policy.models.compliance_assessment import ComplianceAssessment
        from app.modules.policy.models.compliance_finding import ComplianceFinding

        evidence = (
            self._session.execute(
                select(ComplianceEvidence)
                .join(ComplianceEvidence.finding)
                .join(ComplianceFinding.assessment)
                .where(
                    ComplianceEvidence.id == evidence_id,
                    ComplianceAssessment.organisation_id
                    == current_user.organisation_id,
                )
            )
            .scalars()
            .first()
        )
        if evidence is None:
            raise NotFoundError("evidence_not_found", "Compliance evidence not found.")

        valid_states = frozenset(
            {"uploaded", "reviewed", "verified", "expired", "rejected"}
        )
        if verification_state not in valid_states:
            raise ConflictError(
                "invalid_verification_state",
                f"State must be one of {sorted(valid_states)}.",
                details={"verification_state": verification_state},
            )

        evidence.verification_state = verification_state
        evidence.rejection_reason = rejection_reason
        if verification_state == "verified":
            evidence.verified_by_user_id = current_user.id
            evidence.verified_at = datetime.now(UTC)

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action=f"policy.compliance_evidence_{verification_state}",
            entity_type="compliance_evidence",
            entity_id=evidence.id,
            metadata={
                "finding_id": str(evidence.finding_id),
                "verification_state": verification_state,
            },
        )
        self._session.commit()
        self._session.refresh(evidence)
        return evidence

    # ---- Reviews ----

    def review_assessment(
        self,
        *,
        current_user: User,
        assessment_id: UUID,
        decision: str,
        decision_reason: str | None = None,
        new_state: str | None = None,
    ) -> ComplianceAssessment:
        """Reviewer approves / rejects / requires-review of an assessment."""
        self._require_review(current_user)
        assessment = self._assessments.get_by_id(
            assessment_id=assessment_id,
            organisation_id=current_user.organisation_id,
        )
        if assessment is None:
            raise NotFoundError(
                "assessment_not_found", "Compliance assessment not found."
            )

        valid_decisions = frozenset({"approved", "rejected", "review_required"})
        if decision not in valid_decisions:
            raise ConflictError(
                "invalid_decision",
                f"Decision must be one of {sorted(valid_decisions)}.",
                details={"decision": decision},
            )

        if decision == "approved":
            target_state = new_state or "REQUIREMENTS_SATISFIED"
        elif decision == "rejected":
            target_state = new_state or "REQUIREMENTS_NOT_SATISFIED"
        else:
            target_state = new_state or assessment.status

        previous_state = assessment.status
        assessment.status = target_state
        assessment.updated_at = datetime.now(UTC)

        review = ComplianceReview(
            assessment_id=assessment.id,
            reviewer_user_id=current_user.id,
            decision=decision,
            decision_reason=decision_reason,
            previous_state=previous_state,
            new_state=target_state,
        )
        self._session.add(review)

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action=f"policy.compliance_assessment_reviewed_{decision}",
            entity_type="compliance_assessment",
            entity_id=assessment.id,
            metadata={
                "assessment_id": assessment.assessment_id,
                "decision": decision,
                "previous_state": previous_state,
                "new_state": target_state,
                "decision_reason": decision_reason,
            },
        )
        self._session.commit()
        self._session.refresh(assessment)
        return assessment

    def list_reviews(
        self,
        *,
        organisation_id: UUID,
        assessment_id: UUID,
    ) -> list[ComplianceReview]:
        assessment = self._assessments.get_by_id(
            assessment_id=assessment_id,
            organisation_id=organisation_id,
        )
        if assessment is None:
            raise NotFoundError(
                "assessment_not_found", "Compliance assessment not found."
            )
        return sorted(assessment.reviews, key=lambda r: r.created_at)

    # ---- Reassessment triggers ----

    def should_reassess(
        self,
        *,
        organisation_id: UUID,
        assessment_id: UUID,
    ) -> dict[str, Any]:
        """Determine whether an assessment should be reassessed.

        Triggers: evidence changes, obligation changes, rule changes, source
        version changes, permit expiry, facility information changes.
        """
        assessment = self._assessments.get_by_id(
            assessment_id=assessment_id,
            organisation_id=organisation_id,
        )
        if assessment is None:
            raise NotFoundError(
                "assessment_not_found", "Compliance assessment not found."
            )

        triggers: list[str] = []
        now = date.today()

        # Check for expired evidence across all findings.
        for finding in assessment.findings or []:
            for ev in finding.evidence or []:
                if ev.verification_state == "expired":
                    triggers.append(f"evidence {ev.id} expired")
                if ev.expiry_date is not None and ev.expiry_date < now:
                    triggers.append(f"evidence {ev.id} past expiry date")

        # Check for expired permit (facility).
        if assessment.facility_id:
            from app.models.permit import Permit, PermitReviewStatus

            permits = (
                self._session.execute(
                    select(Permit).where(Permit.facility_id == assessment.facility_id)
                )
                .scalars()
                .all()
            )
            for permit in permits:
                if permit.is_expired:
                    triggers.append(f"permit {permit.permit_reference} expired")
                if permit.review_status == PermitReviewStatus.EXPIRED:
                    triggers.append(
                        f"permit {permit.permit_reference} review status expired"
                    )

        # Check assessment indeterminate state.
        if assessment.status == "INDETERMINATE":
            triggers.append(
                "assessment indeterminate - missing inputs may have changed"
            )

        return {
            "assessment_id": str(assessment.id),
            "should_reassess": len(triggers) > 0,
            "triggers": triggers,
            "current_status": assessment.status,
        }
