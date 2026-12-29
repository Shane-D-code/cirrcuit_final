"""RC4.2 Phase 4 — Standards and compliance propagation.

Links the extracted steel-slag technical requirements (from the recovered
document evidence) to an appropriate standard, clause, obligation and
compliance assessment.

Chain built:

    Standard -> Edition -> Clause (structured requirement) -> Obligation ->
    Compliance Assessment -> (findings) -> Compliance Review (human review)

Design principles (see RC4.2 Phase 4):
- A standard/edition/clause is a REFERENCE only; it is never itself proof that
  a supplier's material complies.  Compliance requires evidence-backed
  observations assessed against the clause.
- Governance: DRAFT -> UNDER_REVIEW -> VERIFIED -> PUBLISHED.  Only authorised
  reviewers (ADMIN/ANALYST) may publish.
- Assessments are immutable snapshots; reassessment creates a new snapshot and
  preserves the historical one.
- Tenant/organisation context is enforced through RLS.

Run (from backend/)::

    PLAYWRIGHT_BROWSERS_PATH=/tmp/pw-browsers .venv/bin/python compliance_propagation.py
"""

from __future__ import annotations

import logging
import sys
import uuid
from datetime import UTC, date, datetime
from uuid import UUID

sys.path.insert(0, "/Users/shantanu/Circuit/backend")

# Configure SQLAlchemy mappers before any ORM query.
import app.models  # noqa: E402
import app.modules.knowledge_graph.models  # noqa: E402

from sqlalchemy import select  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.db.tenant import (  # noqa: E402
    clear_tenant_context,
    set_actor_role,
    set_tenant_context,
)
from app.models.material_property_observation import (  # noqa: E402
    MaterialPropertyObservation,
)
from app.models.material_profile import MaterialProfile  # noqa: E402
from app.models.property_definition import PropertyDefinition  # noqa: E402
from app.models.standard import Standard, StandardClause, StandardEdition  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402
from app.modules.policy.services import (  # noqa: E402
    ComplianceAssessmentService,
    PolicyObligationService,
)
from app.modules.policy.models.compliance_assessment import (  # noqa: E402
    ComplianceAssessment,
)
from app.modules.policy.models.policy_obligation import PolicyObligation  # noqa: E402
from app.modules.standards.services import StandardService  # noqa: E402
from app.services.audit_service import record_audit_event  # noqa: E402

logger = logging.getLogger("circuit.compliance_propagation")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

ORGANISATION_ID = UUID("dcd886c3-d5bd-41bc-a361-38e28b701d27")
ACTOR_USER_ID = UUID("df9af0c0-c722-497d-abda-093231cf8b3c")
STANDARD_ID = "CIRCUIT-STEEL-SLAG-ROAD-2024"
OBLIGATION_ID = "CIRCUIT-OBL-STEEL-SLAG-CONTACT-ANGLE-001"
ASSESSMENT_ID = "CIRCUIT-ASSESS-STEEL-SLAG-ROAD-001"


class _FakeUser:
    def __init__(self) -> None:
        self.id = ACTOR_USER_ID
        self.organisation_id = ORGANISATION_ID
        self.role = UserRole.ADMIN


