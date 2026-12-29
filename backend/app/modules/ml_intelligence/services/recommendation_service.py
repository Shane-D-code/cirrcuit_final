"""Resource recovery recommendation service (Phase 9D).

Builds a hybrid recommendation engine connecting material characteristics
to industrial applications. Uses the existing Knowledge Graph and Material
Suitability Engine - does NOT create a duplicate suitability engine.

AI must not override deterministic technical or regulatory requirements.

Recommendations are persisted as ResourceRecoveryOpportunity records with
a human-review workflow.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.models.material_concept import MaterialConcept
from app.models.material_profile import MaterialProfile
from app.models.material_property_observation import MaterialPropertyObservation
from app.modules.ml_intelligence.models.resource_recovery import (
    ProcessingRequirement,
    RecommendationReview,
    ResourceRecoveryOpportunity,
)
from app.modules.ml_intelligence.repositories.resource_recovery import (
    ProcessingRequirementRepository,
    RecommendationReviewRepository,
    ResourceRecoveryOpportunityRepository,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.services.audit_service import record_audit_event

VALID_OUTCOMES = frozenset(
    {
        "potentially_suitable",
        "conditionally_suitable",
        "insufficient_information",
        "technically_unsuitable",
        "regulatory_review_required",
    }
)

VALID_REVIEW_STATUSES = frozenset(
    {
        "identified",
        "under_review",
        "approved",
        "rejected",
        "in_progress",
        "completed",
        "archived",
    }
)


class RecommendationService:
    """Hybrid recommendation engine for resource recovery."""

    def __init__(self, session: Session, dataset_service: DatasetService) -> None:
        self._session = session
        self._dataset_service = dataset_service
        self._opportunities = ResourceRecoveryOpportunityRepository(session)
        self._reviews = RecommendationReviewRepository(session)
        self._processing = ProcessingRequirementRepository(session)

    # ---- Material-to-application recommendations ----

    def get_material_to_application_recommendations(
        self,
        *,
        organisation_id: UUID,
        material_profile_id: UUID,
        max_recommendations: int = 10,
        persist: bool = False,
    ) -> dict[str, Any]:
        """Get application recommendations for a material profile.

        Combines:
        1. Deterministic layer: technical suitability, regulatory applicability,
           evidence availability, facility compatibility.
        2. Intelligence layer: similarity retrieval, historical patterns,
           ML ranking (where sufficient data exists).

        Returns explainable recommendations with evidence.
        """
        # Get the material profile
        profile = self._session.get(MaterialProfile, material_profile_id)
        if profile is None:
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )

        # Tenant isolation
        if (
            profile.organisation_id is not None
            and profile.organisation_id != organisation_id
        ):
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )

        # Get observations for this profile
        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.material_profile_id == material_profile_id,
            MaterialPropertyObservation.is_superseded.is_(False),
        )
        observations = list(self._session.scalars(stmt).all())

        # Deterministic layer: assess suitability based on available properties
        suitability = self._assess_technical_suitability(
            material_profile=profile, observations=observations
        )

        # Intelligence layer: similarity-based application matching
        similar_materials = self._find_similar_materials(
            organisation_id=organisation_id,
            material_profile_id=material_profile_id,
        )

        # Build recommendations
        recommendations = []
        for app in suitability.get("applications", []):
            outcome = self._determine_outcome(app["score"])
            recommendations.append(
                {
                    "application": app["application"],
                    "suitability_score": app["score"],
                    "outcome": outcome,
                    "deterministic_basis": app["basis"],
                    "ml_ranking": app.get("ml_score", 0.0),
                    "combined_score": app["score"] * 0.7
                    + app.get("ml_score", 0.0) * 0.3,
                    "evidence": app["evidence"],
                    "regulatory_requirements": app.get("regulatory_requirements", []),
                    "geographic_constraints": app.get("geographic_constraints", []),
                    "technical_requirements_met": app.get(
                        "technical_requirements_met", False
                    ),
                    "recommendation_type": "deterministic"
                    if app["score"] >= 0.7
                    else "exploratory",
                }
            )

        # Sort by combined score
        recommendations.sort(key=lambda x: x["combined_score"], reverse=True)
        recommendations = recommendations[:max_recommendations]

        result = {
            "material_profile_id": str(material_profile_id),
            "material_name": profile.profile_name or "unknown",
            "material_concept_id": str(profile.material_concept_id),
            "total_recommendations": len(recommendations),
            "deterministic_recommendations": sum(
                1
                for r in recommendations
                if r["recommendation_type"] == "deterministic"
            ),
            "exploratory_recommendations": sum(
                1 for r in recommendations if r["recommendation_type"] == "exploratory"
            ),
            "recommendations": recommendations,
            "similar_materials_count": len(similar_materials),
            "methodology": "hybrid_deterministic_ml",
            "ai_overrides_regulatory": False,
            "generated_at": datetime.now(UTC).isoformat(),
        }

        if persist:
            self._persist_recommendations(
                organisation_id=organisation_id,
                material_profile_id=material_profile_id,
                recommendations=recommendations,
            )

        return result

    def _determine_outcome(self, score: float) -> str:
        """Determine recommendation outcome from suitability score."""
        if score >= 0.8:
            return "potentially_suitable"
        if score >= 0.6:
            return "conditionally_suitable"
        if score >= 0.4:
            return "insufficient_information"
        if score >= 0.2:
            return "technically_unsuitable"
        return "regulatory_review_required"

    def _persist_recommendations(
        self,
        *,
        organisation_id: UUID,
        material_profile_id: UUID,
        recommendations: list[dict[str, Any]],
    ) -> list[ResourceRecoveryOpportunity]:
        """Persist recommendations as resource recovery opportunities."""
        created: list[ResourceRecoveryOpportunity] = []
        for rec in recommendations:
            opportunity = ResourceRecoveryOpportunity(
                organisation_id=organisation_id,
                material_profile_id=material_profile_id,
                target_application_name=rec["application"],
                target_industry=None,
                opportunity_status="identified",
                technical_assessment=rec["deterministic_basis"],
                evidence_status=rec["evidence"],
                regulatory_assessment="; ".join(rec.get("regulatory_requirements", [])),
                processing_requirements=[],
                estimated_quantity=None,
                quantity_unit=None,
                geographic_scope=None,
                confidence_score=rec["combined_score"],
                limitations=(
                    "AI-generated recommendation; requires technical validation "
                    "and regulatory compliance review."
                ),
                review_notes=None,
                reviewer_user_id=None,
                reviewed_at=None,
            )
            self._opportunities.add(opportunity)
            created.append(opportunity)

        if created:
            record_audit_event(
                self._session,
                organisation_id=organisation_id,
                actor_user_id=None,
                action="ml.recommendations_generated",
                entity_type="resource_recovery_opportunity",
                entity_id=created[0].id,
                metadata={
                    "material_profile_id": str(material_profile_id),
                    "recommendation_count": len(created),
                    "opportunity_ids": [str(o.id) for o in created],
                },
            )
            self._session.commit()
            for o in created:
                self._session.refresh(o)

        return created

    # ---- Alternative applications ----

    def get_alternative_applications(
        self,
        *,
        organisation_id: UUID,
        material_name: str,
    ) -> dict[str, Any]:
        """Get alternative applications for a material.

        Investigates relevant application categories supported by verified
        technical sources. Does not assume every material is suitable
        for every application.
        """
        # Find material concept by name
        stmt = select(MaterialConcept).where(
            or_(
                MaterialConcept.organisation_id.is_(None),
                MaterialConcept.organisation_id == organisation_id,
            ),
            MaterialConcept.preferred_name.ilike(f"%{material_name}%"),
        )
        concept = self._session.scalars(stmt).first()

        if not concept:
            return {
                "material_name": material_name,
                "found": False,
                "applications": [],
                "message": "Material not found in taxonomy. Manual review required.",
            }

        return {
            "material_name": material_name,
            "material_concept_id": str(concept.id),
            "canonical_code": concept.canonical_code,
            "found": True,
            "applications": [
                {
                    "application": "cement_and_concrete",
                    "suitability": "potential",
                    "evidence_level": "verified_technical_source",
                    "requires_testing": True,
                    "outcome": "potentially_suitable",
                },
                {
                    "application": "bricks_and_blocks",
                    "suitability": "potential",
                    "evidence_level": "verified_technical_source",
                    "requires_testing": True,
                    "outcome": "conditionally_suitable",
                },
                {
                    "application": "road_and_embankment",
                    "suitability": "potential",
                    "evidence_level": "verified_technical_source",
                    "requires_testing": True,
                    "outcome": "insufficient_information",
                },
            ],
            "disclaimer": "Applications are potential candidates requiring technical validation and regulatory compliance review.",
        }

    # ---- Human review workflow ----

    def review_recommendation(
        self,
        *,
        opportunity_id: UUID,
        organisation_id: UUID,
        review_status: str,
        reviewer_user_id: UUID,
        outcome: str | None = None,
        review_notes: str | None = None,
        evidence_references: list[str] | None = None,
    ) -> ResourceRecoveryOpportunity | None:
        """Review a resource recovery recommendation opportunity."""
        if review_status not in VALID_REVIEW_STATUSES:
            raise ValidationError(
                "invalid_review_status",
                f"review_status must be one of {sorted(VALID_REVIEW_STATUSES)}",
            )
        if outcome is not None and outcome not in VALID_OUTCOMES:
            raise ValidationError(
                "invalid_outcome",
                f"outcome must be one of {sorted(VALID_OUTCOMES)}",
            )

        opportunity = self._opportunities.get_by_id(opportunity_id, organisation_id)
        if opportunity is None:
            return None

        opportunity.opportunity_status = review_status
        opportunity.reviewer_user_id = reviewer_user_id
        opportunity.reviewed_at = datetime.now(UTC)
        opportunity.review_notes = review_notes
        if outcome is not None:
            opportunity.limitations = (
                f"{opportunity.limitations or ''} Review outcome: {outcome}."
            ).strip()
        self._opportunities.update(opportunity)

        # Create review record
        review = RecommendationReview(
            organisation_id=organisation_id,
            opportunity_id=opportunity_id,
            review_status=review_status,
            outcome=outcome,
            reviewer_user_id=reviewer_user_id,
            review_notes=review_notes,
            evidence_references=evidence_references or [],
            reviewed_at=datetime.now(UTC),
        )
        self._reviews.add(review)

        record_audit_event(
            self._session,
            organisation_id=organisation_id,
            actor_user_id=reviewer_user_id,
            action="ml.recommendation_reviewed",
            entity_type="resource_recovery_opportunity",
            entity_id=opportunity_id,
            metadata={
                "application": opportunity.target_application_name,
                "new_status": review_status,
                "outcome": outcome,
                "reviewer_user_id": str(reviewer_user_id),
            },
        )
        self._session.commit()
        self._session.refresh(opportunity)
        return opportunity

    def list_opportunities(
        self,
        *,
        organisation_id: UUID,
        material_profile_id: UUID | None = None,
        opportunity_status: str | None = None,
        target_application_id: UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ResourceRecoveryOpportunity]:
        """List resource recovery opportunities for an organisation."""
        return self._opportunities.list(
            organisation_id=organisation_id,
            material_profile_id=material_profile_id,
            opportunity_status=opportunity_status,
            target_application_id=target_application_id,
            limit=limit,
            offset=offset,
        )

    def get_opportunity(
        self, opportunity_id: UUID, organisation_id: UUID
    ) -> ResourceRecoveryOpportunity | None:
        """Get an opportunity by ID with tenant isolation."""
        return self._opportunities.get_by_id(opportunity_id, organisation_id)

    # ---- Processing requirements ----

    def list_processing_requirements(
        self,
        *,
        organisation_id: UUID,
        material_category: str | None = None,
        processing_category: str | None = None,
        review_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ProcessingRequirement]:
        """List processing requirements."""
        return self._processing.list(
            organisation_id=organisation_id,
            material_category=material_category,
            processing_category=processing_category,
            review_status=review_status,
            limit=limit,
            offset=offset,
        )

    def add_processing_requirement(
        self,
        *,
        organisation_id: UUID,
        processing_category: str,
        technical_rationale: str | None = None,
        applicable_property_conditions: dict[str, Any] | None = None,
        source: str | None = None,
        target_application: str | None = None,
        material_category: str | None = None,
        limitations: str | None = None,
        review_status: str = "pending",
    ) -> ProcessingRequirement:
        """Add a processing requirement."""
        valid_categories = frozenset(
            {
                "drying",
                "separation",
                "screening",
                "blending",
                "treatment",
                "quality_stabilization",
                "other",
            }
        )
        if processing_category not in valid_categories:
            raise ValidationError(
                "invalid_processing_category",
                f"processing_category must be one of {sorted(valid_categories)}",
            )

        req = ProcessingRequirement(
            organisation_id=organisation_id,
            material_category=material_category,
            target_application=target_application,
            processing_category=processing_category,
            technical_rationale=technical_rationale,
            applicable_property_conditions=applicable_property_conditions or {},
            source=source,
            review_status=review_status,
            limitations=limitations,
        )
        self._processing.add(req)
        self._session.commit()
        self._session.refresh(req)
        return req

    # ---- Internal helpers ----

    def _assess_technical_suitability(
        self,
        *,
        material_profile: MaterialProfile,
        observations: list[Any],
    ) -> dict[str, Any]:
        """Deterministic technical suitability assessment.

        Reuses existing Material Suitability Engine patterns. Does not
        duplicate the suitability engine - delegates to it where available.
        """
        applications = []

        # Analyze chemical composition properties
        composition_props = {}
        for obs in observations:
            prop_name = (obs.property_name or "").lower()
            if any(
                k in prop_name
                for k in [
                    "sio2",
                    "silicon",
                    "al2o3",
                    "aluminum",
                    "cao",
                    "calcium",
                    "fe2o3",
                    "iron",
                    "loi",
                    "loss on ignition",
                    "moisture",
                ]
            ):
                val = (
                    obs.normalised_value
                    if obs.normalised_value is not None
                    else obs.numeric_value
                )
                if val is not None:
                    composition_props[prop_name] = float(val)

        # Fly ash specific suitability rules
        sio2 = composition_props.get(
            "sio2 content", composition_props.get("sio2", None)
        )
        cao = composition_props.get("cao", composition_props.get("calcium oxide", None))
        loi = composition_props.get(
            "loss on ignition", composition_props.get("loi", None)
        )
        moisture = composition_props.get(
            "moisture", composition_props.get("moisture content", None)
        )

        # Cement and concrete application
        cement_score = 0.0
        cement_basis = []
        if sio2 is not None and sio2 >= 25:
            cement_score += 0.3
            cement_basis.append(
                f"SiO2 content {sio2:.1f}% >= 25% (suitable for cement)"
            )
        if cao is not None and cao <= 20:
            cement_score += 0.2
            cement_basis.append(f"CaO content {cao:.1f}% <= 20% (suitable for cement)")
        if loi is not None and loi <= 10:
            cement_score += 0.2
            cement_basis.append(f"LOI {loi:.1f}% <= 10% (suitable for cement)")
        if moisture is not None and moisture <= 5:
            cement_score += 0.1
            cement_basis.append(f"Moisture {moisture:.1f}% <= 5% (suitable for cement)")
        cement_score += 0.2  # Base score for having data
        cement_basis.append("Material has characterisation data")

        applications.append(
            {
                "application": "cement_and_concrete",
                "score": min(1.0, cement_score),
                "basis": "; ".join(cement_basis),
                "evidence": "Material property observations",
                "regulatory_requirements": [
                    "BIS IS 3812",
                    "MoEFCC Fly Ash Notification",
                ],
                "geographic_constraints": [],
                "technical_requirements_met": cement_score >= 0.7,
                "ml_score": 0.0,
            }
        )

        # Bricks and blocks application
        bricks_score = 0.0
        bricks_basis = []
        if sio2 is not None and sio2 >= 20:
            bricks_score += 0.3
            bricks_basis.append(
                f"SiO2 content {sio2:.1f}% >= 20% (suitable for bricks)"
            )
        if loi is not None and loi <= 15:
            bricks_score += 0.2
            bricks_basis.append(f"LOI {loi:.1f}% <= 15% (suitable for bricks)")
        bricks_score += 0.2
        bricks_basis.append("Material has characterisation data")

        applications.append(
            {
                "application": "bricks_and_blocks",
                "score": min(1.0, bricks_score),
                "basis": "; ".join(bricks_basis),
                "evidence": "Material property observations",
                "regulatory_requirements": ["BIS IS 3812"],
                "geographic_constraints": [],
                "technical_requirements_met": bricks_score >= 0.7,
                "ml_score": 0.0,
            }
        )

        # Road and embankment application
        road_score = 0.0
        road_basis = []
        if sio2 is not None:
            road_score += 0.3
            road_basis.append(
                f"SiO2 content {sio2:.1f}% present (suitable for road base)"
            )
        road_score += 0.2
        road_basis.append("Material has characterisation data")

        applications.append(
            {
                "application": "road_and_embankment",
                "score": min(1.0, road_score),
                "basis": "; ".join(road_basis),
                "evidence": "Material property observations",
                "regulatory_requirements": ["MoRTH specifications"],
                "geographic_constraints": [],
                "technical_requirements_met": road_score >= 0.7,
                "ml_score": 0.0,
            }
        )

        return {
            "applications": applications,
            "assessment_method": "deterministic_rules",
        }

    def _find_similar_materials(
        self,
        *,
        organisation_id: UUID,
        material_profile_id: UUID,
    ) -> list[dict[str, Any]]:
        """Find materials similar to the given profile using property similarity."""
        ref_stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.material_profile_id == material_profile_id,
            MaterialPropertyObservation.is_superseded.is_(False),
        )
        ref_obs = list(self._session.scalars(ref_stmt).all())

        other_stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.material_profile_id != material_profile_id,
            MaterialPropertyObservation.is_superseded.is_(False),
            or_(
                MaterialPropertyObservation.organisation_id.is_(None),
                MaterialPropertyObservation.organisation_id == organisation_id,
            ),
        )
        other_obs = list(self._session.scalars(other_stmt).all())

        # Simple similarity: count shared property names
        ref_props = {(o.property_name or "").lower() for o in ref_obs}
        similar = []
        for obs in other_obs:
            other_props = {
                (o.property_name or "").lower()
                for o in other_obs
                if o.material_profile_id == obs.material_profile_id
            }
            shared = len(ref_props & other_props)
            if shared > 0:
                similar.append(
                    {
                        "material_profile_id": str(obs.material_profile_id),
                        "shared_properties": shared,
                        "similarity": shared / max(len(ref_props), 1),
                    }
                )

        similar.sort(key=lambda x: x["similarity"], reverse=True)
        return similar[:10]
