"""Module B: Reuse the existing suitability engine for match candidates.

This module does NOT implement an independent suitability algorithm. It calls
``SuitabilityService.assess_for_match`` and
``SuitabilityService.evaluate_demand_properties`` — both built on the exact
private helpers used by ``SuitabilityService.evaluate_assessment`` — then
adds provenance, standards/edition governance inspection and evidence-access
verification required by the exchange context.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.evidence_access_grant import EvidenceAccessGrant
from app.models.industrial_application import IndustrialApplication
from app.models.listing import DemandListing, SupplyListing
from app.models.standard import StandardClause, StandardEdition
from app.modules.ingestion.models import EvidenceRecord, IndustrialDocument
from app.modules.material_intelligence.services.suitability_service import (
    OUTCOME_EVIDENCE_MISSING,
    OUTCOME_NOT_SATISFIED,
    OUTCOME_REQUIRES_TECHNICAL_REVIEW,
    OUTCOME_SATISFIED,
    SuitabilityEvaluation,
    SuitabilityService,
)
from app.repositories.evidence_access_grant_repository import (
    EvidenceAccessGrantRepository,
)

ACTIVE_EDITION_STATUSES = {"VERIFIED", "PUBLISHED"}
VERIFIED_STATUS_VALUES = {"verified", "VERIFIED"}


@dataclass
class SuitabilityOutcome:
    status: str  # ELIGIBLE | INELIGIBLE | REVIEW_REQUIRED
    assessment_version: str
    assessed_at: Any
    assessment_id: UUID | None
    existing_assessment_status: str | None
    existing_assessment_outcome: str | None
    application_id: UUID | None
    application_name: str | None
    overall_outcome: str | None
    overall_score: float | None
    requirement_assessments: list[dict[str, Any]] = field(default_factory=list)
    demand_property_assessments: list[dict[str, Any]] = field(default_factory=list)
    standards_inspection: list[dict[str, Any]] = field(default_factory=list)
    evidence_inspector: list[dict[str, Any]] = field(default_factory=list)
    positive_reasons: list[str] = field(default_factory=list)
    negative_reasons: list[str] = field(default_factory=list)
    missing_information: list[str] = field(default_factory=list)
    hard_fail: bool = False

    @property
    def is_eligible(self) -> bool:
        return self.status == "ELIGIBLE"


def _inspect_standard_edition(
    session: Session,
    *,
    clause_id: UUID,
    today: date,
) -> dict[str, Any]:
    clause = session.get(StandardClause, clause_id)
    if clause is None:
        return {
            "clause_id": str(clause_id),
            "status": "REVIEW",
            "reason": "Referenced standard clause could not be found.",
        }
    edition = session.get(StandardEdition, clause.edition_id)
    standard = edition.standard if edition is not None else None
    issues: list[str] = []
    if edition is None or standard is None:
        issues.append("Standard edition metadata is missing.")
    else:
        if edition.status not in ACTIVE_EDITION_STATUSES:
            issues.append(f"Edition status is {edition.status}, not active.")
        if edition.effective_date is not None and edition.effective_date > today:
            issues.append(
                f"Edition effective date {edition.effective_date} is in the future."
            )
        if edition.withdrawal_date is not None and edition.withdrawal_date <= today:
            issues.append(f"Edition was withdrawn on {edition.withdrawal_date}.")
        if standard.verification_status not in VERIFIED_STATUS_VALUES:
            issues.append(
                f"Standard verification status is {standard.verification_status}."
            )
    if clause.verification_status not in VERIFIED_STATUS_VALUES:
        issues.append(f"Clause verification status is {clause.verification_status}.")
    return {
        "clause_id": str(clause_id),
        "clause_number": clause.clause_number,
        "standard_id": str(standard.id) if standard else None,
        "standard_code": standard.standard_id if standard else None,
        "edition_id": str(edition.id) if edition else None,
        "edition": edition.edition if edition else None,
        "edition_status": edition.status if edition else None,
        "effective_date": edition.effective_date.isoformat()
        if edition and edition.effective_date
        else None,
        "withdrawal_date": edition.withdrawal_date.isoformat()
        if edition and edition.withdrawal_date
        else None,
        "status": "PASS" if not issues else "REVIEW",
        "reason": "Governing standard edition and clause are active and verified."
        if not issues
        else "; ".join(issues),
    }


def _evidence_access(
    session: Session,
    *,
    evidence_record_id: UUID,
    buyer_organisation_id: UUID,
) -> tuple[bool, str, dict[str, Any]]:
    """Check that an evidence record exists, is active and is accessible."""
    record = session.get(EvidenceRecord, evidence_record_id)
    if record is None:
        return False, "INVALID", {"evidence_record_id": str(evidence_record_id)}
    base = {
        "evidence_record_id": str(record.id),
        "document_id": str(record.document_id),
        "evidence_type": record.evidence_type.value
        if hasattr(record.evidence_type, "value")
        else str(record.evidence_type),
        "page_number": record.page_number,
        "section_heading": record.section_heading,
        "extraction_confidence": record.extraction_confidence,
        "source_text": record.source_text,
    }
    document = session.get(IndustrialDocument, record.document_id)
    if document is None or document.status != "ACTIVE":
        return False, "INVALID", base
    if document.organisation_id == buyer_organisation_id:
        return True, "OWNED", base
    grants = EvidenceAccessGrantRepository(session).list_active_for_document(
        record.document_id
    )
    active = next(
        (g for g in grants if g.grantee_organisation_id == buyer_organisation_id),
        None,
    )
    if active is None:
        return False, "INACCESSIBLE", base
    base["grant_id"] = str(active.id)
    return True, "GRANTED", base


def _check_listing_supporting_evidence(
    session: Session,
    *,
    supply: SupplyListing,
    buyer_organisation_id: UUID,
    outcome: SuitabilityOutcome,
) -> None:
    supporting = supply.supporting_evidence or {}
    grant_ids = supporting.get("evidence_access_grant_ids") or []
    if not grant_ids:
        outcome.missing_information.append(
            "Supply listing has no supporting evidence access grants for buyer due diligence."
        )
        return
    inaccessible: list[str] = []
    for raw_id in grant_ids:
        try:
            grant_id = UUID(str(raw_id))
        except ValueError:
            inaccessible.append(str(raw_id))
            continue
        grant = session.get(EvidenceAccessGrant, grant_id)
        if grant is None or grant.revoked_at is not None or grant.expires_at is None:
            inaccessible.append(str(raw_id))
            continue
        from datetime import UTC, datetime

        if grant.expires_at <= datetime.now(UTC):
            inaccessible.append(str(raw_id))
            continue
        if grant.grantee_organisation_id != buyer_organisation_id:
            inaccessible.append(str(raw_id))
            continue
        document = session.get(IndustrialDocument, grant.document_id)
        if document is None or document.status != "ACTIVE":
            inaccessible.append(str(raw_id))
            continue
        outcome.evidence_inspector.append(
            {
                "source": "SUPPLY_LISTING_SUPPORTING_EVIDENCE",
                "grant_id": str(grant.id),
                "document_id": str(grant.document_id),
                "access_status": "GRANTED",
                "expires_at": grant.expires_at.isoformat(),
            }
        )
    if inaccessible:
        outcome.negative_reasons.append(
            f"{len(inaccessible)} supporting evidence grant(s) are invalid, expired, "
            "revoked or not granted to the requesting organisation."
        )
        outcome.status = "INELIGIBLE"
        outcome.hard_fail = True
    else:
        outcome.positive_reasons.append(
            f"All {len(grant_ids)} supporting evidence grant(s) are active and "
            "granted to the requesting organisation."
        )


def evaluate_candidate_suitability(
    session: Session,
    *,
    supply: SupplyListing,
    demand: DemandListing,
    buyer_organisation_id: UUID,
    today: date | None = None,
) -> SuitabilityOutcome:
    """Evaluate technical suitability of one supply/demand candidate."""
    current_date = today or date.today()
    suitability_service = SuitabilityService(session)
    application: IndustrialApplication | None = (
        session.get(IndustrialApplication, demand.intended_application_id)
        if demand.intended_application_id is not None
        else None
    )
    empty_version = "no-application"
    if application is None:
        return SuitabilityOutcome(
            status="REVIEW_REQUIRED",
            assessment_version=empty_version,
            assessed_at=None,
            assessment_id=None,
            existing_assessment_status=None,
            existing_assessment_outcome=None,
            application_id=None,
            application_name=None,
            overall_outcome=None,
            overall_score=None,
            missing_information=[
                (
                    "Demand listing has no intended application; mandatory technical "
                    "requirements cannot be verified automatically."
                )
            ],
        )

    evaluation: SuitabilityEvaluation = suitability_service.assess_for_match(
        material_profile_id=supply.material_profile_id,
        application_id=application.id,
        existing_assessment_id=supply.suitability_assessment_id,
    )
    outcome = SuitabilityOutcome(
        status="ELIGIBLE",
        assessment_version=evaluation.fingerprint,
        assessed_at=evaluation.assessed_at,
        assessment_id=evaluation.existing_assessment_id,
        existing_assessment_status=evaluation.existing_assessment_status,
        existing_assessment_outcome=evaluation.existing_assessment_outcome,
        application_id=application.id,
        application_name=application.preferred_name or application.application_code,
        overall_outcome=str(evaluation.overall["outcome"]),
        overall_score=float(evaluation.overall["score"]),
    )
    requirement_by_id = {r.id: r for r in evaluation.requirements}

    # Inspect every requirement evaluation produced by the shared engine.
    for ra in evaluation.requirement_assessments:
        requirement = requirement_by_id.get(ra.requirement_id)
        mandatory = bool(requirement.is_mandatory) if requirement else False
        clause_id = requirement.standard_clause_id if requirement else None
        item = {
            "requirement_id": str(ra.requirement_id),
            "requirement_code": requirement.requirement_code if requirement else None,
            "preferred_name": requirement.preferred_name if requirement else None,
            "is_mandatory": mandatory,
            "outcome": ra.outcome,
            "comparability_grade": ra.comparability_grade,
            "observation_id": str(ra.observation_id) if ra.observation_id else None,
            "evidence_record_id": (
                str(ra.evidence_record_id) if ra.evidence_record_id else None
            ),
            "measured_value": ra.measured_value,
            "measured_unit": ra.measured_unit,
            "rationale": ra.rationale,
            "uncertainty_notes": ra.uncertainty_notes,
            "further_testing_required": ra.further_testing_required,
        }
        outcome.requirement_assessments.append(item)

        if mandatory and ra.outcome == OUTCOME_NOT_SATISFIED:
            outcome.status = "INELIGIBLE"
            outcome.hard_fail = True
            outcome.negative_reasons.append(
                f"Mandatory requirement '{requirement.preferred_name}' is not satisfied."
            )
        elif mandatory and ra.outcome in {
            OUTCOME_EVIDENCE_MISSING,
            OUTCOME_REQUIRES_TECHNICAL_REVIEW,
        }:
            if outcome.status != "INELIGIBLE":
                outcome.status = "REVIEW_REQUIRED"
            outcome.missing_information.append(
                f"Mandatory requirement '{requirement.preferred_name}' has outcome "
                f"{ra.outcome} and requires evidence or technical review."
            )
        elif ra.outcome == OUTCOME_SATISFIED:
            outcome.positive_reasons.append(
                f"Requirement '{requirement.preferred_name if requirement else ra.requirement_id}' is satisfied."
            )

        if clause_id is not None and mandatory:
            inspection = _inspect_standard_edition(
                session, clause_id=clause_id, today=current_date
            )
            inspection["requirement_id"] = str(ra.requirement_id)
            outcome.standards_inspection.append(inspection)
            if inspection["status"] != "PASS":
                if outcome.status != "INELIGIBLE":
                    outcome.status = "REVIEW_REQUIRED"
                outcome.missing_information.append(
                    f"Mandatory requirement '{requirement.preferred_name}' standard "
                    f"provenance requires review: {inspection['reason']}"
                )

        if ra.evidence_record_id is not None and mandatory:
            accessible, access_status, evidence_payload = _evidence_access(
                session,
                evidence_record_id=ra.evidence_record_id,
                buyer_organisation_id=buyer_organisation_id,
            )
            outcome.evidence_inspector.append(
                {
                    "source": "MANDATORY_REQUIREMENT_OBSERVATION",
                    "requirement_id": str(ra.requirement_id),
                    "observation_id": str(ra.observation_id)
                    if ra.observation_id
                    else None,
                    "access_status": access_status,
                    **evidence_payload,
                }
            )
            if not accessible:
                outcome.status = "INELIGIBLE"
                outcome.hard_fail = True
                outcome.negative_reasons.append(
                    f"Mandatory evidence for requirement '{requirement.preferred_name}' "
                    f"is {access_status.lower()} or invalid."
                )

    outcome.evidence_inspector.extend(
        {
            "source": "VERIFIED_OBSERVATION",
            "access_status": "ASSESSMENT_PROVENANCE",
            "property_name": obs.property_name,
            "observation_id": str(obs.id),
            "evidence_record_id": str(obs.evidence_record_id)
            if obs.evidence_record_id
            else None,
            "observation_status": obs.observation_status,
            "source_type": obs.source_type,
        }
        for obs in evaluation.observations
    )

    if evaluation.overall["outcome"] == OUTCOME_NOT_SATISFIED:
        outcome.status = "INELIGIBLE"
        outcome.hard_fail = True
        outcome.negative_reasons.append(
            "Overall technical suitability outcome is NOT_SATISFIED."
        )
    elif evaluation.overall["outcome"] in {
        OUTCOME_EVIDENCE_MISSING,
        OUTCOME_REQUIRES_TECHNICAL_REVIEW,
    }:
        if outcome.status != "INELIGIBLE":
            outcome.status = "REVIEW_REQUIRED"
        outcome.missing_information.append(
            f"Overall suitability assessment is {evaluation.overall['outcome']}."
        )

    # Demand-specific mandatory property specifications (shared engine helpers).
    if demand.required_material_properties:
        demand_results = suitability_service.evaluate_demand_properties(
            material_profile_id=supply.material_profile_id,
            required_properties=demand.required_material_properties,
        )
        outcome.demand_property_assessments = demand_results
        for result in demand_results:
            prop = result["property"] or f"index {result['index']}"
            if result["is_mandatory"] and result["outcome"] == OUTCOME_NOT_SATISFIED:
                outcome.status = "INELIGIBLE"
                outcome.hard_fail = True
                outcome.negative_reasons.append(
                    f"Mandatory buyer property requirement '{prop}' is not satisfied."
                )
            elif result["is_mandatory"] and result["outcome"] in {
                OUTCOME_EVIDENCE_MISSING,
                OUTCOME_REQUIRES_TECHNICAL_REVIEW,
            }:
                if outcome.status != "INELIGIBLE":
                    outcome.status = "REVIEW_REQUIRED"
                outcome.missing_information.append(
                    f"Mandatory buyer property requirement '{prop}' has outcome "
                    f"{result['outcome']}."
                )
            elif result["outcome"] == OUTCOME_SATISFIED:
                outcome.positive_reasons.append(
                    f"Buyer property requirement '{prop}' is satisfied."
                )

            if result["evidence_record_id"] and result["is_mandatory"]:
                accessible, access_status, evidence_payload = _evidence_access(
                    session,
                    evidence_record_id=UUID(result["evidence_record_id"]),
                    buyer_organisation_id=buyer_organisation_id,
                )
                outcome.evidence_inspector.append(
                    {
                        "source": "BUYER_PROPERTY_REQUIREMENT",
                        "property": prop,
                        "access_status": access_status,
                        **evidence_payload,
                    }
                )
                if not accessible:
                    outcome.status = "INELIGIBLE"
                    outcome.hard_fail = True
                    outcome.negative_reasons.append(
                        f"Mandatory evidence for buyer property '{prop}' is "
                        f"{access_status.lower()} or invalid."
                    )

    _check_listing_supporting_evidence(
        session,
        supply=supply,
        buyer_organisation_id=buyer_organisation_id,
        outcome=outcome,
    )
    return outcome


def build_suitability_summary(outcome: SuitabilityOutcome) -> dict[str, Any]:
    """Serialise the suitability result and its full assessment provenance."""
    return {
        "engine": "SuitabilityService.assess_for_match (shared suitability engine)",
        "application_id": str(outcome.application_id)
        if outcome.application_id
        else None,
        "application_name": outcome.application_name,
        "assessment_id": str(outcome.assessment_id) if outcome.assessment_id else None,
        "assessment_version": outcome.assessment_version,
        "assessed_at": outcome.assessed_at.isoformat() if outcome.assessed_at else None,
        "existing_assessment_status": outcome.existing_assessment_status,
        "existing_assessment_outcome": outcome.existing_assessment_outcome,
        "overall_outcome": outcome.overall_outcome,
        "overall_score": outcome.overall_score,
        "requirements": outcome.requirement_assessments,
        "demand_property_requirements": outcome.demand_property_assessments,
        "standards_inspection": outcome.standards_inspection,
    }
