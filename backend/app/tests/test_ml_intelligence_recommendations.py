"""Tests for Phase 9D resource recovery intelligence."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.core.exceptions import NotFoundError
from app.models.material_concept import MaterialConcept
from app.models.material_profile import MaterialProfile
from app.models.material_property_observation import MaterialPropertyObservation
from app.models.property_definition import PropertyDefinition
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.recommendation_service import (
    RecommendationService,
)


class TestRecommendations:
    """Tests for resource recovery recommendations."""

    def test_recommendations_nonexistent_profile(
        self,
        db_session,
        organisation_id,
    ):
        """Recommendations for nonexistent profile raise NotFoundError."""
        ds = DatasetService(db_session)
        service = RecommendationService(db_session, ds)

        with pytest.raises(NotFoundError):
            service.get_material_to_application_recommendations(
                organisation_id=organisation_id,
                material_profile_id=uuid4(),
            )

    def test_alternative_applications_unknown_material(
        self,
        db_session,
        organisation_id,
    ):
        """Alternative applications for unknown material returns not found."""
        ds = DatasetService(db_session)
        service = RecommendationService(db_session, ds)

        result = service.get_alternative_applications(
            organisation_id=organisation_id,
            material_name="Nonexistent Material ABC",
        )
        assert result["found"] is False
        assert result["applications"] == []

    def test_recommendations_with_profile(
        self,
        db_session,
        organisation_id,
    ):
        """Recommendations work with a material profile and observations."""
        # Create material concept
        concept = MaterialConcept(
            canonical_code="FLY-ASH-001",
            preferred_name="Fly Ash",
            ontology_version="1.0",
            lifecycle_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(concept)
        db_session.flush()

        # Create property definition
        prop_def = PropertyDefinition(
            property_code="SIO2-CONTENT",
            preferred_name="SiO2 Content",
            property_category="chemical",
            data_type="NUMERIC",
            canonical_unit="percentage",
            measurement_dimension="ratio",
            ontology_version="1.0",
        )
        db_session.add(prop_def)
        db_session.flush()

        # Create material profile
        profile = MaterialProfile(
            material_concept_id=concept.id,
            profile_type="ORGANISATION",
            profile_name="Test Fly Ash Profile",
            profile_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(profile)
        db_session.flush()

        # Create observation with high SiO2 content
        obs = MaterialPropertyObservation(
            material_profile_id=profile.id,
            material_concept_id=concept.id,
            property_definition_id=prop_def.id,
            property_name="SiO2 Content",
            canonical_property="sio2 content",
            raw_value="35.0",
            numeric_value=35.0,
            normalised_value=35.0,
            raw_unit="%",
            canonical_unit="%",
            measurement_method="XRF",
            test_standard="IS 1234",
            observation_status="VERIFIED",
            observed_at=datetime.now(UTC),
            organisation_id=organisation_id,
        )
        db_session.add(obs)
        db_session.commit()

        ds = DatasetService(db_session)
        service = RecommendationService(db_session, ds)

        result = service.get_material_to_application_recommendations(
            organisation_id=organisation_id,
            material_profile_id=profile.id,
            max_recommendations=10,
        )

        assert result["material_profile_id"] == str(profile.id)
        assert result["material_name"] == "Test Fly Ash Profile"
        assert result["total_recommendations"] >= 1
        assert "recommendations" in result
        assert "methodology" in result
        assert result["methodology"] == "hybrid_deterministic_ml"
        assert result["ai_overrides_regulatory"] is False

    def test_list_and_get_opportunity(
        self,
        db_session,
        organisation_id,
    ):
        """Listing and getting opportunities works."""
        from app.modules.ml_intelligence.models.resource_recovery import (
            ResourceRecoveryOpportunity,
        )

        # Create a real material profile
        concept = MaterialConcept(
            canonical_code="LIST-TEST",
            preferred_name="List Test Material",
            ontology_version="1.0",
            lifecycle_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(concept)
        db_session.flush()

        profile = MaterialProfile(
            material_concept_id=concept.id,
            profile_type="ORGANISATION",
            profile_name="List Test Profile",
            profile_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(profile)
        db_session.flush()

        opportunity = ResourceRecoveryOpportunity(
            organisation_id=organisation_id,
            material_profile_id=profile.id,
            target_application_name="Cement and Concrete",
            target_industry="Construction",
            opportunity_status="identified",
            technical_assessment="High SiO2 content suitable for cement",
            evidence_status="Verified observations",
            regulatory_assessment="BIS IS 3812",
            processing_requirements=[],
            confidence_score=0.85,
        )
        db_session.add(opportunity)
        db_session.commit()

        ds = DatasetService(db_session)
        service = RecommendationService(db_session, ds)

        # List opportunities
        opportunities = service.list_opportunities(
            organisation_id=organisation_id,
            limit=10,
            offset=0,
        )
        assert len(opportunities) >= 1

        # Get specific opportunity
        retrieved = service.get_opportunity(opportunity.id, organisation_id)
        assert retrieved is not None
        assert retrieved.target_application_name == "Cement and Concrete"
        assert retrieved.opportunity_status == "identified"

    def test_opportunity_tenant_isolation(
        self,
        db_session,
        organisation_id,
    ):
        """Opportunities are tenant-isolated."""
        from app.modules.ml_intelligence.models.resource_recovery import (
            ResourceRecoveryOpportunity,
        )

        # Create a real material profile
        concept = MaterialConcept(
            canonical_code="ISOLATION-TEST",
            preferred_name="Isolation Test Material",
            ontology_version="1.0",
            lifecycle_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(concept)
        db_session.flush()

        profile = MaterialProfile(
            material_concept_id=concept.id,
            profile_type="ORGANISATION",
            profile_name="Isolation Test Profile",
            profile_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(profile)
        db_session.flush()

        opportunity = ResourceRecoveryOpportunity(
            organisation_id=organisation_id,
            material_profile_id=profile.id,
            target_application_name="Tenant Test",
            opportunity_status="identified",
        )
        db_session.add(opportunity)
        db_session.commit()

        # Try to access with a different organisation ID
        other_org_id = uuid4()
        ds = DatasetService(db_session)
        service = RecommendationService(db_session, ds)

        retrieved = service.get_opportunity(opportunity.id, other_org_id)
        assert retrieved is None

    def test_review_recommendation(
        self,
        db_session,
        organisation_id,
        register_organisation,
    ):
        """Reviewing a recommendation works."""
        from app.modules.ml_intelligence.models.resource_recovery import (
            ResourceRecoveryOpportunity,
        )

        # Create a real material profile
        concept = MaterialConcept(
            canonical_code="REVIEW-TEST",
            preferred_name="Review Test Material",
            ontology_version="1.0",
            lifecycle_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(concept)
        db_session.flush()

        profile = MaterialProfile(
            material_concept_id=concept.id,
            profile_type="ORGANISATION",
            profile_name="Review Test Profile",
            profile_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(profile)
        db_session.flush()

        opportunity = ResourceRecoveryOpportunity(
            organisation_id=organisation_id,
            material_profile_id=profile.id,
            target_application_name="Review Test",
            opportunity_status="identified",
        )
        db_session.add(opportunity)
        db_session.commit()

        # Create a real user
        org_resp = register_organisation(
            email="reviewer@example.com",
            full_name="Reviewer User",
        )
        reviewer_user_id = org_resp["user"]["id"]
        from app.db.tenant import set_tenant_context

        # Restore the tenant context of the opportunity's organisation after the
        # registration request switched the shared session to the new org.
        set_tenant_context(db_session, organisation_id)

        ds = DatasetService(db_session)
        service = RecommendationService(db_session, ds)

        reviewed = service.review_recommendation(
            opportunity_id=opportunity.id,
            organisation_id=organisation_id,
            review_status="under_review",
            reviewer_user_id=reviewer_user_id,
            outcome="potentially_suitable",
            review_notes="Looks promising",
        )
        assert reviewed is not None
        assert reviewed.opportunity_status == "under_review"
        assert reviewed.review_notes == "Looks promising"

    def test_add_processing_requirement(
        self,
        db_session,
        organisation_id,
    ):
        """Adding a processing requirement works."""
        ds = DatasetService(db_session)
        service = RecommendationService(db_session, ds)

        req = service.add_processing_requirement(
            organisation_id=organisation_id,
            processing_category="drying",
            technical_rationale="Reduce moisture content for cement application",
            applicable_property_conditions={"moisture": {"max": 5.0, "unit": "%"}},
            source="BIS IS 3812",
            target_application="cement_and_concrete",
            material_category="fly_ash",
            review_status="pending",
        )

        assert req is not None
        assert req.processing_category == "drying"
        assert req.review_status == "pending"

        # List processing requirements
        reqs = service.list_processing_requirements(
            organisation_id=organisation_id,
            processing_category="drying",
        )
        assert len(reqs) >= 1

    def test_recommendation_uses_outcome(
        self,
        db_session,
        organisation_id,
    ):
        """Recommendations include outcome classification."""
        concept = MaterialConcept(
            canonical_code="OUTCOME-TEST",
            preferred_name="Outcome Test Material",
            ontology_version="1.0",
            lifecycle_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(concept)
        db_session.flush()

        profile = MaterialProfile(
            material_concept_id=concept.id,
            profile_type="ORGANISATION",
            profile_name="Outcome Test Profile",
            profile_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(profile)
        db_session.flush()

        ds = DatasetService(db_session)
        service = RecommendationService(db_session, ds)

        result = service.get_material_to_application_recommendations(
            organisation_id=organisation_id,
            material_profile_id=profile.id,
        )

        for rec in result["recommendations"]:
            assert "outcome" in rec
            assert rec["outcome"] in (
                "potentially_suitable",
                "conditionally_suitable",
                "insufficient_information",
                "technically_unsuitable",
                "regulatory_review_required",
            )