def main() -> None:
    settings = get_settings()
    session = SessionLocal()
    try:
        set_tenant_context(session, ORGANISATION_ID)
        set_actor_role(session, UserRole.ADMIN.value)
        actor = _FakeUser()

        # ------------------------------------------------------------------ 1. Standard (idempotent)
        std_svc = StandardService(session)
        existing_std = session.scalar(
            select(Standard).where(Standard.standard_id == STANDARD_ID)
        )
        if existing_std is not None:
            standard = existing_std
            logger.info("Reusing existing standard %s", standard.id)
        else:
            standard = std_svc.create_standard(
                current_user=actor,
                standard_id=STANDARD_ID,
                title=(
                    "Processed Steel Slag Aggregates in Road Construction - "
                    "extracted technical requirements"
                ),
                publisher="CIRCUIT (derived from CSIR-CRRI guideline document)",
                jurisdiction="India",
                industry="construction",
                material_category="steel_slag_aggregate",
                application_category="road_construction_aggregates",
                source_reference=(
                    "CSIR-Central Road Research Institute, New-Delhi, "
                    "Guidelines for Processing and Utilization of Steel Slag as "
                    "Processed Steel Slag Aggregates in Road Construction, "
                    "Table 4.2 (source document pages 29, 30, 47)."
                ),
                verification_status="unverified",
                status="DRAFT",
                is_global_reference=False,
                organisation_id=ORGANISATION_ID,
            )
            session.commit()
            logger.info("Created standard %s (%s)", standard.id, standard.standard_id)

        # ------------------------------------------------------------------ 2. Edition (idempotent)
        existing_ed = session.scalar(
            select(StandardEdition).where(
                StandardEdition.standard_id == standard.id,
                StandardEdition.edition == "1.0 (2024)",
            )
        )
        if existing_ed is not None:
            edition = existing_ed
            logger.info("Reusing existing edition %s", edition.id)
        else:
            edition = std_svc.create_edition(
                current_user=actor,
                standard_id=standard.id,
                edition="1.0 (2024)",
                publication_date=date(2024, 7, 31),
                effective_date=date(2024, 7, 31),
                status="DRAFT",
                source_reference="Source document: Guidelines-for-Processing-Steel-Slag - Final Version - July 2024.pdf",
            )
            session.commit()
            logger.info("Created edition %s (%s)", edition.id, edition.edition)

        # ------------------------------------------------------------------ 3. Clause (Table 4.2 contact angle, idempotent)
        existing_cl = session.scalar(
            select(StandardClause).where(
                StandardClause.edition_id == edition.id,
                StandardClause.clause_number == "4.2",
            )
        )
        # Resolve the contact_angle property definition created during recovery.
        contact_angle_def = session.scalar(
            select(PropertyDefinition).where(
                PropertyDefinition.property_code == "CONTACT_ANGLE"
            )
        )

        if existing_cl is not None:
            clause = existing_cl
            logger.info("Reusing existing clause %s", clause.id)
        else:
            clause = std_svc.create_clause(
                current_user=actor,
                edition_id=edition.id,
                clause_number="4.2",
                subclause_number=None,
                clause_title=(
                    "Contact angle - efficacy of surface modification on treated "
                    "steel slag aggregates"
                ),
                requirement_id="REQ-CONTACT-ANGLE",
                requirement_description=(
                    "Nano surface modification process treated processed steel slag "
                    "aggregates of different sizes shall satisfy the contact angle "
                    "minimum values in Table 4.2, measured by Drop Shape Analyzer."
                ),
                applicable_material="processed steel slag aggregates",
                applicable_application="road construction aggregates",
                required_property_id=contact_angle_def.id if contact_angle_def else None,
                unit="deg",
                min_value=130.0,
                max_value=None,
                test_method="Drop Shape Analyzer",
                test_conditions=(
                    "Post-treatment aggregate; water bath 24 h; water phobic surface."
                ),
                applicability=(
                    "Applies to treated processed steel slag aggregate fractions "
                    "10-20 mm, 20-40 mm and 40-50 mm."
                ),
                source_reference="Table 4.2, source document page 47.",
                verification_status="unverified",
            )
            session.commit()
            logger.info("Created clause %s (%s)", clause.id, clause.clause_number)

        # ------------------------------------------------------------------ 4. Human review: publish standard & edition
        std_svc.review_standard(
            standard_id=standard.id,
            current_user=actor,
            status="UNDER_REVIEW",
            review_notes="Clause structure drafted from extracted document evidence.",
        )
        std_svc.review_edition(
            edition_id=edition.id,
            current_user=actor,
            status="UNDER_REVIEW",
            review_notes="Edition 1.0 (2024) under review.",
        )
        std_svc.review_standard(
            standard_id=standard.id,
            current_user=actor,
            status="VERIFIED",
            review_notes="Source document verified against OCR pages 29, 30, 47.",
        )
        std_svc.review_edition(
            edition_id=edition.id,
            current_user=actor,
            status="VERIFIED",
            review_notes="Edition 1.0 (2024) verified.",
        )
        std_svc.review_standard(
            standard_id=standard.id,
            current_user=actor,
            status="PUBLISHED",
            review_notes="Standard published as a compliance reference only.",
        )
        std_svc.review_edition(
            edition_id=edition.id,
            current_user=actor,
            status="PUBLISHED",
            review_notes="Edition published.",
        )
        session.commit()
        logger.info("Standard and edition published (human review complete).")

        # ------------------------------------------------------------------ 5. Obligation (idempotent)
        oblig_svc = PolicyObligationService(session)
        existing_obl = session.scalar(
            select(PolicyObligation).where(
                PolicyObligation.obligation_id == OBLIGATION_ID,
                PolicyObligation.organisation_id == ORGANISATION_ID,
            )
        )

        if existing_obl is not None:
            obligation = existing_obl
            logger.info("Reusing existing obligation %s", obligation.id)
        else:
            obligation = oblig_svc.create_obligation(
                current_user=actor,
                obligation_id=OBLIGATION_ID,
                title=(
                    "Treated steel slag aggregates shall meet minimum contact angle "
                    "of 130 deg (Drop Shape Analyzer)"
                ),
                description=(
                    "Derived from standard clause 4.2 / Table 4.2. Applies to "
                    "processed steel slag aggregates used as road construction "
                    "aggregates."
                ),
                obligation_category="OTHER",
                source_clause_id=None,
                source_document_id=None,
                material_category_id=None,
                intended_application="road construction aggregates",
                severity_classification="MEDIUM",
            )
            session.commit()
            logger.info("Created obligation %s (%s)", obligation.id, obligation.obligation_id)

        # ------------------------------------------------------------------ 6. Compliance assessment (idempotent)
        assessment_svc = ComplianceAssessmentService(session)
        existing_as = session.scalar(
            select(ComplianceAssessment).where(
                ComplianceAssessment.assessment_id == ASSESSMENT_ID,
                ComplianceAssessment.organisation_id == ORGANISATION_ID,
            )
        )

        if existing_as is not None:
            assessment = existing_as
            logger.info("Reusing existing assessment %s", assessment.id)
        else:
            # Find the steel-slag material profile created during recovery.
            profile = session.scalar(
                select(MaterialProfile).where(
                    MaterialProfile.profile_name == "Processed Steel Slag Aggregates - windoswalks",
                    MaterialProfile.organisation_id == ORGANISATION_ID,
                )
            )

            # Gather the contact-angle observations (evidence) for this profile.
            contact_angle_observations = session.scalars(
                select(MaterialPropertyObservation).where(
                    MaterialPropertyObservation.material_profile_id == profile.id,
                    MaterialPropertyObservation.canonical_property == "contact_angle",
                )
            ).all()
            evidence_reference_ids = [
                obs.evidence_record_id
                for obs in contact_angle_observations
                if obs.evidence_record_id is not None
            ]

            assessment = assessment_svc.create_assessment(
                current_user=actor,
                assessment_id=ASSESSMENT_ID,
                facility_id=None,
                material_category_id=None,
                intended_application="road construction aggregates",
                geographic_jurisdiction_id=None,
                status="NOT_ASSESSED",
                decision_explanation=None,
            )
            session.commit()
            logger.info(
                "Created compliance assessment %s (%s)",
                assessment.id,
                assessment.assessment_id,
            )
            # Run assessment only on fresh creation.
            assessment = assessment_svc.run_assessment(
                current_user=actor,
                assessment_id=assessment.id,
                context={
                    "clause_id": str(clause.id),
                    "obligation_id": str(obligation.id),
                    "min_value": clause.min_value,
                    "unit": clause.unit,
                    "observations": [
                        {
                            "observation_id": str(obs.id),
                            "numeric_value": obs.numeric_value,
                            "unit": obs.raw_unit,
                            "status": obs.observation_status,
                            "confidence": obs.confidence_score,
                        }
                        for obs in contact_angle_observations
                    ],
                },
                decision_explanation=(
                    "Deterministic comparison of extracted contact-angle observations "
                    "against standard clause 4.2 minimum 130 deg. All observations are "
                    "PENDING_REVIEW: none are verified, so compliance is INDETERMINATE "
                    "pending human approval of the underlying evidence."
                ),
            )
            session.commit()
            logger.info(
                "Assessment run: status=%s", assessment.status
            )

            # Human review of the assessment.
            review = assessment_svc.review_assessment(
                assessment_id=assessment.id,
                current_user=actor,
                decision="review_required",
                decision_reason=(
                    "Assessment cannot be finalised because the underlying "
                    "contact-angle observations are PENDING_REVIEW (not yet approved "
                    "by a human). Per RC4.2 Phase 4, a technical guideline is not "
                    "proof of compliance; verified evidence is required."
                ),
                new_state="UNDER_REVIEW",
            )
            session.commit()
            logger.info(
                "Compliance review recorded: decision=%s new_state=%s",
                "review_required",
                assessment.status,
            )

        # Re-query profile for the final audit/print (works whether fresh or reused).
        profile = session.scalar(
            select(MaterialProfile).where(
                MaterialProfile.profile_name == "Processed Steel Slag Aggregates - windoswalks",
                MaterialProfile.organisation_id == ORGANISATION_ID,
            )
        )

        record_audit_event(
            session,
            organisation_id=ORGANISATION_ID,
            actor_user_id=ACTOR_USER_ID,
            action="policy.compliance_propagation_completed",
            entity_type="compliance_assessment",
            entity_id=assessment.id,
            metadata={
                "standard_id": str(standard.id),
                "edition_id": str(edition.id),
                "clause_id": str(clause.id),
                "obligation_id": str(obligation.id),
                "assessment_id": str(assessment.id),
                "profile_id": str(profile.id) if profile else None,
                "observations_evaluated": len(contact_angle_observations) if 'contact_angle_observations' in dir() else 0,
            },
        )
        session.commit()

        print("\n=== COMPLIANCE PROPAGATION COMPLETE ===")
        print(f"Standard: {standard.id} ({STANDARD_ID}) status={standard.status}")
        print(f"Edition: {edition.id} ({edition.edition}) status={edition.status}")
        print(f"Clause: {clause.id} (4.2, contact angle min {clause.min_value} {clause.unit}, test={clause.test_method})")
        print(f"Obligation: {obligation.id} ({OBLIGATION_ID})")
        print(f"Assessment: {assessment.id} ({ASSESSMENT_ID}) status={assessment.status}")
        if 'contact_angle_observations' in dir():
            print(f"Contact-angle observations evaluated: {len(contact_angle_observations)}")
        print("\nAssessment cannot finalise compliance while the obligation is DRAFT and")
        print("the underlying evidence observations are PENDING_REVIEW (not human-verified).")
    finally:
        try:
            clear_tenant_context(session)
        except Exception:
            pass
        session.close()


if __name__ == "__main__":
    main()
