"""Evidence-based material-application suitability assessment engine.

Connects CIRCUIT's material ontology and scientific material intelligence
(observations, measurement conditions, comparability, validation, provenance)
to potential industrial applications.

The engine produces deterministic, evidence-based assessments: for each
application requirement it finds the best matching material observation,
compares it using the existing comparability engine, records the outcome
(SATISFIED / PARTIALLY_SATISFIED / NOT_SATISFIED / EVIDENCE_MISSING /
REQUIRES_TECHNICAL_REVIEW), and discloses missing or uncertain evidence.
It never invents scientific thresholds and never issues automatic certification.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.models.industrial_application import (
    ApplicationRequirement,
    ApplicationRequirementAssessment,
    IndustrialApplication,
    MaterialApplicationSuitability,
)
from app.models.material_profile import MaterialProfile
from app.models.material_property_observation import MaterialPropertyObservation
from app.models.property_definition import PropertyDefinition
from app.modules.material_intelligence.services.application_service import (
    ApplicationService,
)
from app.modules.material_intelligence.services.material_intelligence_service import (
    MaterialIntelligenceService,
)
from app.modules.material_intelligence.services.property_comparability import (
    ComparabilityResult,
    ComparisonContext,
    assess_comparability,
)
from app.modules.material_intelligence.services.property_validation import (
    classify_source_reliability,
    validate_property_observation,
)

# Outcome values (mirror the DB enum suitability_outcome).
OUTCOME_SATISFIED = "SATISFIED"
OUTCOME_PARTIALLY_SATISFIED = "PARTIALLY_SATISFIED"
OUTCOME_NOT_SATISFIED = "NOT_SATISFIED"
OUTCOME_EVIDENCE_MISSING = "EVIDENCE_MISSING"
OUTCOME_REQUIRES_TECHNICAL_REVIEW = "REQUIRES_TECHNICAL_REVIEW"

# Comparability grade values (mirror the DB enum comparability_grade).
GRADE_DIRECT = "DIRECT"
GRADE_AFTER_CONVERSION = "AFTER_CONVERSION"
GRADE_CONDITIONAL = "CONDITIONAL"
GRADE_INCOMPARABLE = "INCOMPARABLE"
GRADE_UNKNOWN = "UNKNOWN"

# Review status values.
REVIEW_UNREVIEWED = "UNREVIEWED"
REVIEW_REQUIRES_REVIEW = "REQUIRES_REVIEW"
REVIEW_REVIEWED = "REVIEWED"


@dataclass
class SuitabilityEvaluation:
    """Read-only, deterministic suitability result produced by the shared engine.

    Used by the Phase 4 matching engine so that a match run never mutates or
    silently overwrites an organisation's historical suitability assessments.
    """

    overall: dict[str, Any]
    requirement_assessments: list[ApplicationRequirementAssessment]
    requirements: list[ApplicationRequirement]
    observations: list[MaterialPropertyObservation]
    assessed_at: datetime
    fingerprint: str
    existing_assessment_id: uuid.UUID | None
    existing_assessment_status: str | None
    existing_assessment_outcome: str | None


class SuitabilityService:
    """Evidence-based suitability assessment engine."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._app_service = ApplicationService(session)
        self._intel_service = MaterialIntelligenceService(session)

    # ---- Assessment lifecycle ----

    def create_assessment(
        self,
        *,
        material_profile_id: uuid.UUID,
        application_id: uuid.UUID,
        current_user_id: uuid.UUID,
        current_user_organisation_id: uuid.UUID,
    ) -> MaterialApplicationSuitability:
        """Create (or return an existing DRAFT) suitability assessment for a
        material profile against an application.

        The assessment is initially DRAFT; requirements are evaluated on
        demand via ``evaluate_assessment``.
        """
        profile = self._session.get(MaterialProfile, material_profile_id)
        if profile is None:
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )

        application = self._session.get(IndustrialApplication, application_id)
        if application is None:
            raise NotFoundError("application_not_found", "Application not found.")
        self._app_service.ensure_application_read_access(
            application,
            type("User", (), {"organisation_id": current_user_organisation_id})(),
        )

        # Tenant isolation: profile must be readable by the organisation.
        self._app_service.ensure_profile_read_access(
            profile,
            type(  # type: ignore[arg-type]
                "User", (), {"organisation_id": current_user_organisation_id}
            )(),
        )

        # GLOBAL applications are readable by all; ORGANISATION-scoped apps
        # must belong to the caller's organisation.
        if (
            application.scope == "ORGANISATION"
            and application.organisation_id != current_user_organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot assess against an application from another organisation.",
            )

        existing = self._session.scalar(
            select(MaterialApplicationSuitability).where(
                MaterialApplicationSuitability.material_profile_id
                == material_profile_id,
                MaterialApplicationSuitability.application_id == application_id,
            )
        )
        if existing is not None:
            return existing

        assessment = MaterialApplicationSuitability(
            material_profile_id=material_profile_id,
            application_id=application_id,
            organisation_id=current_user_organisation_id,
            assessment_status="DRAFT",
            assessed_at=datetime.now(UTC),
            assessed_by_user_id=current_user_id,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        self._session.add(assessment)
        self._session.commit()
        self._session.refresh(assessment)
        return assessment

    def get_assessment(
        self, assessment_id: uuid.UUID
    ) -> MaterialApplicationSuitability | None:
        """Get a suitability assessment by ID."""
        return self._session.get(MaterialApplicationSuitability, assessment_id)

    def list_assessments(
        self,
        *,
        organisation_id: uuid.UUID,
        material_profile_id: uuid.UUID | None = None,
        application_id: uuid.UUID | None = None,
        status: str | None = None,
        limit: int = 100,
    ) -> list[MaterialApplicationSuitability]:
        """List suitability assessments visible to an organisation."""
        stmt = select(MaterialApplicationSuitability).where(
            MaterialApplicationSuitability.organisation_id == organisation_id
        )
        if material_profile_id is not None:
            stmt = stmt.where(
                MaterialApplicationSuitability.material_profile_id
                == material_profile_id
            )
        if application_id is not None:
            stmt = stmt.where(
                MaterialApplicationSuitability.application_id == application_id
            )
        if status is not None:
            stmt = stmt.where(
                MaterialApplicationSuitability.assessment_status == status
            )
        stmt = stmt.order_by(MaterialApplicationSuitability.assessed_at.desc()).limit(
            max(1, min(limit, 500))
        )
        return list(self._session.scalars(stmt).all())

    def compare_multi_application(
        self,
        *,
        material_profile_id: uuid.UUID,
        application_ids: list[uuid.UUID],
        current_user: Any,
    ) -> list[
        tuple[MaterialApplicationSuitability, list[ApplicationRequirementAssessment]]
    ]:
        """Evaluate one material profile against multiple applications.

        Returns a list of (assessment, requirement_assessments) tuples, one per
        application. Each evaluation is independent: a failure in one application
        does not affect another. Tenant isolation is enforced for both the
        material profile and every application.
        """
        organisation_id = getattr(current_user, "organisation_id", None)

        profile = self._session.get(MaterialProfile, material_profile_id)
        if profile is None:
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )
        if not profile.is_global_reference and (
            profile.organisation_id != organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access",
                "You do not have access to this material profile.",
            )

        results: list[
            tuple[
                MaterialApplicationSuitability, list[ApplicationRequirementAssessment]
            ]
        ] = []

        for application_id in application_ids:
            application = self._session.get(IndustrialApplication, application_id)
            if application is None:
                raise NotFoundError(
                    "application_not_found", f"Application {application_id} not found."
                )
            self._app_service.ensure_application_read_access(
                application,
                type("User", (), {"organisation_id": organisation_id})(),
            )
            if (
                application.scope == "ORGANISATION"
                and application.organisation_id != organisation_id
            ):
                raise ForbiddenError(
                    "cross_tenant_access",
                    "You cannot assess against an application from another organisation.",
                )

            assessment = self.create_assessment(
                material_profile_id=material_profile_id,
                application_id=application_id,
                current_user_id=getattr(current_user, "id", None),
                current_user_organisation_id=organisation_id,
            )
            assessment = self.evaluate_assessment(
                assessment_id=assessment.id, current_user=current_user
            )

            req_assessments = self.get_requirement_assessments(
                assessment_id=assessment.id, current_user=current_user
            )
            results.append((assessment, req_assessments))

        return results

    def update_assessment_status(
        self,
        assessment: MaterialApplicationSuitability,
        *,
        status: str,
        current_user: Any,
    ) -> MaterialApplicationSuitability:
        """Update the assessment status (DRAFT / COMPLETED / REQUIRES_REVIEW)."""
        if status not in {"DRAFT", "COMPLETED", "REQUIRES_REVIEW"}:
            raise ValidationError(
                "invalid_status", "Status must be DRAFT, COMPLETED, or REQUIRES_REVIEW."
            )
        if assessment.organisation_id != getattr(current_user, "organisation_id", None):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot update an assessment from another organisation.",
            )
        assessment.assessment_status = status
        assessment.updated_at = datetime.now(UTC)
        if status == "COMPLETED":
            assessment.assessed_at = datetime.now(UTC)
        self._session.commit()
        self._session.refresh(assessment)
        return assessment

    # ---- Core evaluation ----

    def evaluate_assessment(
        self,
        *,
        assessment_id: uuid.UUID,
        current_user: Any,
    ) -> MaterialApplicationSuitability:
        """Evaluate all requirements of an application against a material
        profile's observations, producing per-requirement outcomes and an
        overall suitability conclusion.

        This is deterministic: it uses existing observations, the comparability
        engine, unit normalisation, property validation and source reliability.
        It never invents thresholds.
        """
        assessment = self._session.get(MaterialApplicationSuitability, assessment_id)
        if assessment is None:
            raise NotFoundError(
                "suitability_assessment_not_found", "Suitability assessment not found."
            )
        if assessment.organisation_id != getattr(current_user, "organisation_id", None):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot evaluate an assessment from another organisation.",
            )

        profile = self._session.get(MaterialProfile, assessment.material_profile_id)
        if profile is None:
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )
        application = self._session.get(
            IndustrialApplication, assessment.application_id
        )
        if application is None:
            raise NotFoundError("application_not_found", "Application not found.")

        # Load active (non-superseded) observations for the profile.
        observations = list(
            self._session.scalars(
                select(MaterialPropertyObservation).where(
                    MaterialPropertyObservation.material_profile_id
                    == assessment.material_profile_id,
                    MaterialPropertyObservation.is_superseded.is_(False),
                )
            ).all()
        )

        # Load requirements for the application.
        requirements = list(
            self._session.scalars(
                select(ApplicationRequirement).where(
                    ApplicationRequirement.application_id == assessment.application_id
                )
            ).all()
        )

        # Remove any previous requirement assessments for a clean re-evaluation.
        self._session.execute(
            select(ApplicationRequirementAssessment).where(
                ApplicationRequirementAssessment.suitability_id == assessment_id
            )
        )
        # Delete existing assessments first (ORM cascade not configured for delete).
        existing = list(
            self._session.scalars(
                select(ApplicationRequirementAssessment).where(
                    ApplicationRequirementAssessment.suitability_id == assessment_id
                )
            ).all()
        )
        for ea in existing:
            self._session.delete(ea)
        self._session.flush()

        requirement_assessments: list[ApplicationRequirementAssessment] = []

        for requirement in requirements:
            ra = self._evaluate_requirement(
                profile=profile,
                application=application,
                requirement=requirement,
                observations=observations,
                assessment_id=assessment_id,
            )
            requirement_assessments.append(ra)

        self._session.add_all(requirement_assessments)
        self._session.flush()

        # Compute overall outcome and score.
        overall = self._compute_overall(
            requirement_assessments=requirement_assessments,
            application_name_str=application.preferred_name
            or application.application_code,
        )

        assessment.assessment_status = "COMPLETED"
        assessment.overall_outcome = overall["outcome"]
        assessment.overall_score = overall["score"]
        assessment.summary = overall["summary"]
        assessment.recommendation = overall["recommendation"]
        assessment.further_testing_required = overall["further_testing_required"]
        assessment.assessed_at = datetime.now(UTC)
        assessment.assessed_by_user_id = getattr(current_user, "id", None)
        assessment.updated_at = datetime.now(UTC)

        self._session.commit()
        self._session.refresh(assessment)
        return assessment

    def get_requirement_assessments(
        self,
        *,
        assessment_id: uuid.UUID,
        current_user: Any,
    ) -> list[ApplicationRequirementAssessment]:
        """Get all per-requirement assessments for a suitability assessment."""
        assessment = self._session.get(MaterialApplicationSuitability, assessment_id)
        if assessment is None:
            raise NotFoundError(
                "suitability_assessment_not_found", "Suitability assessment not found."
            )
        if assessment.organisation_id != getattr(current_user, "organisation_id", None):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot view assessments from another organisation.",
            )
        stmt = (
            select(ApplicationRequirementAssessment)
            .where(ApplicationRequirementAssessment.suitability_id == assessment_id)
            .order_by(ApplicationRequirementAssessment.created_at.asc())
        )
        return list(self._session.scalars(stmt).all())

    def assess_for_match(
        self,
        *,
        material_profile_id: uuid.UUID,
        application_id: uuid.UUID,
        existing_assessment_id: uuid.UUID | None = None,
    ) -> SuitabilityEvaluation:
        """Evaluate a published material against an application without writing.

        Phase 4 Module B requires reusing the existing suitability engine rather
        than introducing a matching-only implementation. This method calls the
        exact same private helpers (``_evaluate_requirement`` and
        ``_compute_overall``) used by ``evaluate_assessment`` and returns
        transient results. Historical assessments, offers and orders are never
        modified; provenance of any existing assessment is preserved via
        ``existing_assessment_id`` and ``fingerprint``.

        Callers are responsible for verifying that the supply listing is
        published and that the requesting organisation is authorised to see the
        resulting technical conclusions.
        """
        profile = self._session.get(MaterialProfile, material_profile_id)
        if profile is None:
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )
        application = self._session.get(IndustrialApplication, application_id)
        if application is None:
            raise NotFoundError("application_not_found", "Application not found.")

        existing = (
            self._session.get(MaterialApplicationSuitability, existing_assessment_id)
            if existing_assessment_id is not None
            else None
        )

        observations = list(
            self._session.scalars(
                select(MaterialPropertyObservation).where(
                    MaterialPropertyObservation.material_profile_id
                    == material_profile_id,
                    MaterialPropertyObservation.is_superseded.is_(False),
                )
            ).all()
        )
        requirements = list(
            self._session.scalars(
                select(ApplicationRequirement).where(
                    ApplicationRequirement.application_id == application_id
                )
            ).all()
        )

        # assessment_id is only a provenance tag on transient objects; nothing is
        # added to or committed in the session.
        provenance_id = existing.id if existing is not None else uuid.uuid4()
        requirement_assessments = [
            self._evaluate_requirement(
                profile=profile,
                application=application,
                requirement=requirement,
                observations=observations,
                assessment_id=provenance_id,
            )
            for requirement in requirements
        ]
        overall = self._compute_overall(
            requirement_assessments=requirement_assessments,
            application_name_str=application.preferred_name
            or application.application_code,
        )

        fingerprint_payload = [
            {
                "requirement_id": str(ra.requirement_id),
                "outcome": ra.outcome,
                "comparability_grade": ra.comparability_grade,
                "observation_id": str(ra.observation_id) if ra.observation_id else None,
                "evidence_record_id": (
                    str(ra.evidence_record_id) if ra.evidence_record_id else None
                ),
                "measured_value": str(ra.measured_value)
                if ra.measured_value is not None
                else None,
                "rationale": ra.rationale,
                "mandatory": self._is_mandatory(ra),
            }
            for ra in sorted(
                requirement_assessments, key=lambda item: str(item.requirement_id)
            )
        ]
        fingerprint = hashlib.sha256(
            json.dumps(
                {
                    "application_id": str(application_id),
                    "profile_id": str(material_profile_id),
                    "overall_outcome": overall["outcome"],
                    "requirements": fingerprint_payload,
                },
                sort_keys=True,
                default=str,
            ).encode("utf-8")
        ).hexdigest()

        return SuitabilityEvaluation(
            overall=overall,
            requirement_assessments=requirement_assessments,
            requirements=requirements,
            observations=observations,
            assessed_at=datetime.now(UTC),
            fingerprint=fingerprint,
            existing_assessment_id=existing.id if existing is not None else None,
            existing_assessment_status=(
                existing.assessment_status if existing is not None else None
            ),
            existing_assessment_outcome=(
                existing.overall_outcome if existing is not None else None
            ),
        )

    def evaluate_demand_properties(
        self,
        *,
        material_profile_id: uuid.UUID,
        required_properties: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Evaluate demand-specific required material properties using the same
        comparability, observation-matching and bounds logic as the suitability
        engine. Transient requirement objects are never persisted.
        """
        observations = list(
            self._session.scalars(
                select(MaterialPropertyObservation).where(
                    MaterialPropertyObservation.material_profile_id
                    == material_profile_id,
                    MaterialPropertyObservation.is_superseded.is_(False),
                )
            ).all()
        )
        results: list[dict[str, Any]] = []
        for index, spec in enumerate(required_properties):
            name = (
                spec.get("property_code")
                or spec.get("canonical_property")
                or spec.get("property_name")
            )
            mandatory = bool(spec.get("is_mandatory", True))
            if not isinstance(name, str) or not name.strip():
                results.append(
                    {
                        "index": index,
                        "property": None,
                        "is_mandatory": mandatory,
                        "outcome": OUTCOME_REQUIRES_TECHNICAL_REVIEW,
                        "rationale": "Demand property specification is missing a property identifier.",
                        "observation_id": None,
                        "evidence_record_id": None,
                    }
                )
                continue

            requirement = ApplicationRequirement(
                id=uuid.uuid4(),
                application_id=uuid.uuid4(),
                requirement_code=str(spec.get("property_code") or name)[:64],
                preferred_name=name,
                requirement_type=str(spec.get("requirement_type") or "OTHER"),
                property_definition_id=spec.get("property_definition_id"),
                min_value=spec.get("min_value"),
                max_value=spec.get("max_value"),
                required_value=spec.get("required_value"),
                required_unit=spec.get("unit"),
                is_mandatory=mandatory,
                test_standard=spec.get("test_standard"),
                measurement_basis=spec.get("measurement_basis"),
                conditions_description=spec.get("conditions_description"),
            )
            match = self._find_best_observation(requirement, observations)
            observation = match["observation"]
            comparability = match["comparability"]
            definition = match["property_definition"]
            outcome = self._determine_outcome(
                requirement=requirement,
                observation=observation,
                comparability=comparability,
                definition=definition,
                match=match,
            )
            results.append(
                {
                    "index": index,
                    "property": name,
                    "is_mandatory": mandatory,
                    "min_value": spec.get("min_value"),
                    "max_value": spec.get("max_value"),
                    "unit": spec.get("unit"),
                    "outcome": outcome,
                    "comparability_grade": self._map_comparability_grade(comparability),
                    "rationale": self._build_rationale(
                        requirement=requirement,
                        observation=observation,
                        comparability=comparability,
                        outcome=outcome,
                        reason_parts=match["reason_parts"],
                    ),
                    "measured_value": observation.raw_value if observation else None,
                    "measured_unit": (
                        (observation.canonical_unit or observation.raw_unit)
                        if observation
                        else None
                    ),
                    "observation_id": str(observation.id) if observation else None,
                    "evidence_record_id": (
                        str(observation.evidence_record_id)
                        if observation and observation.evidence_record_id
                        else None
                    ),
                }
            )
        return results

    # ---- Internal: evaluate a single requirement ----

    def _evaluate_requirement(
        self,
        *,
        profile: MaterialProfile,
        application: IndustrialApplication,
        requirement: ApplicationRequirement,
        observations: list[MaterialPropertyObservation],
        assessment_id: uuid.UUID,
    ) -> ApplicationRequirementAssessment:
        """Evaluate one application requirement against the available observations.

        Returns a new ApplicationRequirementAssessment (not yet persisted).
        """
        # Find the best matching observation for this requirement.
        match = self._find_best_observation(requirement, observations)

        observation = match["observation"]
        comparability: Any = match["comparability"]
        matched_property_definition: PropertyDefinition | None = match[
            "property_definition"
        ]
        reason_parts: list[str] = match["reason_parts"]
        uncertainty_notes: list[str] = match["uncertainty_notes"]
        further_testing: list[str] = match["further_testing"]

        # Build validation context using the requirement's property definition
        # (or the observation's property definition if none specified on the requirement).
        definition_for_validation = matched_property_definition

        # Determine outcome.
        outcome = self._determine_outcome(
            requirement=requirement,
            observation=observation,
            comparability=comparability,
            definition=definition_for_validation,
            match=match,
        )

        # Comparability grade mapping.
        comparability_grade = self._map_comparability_grade(comparability)

        # Measured value / unit from the observation.
        measured_value = None
        measured_unit = None
        conversion_factor = None
        conditions_match = None
        conditions_description = None

        if observation is not None:
            measured_value = observation.raw_value
            measured_unit = observation.canonical_unit or observation.raw_unit
            if comparability is not None:
                conversion_factor = comparability.conversion_factor
                conditions_match = comparability.conditions_match
            conditions_description = self._describe_conditions(
                observation, matched_property_definition
            )

        # Build rationale.
        rationale = self._build_rationale(
            requirement=requirement,
            observation=observation,
            comparability=comparability,
            outcome=outcome,
            reason_parts=reason_parts,
        )

        assessment = ApplicationRequirementAssessment(
            suitability_id=assessment_id,
            requirement_id=requirement.id,
            outcome=outcome,
            comparability_grade=comparability_grade,
            observation_id=observation.id if observation is not None else None,
            evidence_record_id=(
                observation.evidence_record_id if observation is not None else None
            ),
            measured_value=measured_value,
            measured_unit=measured_unit,
            conversion_factor=conversion_factor,
            conditions_match=conditions_match,
            conditions_description=conditions_description,
            rationale=rationale,
            uncertainty_notes="\n".join(uncertainty_notes)
            if uncertainty_notes
            else None,
            further_testing_required="\n".join(further_testing)
            if further_testing
            else None,
            review_status=REVIEW_REQUIRES_REVIEW
            if outcome in {OUTCOME_REQUIRES_TECHNICAL_REVIEW, OUTCOME_EVIDENCE_MISSING}
            else REVIEW_UNREVIEWED,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        return assessment

    def _find_best_observation(
        self,
        requirement: ApplicationRequirement,
        observations: list[MaterialPropertyObservation],
    ) -> dict[str, Any]:
        """Find the best observation matching a requirement.

        Matching priority:
        1. Same property_definition_id (exact property match).
        2. Same canonical_property name.
        3. Same property_name (fuzzy).
        4. Same requirement_type category (keyword match).
        5. No match (evidence missing).
        """
        reason_parts: list[str] = []
        uncertainty_notes: list[str] = []
        further_testing: list[str] = []

        # Collect candidate observations by property definition match.
        exact_def_matches: list[MaterialPropertyObservation] = []
        name_matches: list[MaterialPropertyObservation] = []
        type_matches: list[MaterialPropertyObservation] = []

        req_prop_name = (
            (requirement.preferred_name or requirement.requirement_code or "")
            .strip()
            .lower()
        )

        for obs in observations:
            # Skip rejected observations.
            if obs.observation_status == "REJECTED":
                continue
            if obs.property_definition_id == requirement.property_definition_id:
                exact_def_matches.append(obs)
            elif (
                obs.canonical_property
                and req_prop_name
                and obs.canonical_property.strip().lower() == req_prop_name
            ) or (
                obs.property_name
                and req_prop_name
                and obs.property_name.strip().lower() == req_prop_name
            ):
                name_matches.append(obs)
            else:
                # Category keyword match based on requirement_type.
                if self._requirement_matches_type_category(requirement, obs):
                    type_matches.append(obs)

        # Pick the best candidate group: exact def > name > type.
        candidates: list[MaterialPropertyObservation] = []
        if exact_def_matches:
            candidates = exact_def_matches
            reason_parts.append(
                f"Exact property definition match: {requirement.property_definition_id}"
            )
        elif name_matches:
            candidates = name_matches
            reason_parts.append(f"Property name match: '{requirement.preferred_name}'")
            uncertainty_notes.append(
                "Matched by property name rather than registered property definition; "
                "verify semantic equivalence before relying on this assessment."
            )
        elif type_matches:
            candidates = type_matches
            reason_parts.append(
                f"Requirement type category match: {requirement.requirement_type}"
            )
            uncertainty_notes.append(
                "Matched by requirement type category only; no direct property "
                "definition or name correspondence. Requires technical review."
            )
        else:
            reason_parts.append(
                "No material observation matches this requirement's property."
            )
            further_testing.append(
                f"Obtain a measurement of '{requirement.preferred_name}' "
                f"({requirement.requirement_type}) for this material."
            )
            return {
                "observation": None,
                "comparability": None,
                "property_definition": None,
                "reason_parts": reason_parts,
                "uncertainty_notes": uncertainty_notes,
                "further_testing": further_testing,
            }

        # Among candidates, prefer VERIFIED observations, then highest confidence,
        # then most recent.
        def rank_key(obs: MaterialPropertyObservation) -> tuple[int, float, datetime]:
            verified = 0 if obs.observation_status == "VERIFIED" else 1
            confidence = float(obs.confidence_score or 0.0)
            observed = obs.observed_at or datetime.min.replace(tzinfo=UTC)
            return (verified, -confidence, observed)

        candidates.sort(key=rank_key)
        best = candidates[0]

        # Run comparability between the requirement's expected value/unit and the observation.
        comparability = None
        property_definition = None

        if requirement.property_definition_id is not None:
            property_definition = self._session.get(
                PropertyDefinition, requirement.property_definition_id
            )
        elif best.property_definition_id is not None:
            property_definition = self._session.get(
                PropertyDefinition, best.property_definition_id
            )

        if property_definition is not None and best.numeric_value is not None:
            # Build a pseudo-observation for the requirement's required value to compare.
            req_value = None
            if requirement.min_value is not None:
                req_value = requirement.min_value
            elif requirement.max_value is not None:
                req_value = requirement.max_value
            elif requirement.required_value is not None:
                try:
                    req_value = float(requirement.required_value)
                except (ValueError, TypeError):
                    req_value = None

            if req_value is not None:
                # Build dict-like pseudo observations for the comparability engine.
                obs_a = {
                    "property_name": property_definition.preferred_name,
                    "canonical_property": property_definition.preferred_name,
                    "numeric_value": req_value,
                    "normalised_value": req_value,
                    "canonical_unit": requirement.required_unit
                    or property_definition.canonical_unit,
                    "raw_unit": requirement.required_unit,
                    "measurement_basis": requirement.measurement_basis,
                    "measurement_method": requirement.test_method,
                    "test_standard": requirement.test_standard,
                    "observation_status": "VERIFIED",
                    "confidence_score": 1.0,
                }
                obs_b = {
                    "property_name": best.property_name,
                    "canonical_property": best.canonical_property,
                    "numeric_value": best.normalised_value or best.numeric_value,
                    "normalised_value": best.normalised_value or best.numeric_value,
                    "canonical_unit": best.canonical_unit or best.raw_unit,
                    "raw_unit": best.raw_unit,
                    "measurement_basis": best.measurement_basis,
                    "measurement_method": best.measurement_method,
                    "test_standard": best.test_standard,
                    "observation_status": best.observation_status,
                    "confidence_score": best.confidence_score,
                }
                context = ComparisonContext(
                    allow_unit_conversion=True,
                    require_same_basis=True,
                    allow_different_conditions=False,
                    minimum_confidence=0.0,
                )
                comparability = assess_comparability(obs_a, obs_b, context=context)

                reason_parts.append(
                    f"Compared required value {req_value} {requirement.required_unit or property_definition.canonical_unit or ''} "
                    f"against measured {best.numeric_value} {best.canonical_unit or best.raw_unit or ''}: "
                    f"{comparability.reason}"
                )
                if comparability.conversion_factor is not None:
                    reason_parts.append(
                        f"Unit conversion factor: {comparability.conversion_factor}"
                    )
                if not comparability.conditions_match:
                    uncertainty_notes.append(
                        "Measurement conditions differ from the required conditions; "
                        "comparability is conditional on verifying condition equivalence."
                    )
            else:
                reason_parts.append(
                    "Requirement has no numeric target value; outcome based on evidence presence only."
                )
                uncertainty_notes.append(
                    "No numeric target value specified on the requirement; "
                    "cannot perform quantitative comparability."
                )
        elif best.numeric_value is None:
            reason_parts.append(
                f"Observation '{best.property_name}' has no numeric value; "
                "quantitative comparison not possible."
            )
            uncertainty_notes.append(
                "The matching observation is qualitative or lacks a numeric value; "
                "assessment is based on evidence presence only."
            )

        if not observations:
            further_testing.append(
                "No observations available for this material profile."
            )

        return {
            "observation": best,
            "comparability": comparability,
            "property_definition": property_definition,
            "reason_parts": reason_parts,
            "uncertainty_notes": uncertainty_notes,
            "further_testing": further_testing,
        }

    def _requirement_matches_type_category(
        self,
        requirement: ApplicationRequirement,
        obs: MaterialPropertyObservation,
    ) -> bool:
        """Heuristic keyword match between requirement type and observation name."""
        req_type = (requirement.requirement_type or "").lower()
        obs_name = f"{obs.property_name or ''} {obs.canonical_property or ''}".lower()

        keyword_map = {
            "chemical_composition": [
                "oxide",
                "sio2",
                "al2o3",
                "fe2o3",
                "cao",
                "mgo",
                "so3",
                "composition",
                "chemical",
                "carbon",
                "sulfur",
                "loss on ignition",
                "losi",
                "loi",
            ],
            "particle_size": [
                "particle",
                "grain",
                "fineness",
                "sieve",
                "micron",
                "mesh",
                "blaine",
                "specific surface",
            ],
            "moisture": [
                "moisture",
                "water content",
                "humidity",
                "dry basis",
                "wet basis",
            ],
            "density": [
                "density",
                "bulk density",
                "specific gravity",
                "g/cm3",
                "kg/m3",
            ],
            "strength": ["strength", "compressive", "tensile", "mpa", "psi"],
            "leachability": ["leach", "leaching", "tclp", "extractable"],
            "contaminant_concentration": [
                "contaminant",
                "heavy metal",
                "lead",
                "cadmium",
                "arsenic",
                "mercury",
                "chromium",
                "nickel",
                "ppm",
                "mg/kg",
            ],
            "physical_stability": [
                "stability",
                "soundness",
                "durability",
                "volume stability",
            ],
            "functional_performance": [
                "performance",
                "pozzolanic",
                "reactivity",
                "activity index",
                "hydraulic",
                "conductivity",
                "permeability",
            ],
        }
        keywords = keyword_map.get(req_type, [])
        return any(kw in obs_name for kw in keywords)

    def _determine_outcome(
        self,
        *,
        requirement: ApplicationRequirement,
        observation: MaterialPropertyObservation | None,
        comparability: Any,
        definition: PropertyDefinition | None,
        match: dict[str, Any],
    ) -> str:
        """Determine the suitability outcome for a single requirement."""
        uncertainty_notes = match["uncertainty_notes"]

        # No observation at all -> evidence missing.
        if observation is None:
            return OUTCOME_EVIDENCE_MISSING

        # Rejected observation -> cannot use.
        if observation.observation_status == "REJECTED":
            return OUTCOME_NOT_SATISFIED

        # Superseded observation -> historical, not current.
        if observation.is_superseded:
            return OUTCOME_NOT_SATISFIED

        # No numeric value for a quantitative requirement.
        if (
            definition is not None
            and definition.data_type == "NUMERIC"
            and observation.numeric_value is None
            and observation.normalised_value is None
        ):
            return OUTCOME_EVIDENCE_MISSING

        # Comparability-based determination.
        if comparability is not None:
            result = comparability.result
            if result.name == "NOT_COMPARABLE":
                return OUTCOME_NOT_SATISFIED
            if result.name == "INSUFFICIENT_INFORMATION":
                return OUTCOME_REQUIRES_TECHNICAL_REVIEW
            if result.name == "CONDITIONALLY_COMPARABLE":
                # Conditional: could be satisfied but conditions must be verified.
                return OUTCOME_REQUIRES_TECHNICAL_REVIEW
            if result.name == "COMPARABLE_AFTER_CONVERSION":
                # Check whether the converted value satisfies min/max bounds.
                bounds_result = self._check_value_bounds(
                    observation, requirement, comparability.conversion_factor
                )
                if bounds_result == "satisfied":
                    return OUTCOME_SATISFIED
                if bounds_result == "partial":
                    return OUTCOME_PARTIALLY_SATISFIED
                return OUTCOME_NOT_SATISFIED
            if result.name == "DIRECTLY_COMPARABLE":
                bounds_result = self._check_value_bounds(observation, requirement, None)
                if bounds_result == "satisfied":
                    return OUTCOME_SATISFIED
                if bounds_result == "partial":
                    return OUTCOME_PARTIALLY_SATISFIED
                return OUTCOME_NOT_SATISFIED

        # Validation-based determination.
        if definition is not None:
            validation = validate_property_observation(definition, observation)
            if validation.outcome.value == "INVALID":
                return OUTCOME_NOT_SATISFIED
            if validation.outcome.value == "INCOMPLETE":
                return OUTCOME_EVIDENCE_MISSING
            if validation.outcome.value == "REQUIRES_REVIEW":
                return OUTCOME_REQUIRES_TECHNICAL_REVIEW

        # Source reliability.
        reliability = classify_source_reliability(observation.source_type)
        if reliability == "UNKNOWN":
            uncertainty_notes.append(
                "Source reliability is unknown; treat the observation as unverified evidence."
            )

        # Default: evidence exists but no quantitative comparison possible.
        if comparability is None:
            return OUTCOME_REQUIRES_TECHNICAL_REVIEW

        return OUTCOME_REQUIRES_TECHNICAL_REVIEW

    def _check_value_bounds(
        self,
        observation: MaterialPropertyObservation,
        requirement: ApplicationRequirement,
        conversion_factor: float | None,
    ) -> str:
        """Check whether the observation value satisfies min/max bounds.

        Returns 'satisfied', 'partial', or 'not_satisfied'.
        """
        value = (
            observation.normalised_value
            if observation.normalised_value is not None
            else observation.numeric_value
        )
        if value is None:
            return "not_satisfied"

        # Apply conversion if needed.
        if conversion_factor is not None:
            try:
                value = float(value) * float(conversion_factor)
            except (TypeError, ValueError):
                return "not_satisfied"

        value = float(value)
        min_val = requirement.min_value
        max_val = requirement.max_value

        below_min = min_val is not None and value < float(min_val)
        above_max = max_val is not None and value > float(max_val)

        if below_min or above_max:
            return "not_satisfied"
        if min_val is not None or max_val is not None:
            return "satisfied"
        return "satisfied"

    def _map_comparability_grade(self, comparability: Any) -> str | None:
        """Map a PropertyComparison result to a comparability grade string."""
        if comparability is None:
            return None
        mapping = {
            ComparabilityResult.DIRECTLY_COMPARABLE: GRADE_DIRECT,
            ComparabilityResult.COMPARABLE_AFTER_CONVERSION: GRADE_AFTER_CONVERSION,
            ComparabilityResult.CONDITIONALLY_COMPARABLE: GRADE_CONDITIONAL,
            ComparabilityResult.NOT_COMPARABLE: GRADE_INCOMPARABLE,
            ComparabilityResult.INSUFFICIENT_INFORMATION: GRADE_UNKNOWN,
        }
        return mapping.get(comparability.result, GRADE_UNKNOWN)

    def _describe_conditions(
        self,
        observation: MaterialPropertyObservation,
        definition: PropertyDefinition | None,
    ) -> str | None:
        """Describe the measurement conditions of the observation."""
        parts: list[str] = []
        if observation.measurement_basis:
            parts.append(f"basis={observation.measurement_basis}")
        if observation.measurement_method:
            parts.append(f"method={observation.measurement_method}")
        if observation.test_standard:
            parts.append(f"standard={observation.test_standard}")
        if observation.measurement_condition_id:
            parts.append(f"condition_id={observation.measurement_condition_id}")
        if definition and definition.measurement_method:
            parts.append(f"expected_method={definition.measurement_method}")
        return "; ".join(parts) if parts else None

    def _build_rationale(
        self,
        *,
        requirement: ApplicationRequirement,
        observation: MaterialPropertyObservation | None,
        comparability: Any,
        outcome: str,
        reason_parts: list[str],
    ) -> str:
        """Build a human-readable rationale explaining the assessment outcome."""
        parts: list[str] = []
        parts.append(
            f"Requirement: {requirement.preferred_name} ({requirement.requirement_code})."
        )
        if requirement.description:
            parts.append(f"Description: {requirement.description}.")
        if requirement.required_value:
            parts.append(
                f"Required value: {requirement.required_value} {requirement.required_unit or ''}."
            )
        if requirement.min_value is not None:
            parts.append(f"Minimum: {requirement.min_value}.")
        if requirement.max_value is not None:
            parts.append(f"Maximum: {requirement.max_value}.")
        if requirement.test_method:
            parts.append(f"Test method: {requirement.test_method}.")
        if requirement.test_standard:
            parts.append(f"Test standard: {requirement.test_standard}.")

        if observation is None:
            parts.append("No matching material observation found for this requirement.")
        else:
            parts.append(
                f"Observation: '{observation.property_name}' = {observation.raw_value} "
                f"{observation.raw_unit or ''} "
                f"(normalised: {observation.normalised_value} {observation.canonical_unit or ''})."
            )
            parts.append(
                f"Observation status: {observation.observation_status}. "
                f"Source reliability: {classify_source_reliability(observation.source_type)}."
            )
            if comparability is not None:
                parts.append(
                    f"Comparability: {comparability.result.name} - {comparability.reason}."
                )

        parts.extend(reason_parts)
        parts.append(f"Outcome: {outcome}.")
        return " ".join(parts)

    # ---- Internal: compute overall assessment ----

    def _compute_overall(
        self,
        *,
        requirement_assessments: list[ApplicationRequirementAssessment],
        application_name_str: str,
    ) -> dict[str, str | float]:
        """Compute the overall outcome, score, summary, recommendation and
        further-testing text from per-requirement assessments."""
        if not requirement_assessments:
            return {
                "outcome": OUTCOME_EVIDENCE_MISSING,
                "score": 0.0,
                "summary": "No requirements were evaluated for this application.",
                "recommendation": "No assessment possible; no requirements defined for this application.",
                "further_testing_required": "Define technical requirements for this application before assessing.",
            }

        all_outcomes = [ra.outcome for ra in requirement_assessments]

        # Determine mandatory outcomes by checking each requirement.
        mandatory_outcomes: list[str] = []
        for ra in requirement_assessments:
            if self._is_mandatory(ra):
                mandatory_outcomes.append(ra.outcome)

        # Score: fraction of requirements satisfied.
        satisfied_count = sum(
            1 for ra in requirement_assessments if ra.outcome == OUTCOME_SATISFIED
        )
        total_count = len(requirement_assessments)
        score = (
            round((satisfied_count / total_count) * 100.0, 1) if total_count else 0.0
        )

        # Determine overall outcome.
        if any(o == OUTCOME_NOT_SATISFIED for o in mandatory_outcomes):
            overall_outcome = OUTCOME_NOT_SATISFIED
        elif (
            mandatory_outcomes
            and all(o == OUTCOME_SATISFIED for o in mandatory_outcomes)
            and all(o == OUTCOME_SATISFIED for o in all_outcomes)
        ):
            overall_outcome = OUTCOME_SATISFIED
        elif mandatory_outcomes and any(
            o == OUTCOME_SATISFIED for o in mandatory_outcomes
        ):
            overall_outcome = OUTCOME_PARTIALLY_SATISFIED
        elif any(o == OUTCOME_EVIDENCE_MISSING for o in all_outcomes):
            overall_outcome = OUTCOME_EVIDENCE_MISSING
        elif any(o == OUTCOME_REQUIRES_TECHNICAL_REVIEW for o in all_outcomes):
            overall_outcome = OUTCOME_REQUIRES_TECHNICAL_REVIEW
        else:
            overall_outcome = OUTCOME_NOT_SATISFIED

        # Build summary.
        satisfied = sum(1 for o in all_outcomes if o == OUTCOME_SATISFIED)
        partially = sum(1 for o in all_outcomes if o == OUTCOME_PARTIALLY_SATISFIED)
        not_satisfied = sum(1 for o in all_outcomes if o == OUTCOME_NOT_SATISFIED)
        missing = sum(1 for o in all_outcomes if o == OUTCOME_EVIDENCE_MISSING)
        review = sum(1 for o in all_outcomes if o == OUTCOME_REQUIRES_TECHNICAL_REVIEW)

        summary_parts = [
            f"Evaluated {total_count} requirement(s) against application '{application_name_str}'.",
            f"Satisfied: {satisfied}; partially satisfied: {partially}; not satisfied: {not_satisfied}; evidence missing: {missing}; requires review: {review}.",
        ]
        summary = " ".join(summary_parts)

        # Recommendation.
        if overall_outcome == OUTCOME_SATISFIED:
            recommendation = (
                "The available evidence satisfies the application's technical requirements. "
                "Consider proceeding to treatment/pathway design and consumer matching, "
                "subject to human review and any regulatory confirmation."
            )
        elif overall_outcome == OUTCOME_PARTIALLY_SATISFIED:
            recommendation = (
                "Some requirements are satisfied but others are only partially met. "
                "Review the partially satisfied requirements and determine whether "
                "treatment or blending can close the gaps before proceeding."
            )
        elif overall_outcome == OUTCOME_NOT_SATISFIED:
            recommendation = (
                "The available evidence does not satisfy the application's mandatory "
                "requirements. Do not proceed with this application without additional "
                "testing or material treatment."
            )
        elif overall_outcome == OUTCOME_EVIDENCE_MISSING:
            recommendation = (
                "Insufficient evidence to assess this application. Obtain the missing "
                "measurements identified in the per-requirement assessments."
            )
        else:
            recommendation = (
                "Some measurements require technical review before a reliable conclusion "
                "can be drawn. Resolve the flagged uncertainties before proceeding."
            )

        return {
            "outcome": overall_outcome,
            "score": score,
            "summary": summary,
            "recommendation": recommendation,
            "further_testing_required": self._further_testing_text(
                requirement_assessments
            ),
        }

    def _further_testing_text(
        self,
        requirement_assessments: list[ApplicationRequirementAssessment],
    ) -> str | None:
        """Collect further-testing requirements from assessments."""
        items: list[str] = []
        for ra in requirement_assessments:
            if ra.further_testing_required:
                items.append(ra.further_testing_required.strip())
        if items:
            return " ".join(items)
        return None

    def _is_mandatory(self, ra: ApplicationRequirementAssessment) -> bool:
        """Check whether the requirement behind an assessment is mandatory."""
        # The requirement relationship may or may not be loaded; check via session.
        if ra.requirement is not None:
            return bool(ra.requirement.is_mandatory)
        # Fallback: query the requirement.
        requirement = self._session.get(ApplicationRequirement, ra.requirement_id)
        return bool(requirement.is_mandatory) if requirement else True
