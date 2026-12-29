"""Phase 4: Deterministic, engineer-approved sample-case matching tests.

Sample case (fly ash for cement blending):
  - Buyer "Cement Works" has a published demand for 1000 t fly ash delivered to
    Pune within 30 days, requiring an approved ENVIRONMENTAL_PERMIT and SIO2
    between 50% and 70%.
  - Supplier A (Nagpur, ~300 km straight-line) is verified, permitted, has a
    verified SIO2=62% observation with an active evidence grant to the buyer,
    and offers INR 2,500/t fixed.
  - Supplier B (Mumbai, ~160 km straight-line) is verified, permitted,
    evidenced and offers INR 3,100/t fixed.
  - Supplier C is unverified, lacks the mandatory permit, has SIO2=12%
    (outside bounds), and has no evidence grant to the buyer.

No LLM is involved; all outcomes are asserted deterministically.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.listing import (
    DemandListing,
    ListingStatus,
    SupplyListing,
)
from app.models.matching import (
    DeliveryLocation,
    MatchCostAssumptionProfile,
    MatchDecisionType,
)
from app.models.user import UserRole
from app.tests.conftest import TEST_PASSWORD

COST_ASSUMPTIONS = {
    "currency": "INR",
    "freight_rate_per_tonne_km": "2.0000",
    "handling_cost_per_tonne": "120.00",
    "tax_rate_percent": "5.00",
    "supplier_contribution_per_tonne": "25.00",
    "supplier_contribution_confirmed": False,
}


from app.db.tenant import set_tenant_context

def _register_verified_org(
    client: TestClient,
    db_session: Session,
    *,
    email: str,
    organisation_name: str,
    role: UserRole = UserRole.OPERATOR,
    verified: bool = True,
) -> dict[str, Any]:
    from app.models.organisation import Organisation
    from app.models.user import User

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": TEST_PASSWORD,
            "full_name": "Engineer",
            "organisation_name": organisation_name,
        },
    )
    assert response.status_code == 201, response.text
    user_data = response.json()
    user = db_session.get(User, UUID(user_data["id"]))
    assert user is not None
    user.role = role
    org = db_session.get(Organisation, UUID(user_data["organisation_id"]))
    assert org is not None
    if verified:
        org.verification_status = "VERIFIED"
    db_session.commit()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    return {
        "user": user_data,
        "organisation_id": user_data["organisation_id"],
        "headers": {"Authorization": f"Bearer {token}"},
    }


def _create_facility(
    db_session: Session,
    organisation_id: UUID,
    *,
    name: str,
    latitude: float,
    longitude: float,
    verified: bool = True,
) -> Any:
    from app.modules.knowledge_graph.models.facility import Facility

    set_tenant_context(db_session, organisation_id)
    facility = Facility(
        id=uuid4(),
        organisation_id=UUID(str(organisation_id)),
        name=name,
        facility_type="POWER_PLANT",
        industrial_sector="ENERGY",
        address=f"{name} Address",
        country="India",
        state="Maharashtra",
        city=name,
        latitude=latitude,
        longitude=longitude,
        status="ACTIVE",
        verification_status="VERIFIED" if verified else "UNVERIFIED",
        data_source="INDEPENDENTLY_VERIFIED" if verified else "USER_ENTERED",
    )
    db_session.add(facility)
    db_session.flush()
    return facility


def _create_permit(
    db_session: Session,
    *,
    organisation_id: UUID,
    facility_id: UUID,
    permit_type: str = "ENVIRONMENTAL_PERMIT",
    expiry: date | None = None,
) -> Any:
    from app.models.permit import Permit

    set_tenant_context(db_session, organisation_id)
    permit = Permit(
        id=uuid4(),
        organisation_id=UUID(str(organisation_id)),
        facility_id=UUID(str(facility_id)),
        permit_type=permit_type,
        permit_reference=f"PERMIT-{uuid4().hex[:8]}",
        issuing_authority="Maharashtra Pollution Control Board",
        issue_date=date.today() - timedelta(days=365),
        expiry_date=expiry or (date.today() + timedelta(days=365)),
        review_status="APPROVED",
    )
    db_session.add(permit)
    db_session.flush()
    return permit


def _create_evidenced_profile(
    db_session: Session,
    *,
    organisation_id: UUID,
    grantor_user_id: UUID,
    buyer_organisation_id: UUID,
    concept_id: UUID,
    definition_id: Any,
    sio2_value: float,
    grant_to_buyer: bool = True,
    grant_active: bool = True,
) -> tuple[Any, Any]:
    from app.models.evidence_access_grant import EvidenceAccessGrant
    from app.models.material_profile import MaterialProfile
    from app.models.material_property_observation import MaterialPropertyObservation

    set_tenant_context(db_session, organisation_id)
    profile = MaterialProfile(
        id=uuid4(),
        material_concept_id=UUID(str(concept_id)),
        organisation_id=UUID(str(organisation_id)),
        profile_type="ORGANISATION",
        profile_name=f"Fly Ash SIO2 {sio2_value}",
        profile_status="ACTIVE",
    )
    db_session.add(profile)
    db_session.flush()

    # Minimal real document -> extraction -> evidence provenance chain.
    doc_id = uuid4()
    result_id = uuid4()
    evidence_id = uuid4()
    sha = uuid4().hex + uuid4().hex
    db_session.execute(
        __import__("sqlalchemy").text(
            """
            INSERT INTO industrial_documents
                (id, organisation_id, uploaded_by, original_filename, storage_key,
                 mime_type, detected_format, file_extension, file_size_bytes, sha256_checksum)
            VALUES
                (:id, :org, :user_id, 'sio2-report.pdf', :storage_key,
                 'application/pdf', 'PDF', '.pdf', 1024, :sha)
            """
        ),
        {
            "id": doc_id,
            "org": UUID(str(organisation_id)),
            "user_id": UUID(str(grantor_user_id)),
            "storage_key": f"test/{doc_id}.pdf",
            "sha": sha,
        },
    )
    db_session.execute(
        __import__("sqlalchemy").text(
            """
            INSERT INTO extraction_results
                (id, organisation_id, document_id, extractor_version, extraction_version)
            VALUES (:id, :org, :doc, '1.0', '1.0')
            """
        ),
        {"id": result_id, "org": organisation_id, "doc": doc_id},
    )
    db_session.execute(
        __import__("sqlalchemy").text(
            """
            INSERT INTO evidence_records
                (id, organisation_id, document_id, extraction_result_id,
                 evidence_type, page_number, source_text)
            VALUES (:id, :org, :doc, :result, 'TEXT', 1, 'SIO2 measured by XRF')
            """
        ),
        {"id": evidence_id, "org": organisation_id, "doc": doc_id, "result": result_id},
    )
    db_session.flush()

    observation = MaterialPropertyObservation(
        id=uuid4(),
        material_profile_id=profile.id,
        material_concept_id=UUID(str(concept_id)),
        organisation_id=UUID(str(organisation_id)),
        property_definition_id=UUID(str(definition_id)),
        property_name="SIO2",
        canonical_property="SIO2",
        raw_value=str(sio2_value),
        numeric_value=sio2_value,
        normalised_value=sio2_value,
        raw_unit="%",
        canonical_unit="percentage",
        observed_at=datetime.now(UTC),
        observation_status="VERIFIED",
        source_type="LAB_REPORT",
        confidence_score=0.95,
        evidence_record_id=evidence_id,
        is_superseded=False,
    )
    db_session.add(observation)
    db_session.flush()

    grant = None
    if grant_to_buyer:
        grant = EvidenceAccessGrant(
            id=uuid4(),
            document_id=doc_id,
            grantee_organisation_id=UUID(str(buyer_organisation_id)),
            granted_by_user_id=UUID(str(grantor_user_id)),
            expires_at=datetime.now(UTC) + timedelta(days=30),
            revoked_at=None if grant_active else datetime.now(UTC),
        )
        db_session.add(grant)
        db_session.flush()
    return profile, observation, grant, evidence_id


def _create_supply_listing(
    db_session: Session,
    *,
    organisation_id: UUID,
    facility_id: UUID,
    profile_id: UUID,
    concept_id: UUID,
    asking_price: Decimal,
    quantity: Decimal = Decimal("2500.0000"),
    availability_date: date | None = None,
    grant_id: UUID | None = None,
) -> SupplyListing:
    set_tenant_context(db_session, organisation_id)
    listing = SupplyListing(
        id=uuid4(),
        organisation_id=UUID(str(organisation_id)),
        facility_id=UUID(str(facility_id)),
        material_profile_id=UUID(str(profile_id)),
        material_concept_id=UUID(str(concept_id)),
        available_quantity=quantity,
        quantity_unit="TONNE",
        minimum_order_quantity=Decimal("100.0000"),
        supply_frequency="MONTHLY",
        physical_form="POWDER",
        packaging="BULK",
        availability_date=availability_date or (date.today() + timedelta(days=5)),
        expected_recurring_availability=True,
        location="Maharashtra, India",
        pricing_type="FIXED",
        asking_price=asking_price,
        price_basis="PER_TONNE",
        currency="INR",
        listing_description="Fly ash for cement blending",
        supporting_evidence=(
            {"evidence_access_grant_ids": [str(grant_id)]} if grant_id else None
        ),
        status=ListingStatus.PUBLISHED.value,
    )
    db_session.add(listing)
    db_session.flush()
    return listing


def _build_sample_case(
    client: TestClient,
    db_session: Session,
    *,
    buyer_role: UserRole = UserRole.OPERATOR,
    supplier_a_price: Decimal = Decimal("2500.00"),
    supplier_b_price: Decimal = Decimal("3100.00"),
    supplier_a_sio2: float = 62.0,
    without_application: bool = False,
) -> dict[str, Any]:
    from app.models.industrial_application import (
        ApplicationRequirement,
        IndustrialApplication,
    )
    from app.models.material_concept import MaterialConcept
    from app.models.property_definition import PropertyDefinition

    buyer = _register_verified_org(
        client,
        db_session,
        email=f"buyer-{uuid4().hex[:8]}@example.com",
        organisation_name="Cement Works",
        role=buyer_role,
    )
    supplier_a = _register_verified_org(
        client,
        db_session,
        email=f"supplier-a-{uuid4().hex[:8]}@example.com",
        organisation_name="Nagpur Thermal plant",
    )
    supplier_b = _register_verified_org(
        client,
        db_session,
        email=f"supplier-b-{uuid4().hex[:8]}@example.com",
        organisation_name="Mumbai Thermal plant",
    )
    supplier_c = _register_verified_org(
        client,
        db_session,
        email=f"supplier-c-{uuid4().hex[:8]}@example.com",
        organisation_name="Unverified Trader",
        verified=False,
    )

    set_tenant_context(db_session, buyer["organisation_id"])
    concept = MaterialConcept(
        id=uuid4(),
        canonical_code=f"FLYASH-{uuid4().hex[:8]}",
        preferred_name="Fly Ash",
        ontology_version="1.0",
        lifecycle_status="ACTIVE",
    )
    db_session.add(concept)
    db_session.flush()
    definition = PropertyDefinition(
        id=uuid4(),
        property_code=f"SIO2-{uuid4().hex[:6]}",
        preferred_name="SIO2",
        property_category="chemical",
        data_type="NUMERIC",
        canonical_unit="percentage",
        measurement_dimension="ratio",
        ontology_version="1.0",
    )
    db_session.add(definition)
    db_session.flush()

    application = IndustrialApplication(
        id=uuid4(),
        application_code=f"CEMENT-{uuid4().hex[:6]}",
        preferred_name="Cement Blending",
        industrial_sector="CEMENT",
        scope="GLOBAL",
        is_active=True,
        ontology_version="1.0",
    )
    db_session.add(application)
    db_session.flush()
    requirement = ApplicationRequirement(
        id=uuid4(),
        application_id=application.id,
        requirement_code="SIO2_RANGE",
        preferred_name="Silica content",
        requirement_type="CHEMICAL_COMPOSITION",
        property_definition_id=definition.id,
        min_value=50.0,
        max_value=70.0,
        required_unit="percentage",
        is_mandatory=True,
    )
    db_session.add(requirement)
    db_session.flush()

    delivery = DeliveryLocation(
        id=uuid4(),
        organisation_id=UUID(str(buyer["organisation_id"])),
        name="Pune Cement Plant",
        city="Pune",
        country="India",
        latitude=18.5204,
        longitude=73.8567,
        is_active=True,
    )
    db_session.add(delivery)
    db_session.flush()

    demand = DemandListing(
        id=uuid4(),
        organisation_id=UUID(str(buyer["organisation_id"])),
        intended_application_id=None if without_application else application.id,
        material_concept_id=concept.id,
        required_quantity=Decimal("1000.0000"),
        minimum_quantity=Decimal("500.0000"),
        maximum_quantity=Decimal("1500.0000"),
        quantity_unit="TONNE",
        required_material_properties=[
            {
                "property_code": "SIO2",
                "min_value": 50,
                "max_value": 70,
                "unit": "percentage",
                "is_mandatory": True,
            }
        ],
        delivery_location="Pune Cement Plant",
        delivery_location_id=delivery.id,
        target_delivery_date=date.today() + timedelta(days=30),
        delivery_frequency="MONTHLY",
        currency="INR",
        required_permits_or_compliance=["ENVIRONMENTAL_PERMIT"],
        status=ListingStatus.PUBLISHED.value,
    )
    db_session.add(demand)
    db_session.flush()

    facility_a = _create_facility(
        db_session,
        supplier_a["organisation_id"],
        name="Nagpur",
        latitude=21.1458,
        longitude=79.0882,
    )
    facility_b = _create_facility(
        db_session,
        supplier_b["organisation_id"],
        name="Mumbai",
        latitude=19.0760,
        longitude=72.8777,
    )
    facility_c = _create_facility(
        db_session,
        supplier_c["organisation_id"],
        name="Unknown Yard",
        latitude=18.5204,
        longitude=73.8567,
        verified=False,
    )
    _create_permit(
        db_session,
        organisation_id=supplier_a["organisation_id"],
        facility_id=facility_a.id,
    )
    _create_permit(
        db_session,
        organisation_id=supplier_b["organisation_id"],
        facility_id=facility_b.id,
    )
    # Supplier C has no valid permit.

    profile_a, obs_a, grant_a, _ = _create_evidenced_profile(
        db_session,
        organisation_id=supplier_a["organisation_id"],
        grantor_user_id=UUID(supplier_a["user"]["id"]),
        buyer_organisation_id=UUID(buyer["organisation_id"]),
        concept_id=concept.id,
        definition_id=definition.id,
        sio2_value=supplier_a_sio2,
    )
    profile_b, obs_b, grant_b, _ = _create_evidenced_profile(
        db_session,
        organisation_id=supplier_b["organisation_id"],
        grantor_user_id=UUID(supplier_b["user"]["id"]),
        buyer_organisation_id=UUID(buyer["organisation_id"]),
        concept_id=concept.id,
        definition_id=definition.id,
        sio2_value=64.0,
    )
    profile_c, obs_c, grant_c, _ = _create_evidenced_profile(
        db_session,
        organisation_id=supplier_c["organisation_id"],
        grantor_user_id=UUID(supplier_c["user"]["id"]),
        buyer_organisation_id=UUID(buyer["organisation_id"]),
        concept_id=concept.id,
        definition_id=definition.id,
        sio2_value=12.0,
        grant_to_buyer=False,
    )

    listing_a = _create_supply_listing(
        db_session,
        organisation_id=supplier_a["organisation_id"],
        facility_id=facility_a.id,
        profile_id=profile_a.id,
        concept_id=concept.id,
        asking_price=supplier_a_price,
        grant_id=grant_a.id,
    )
    listing_b = _create_supply_listing(
        db_session,
        organisation_id=supplier_b["organisation_id"],
        facility_id=facility_b.id,
        profile_id=profile_b.id,
        concept_id=concept.id,
        asking_price=supplier_b_price,
        grant_id=grant_b.id,
    )
    listing_c = _create_supply_listing(
        db_session,
        organisation_id=supplier_c["organisation_id"],
        facility_id=facility_c.id,
        profile_id=profile_c.id,
        concept_id=concept.id,
        asking_price=Decimal("1500.00"),
    )
    db_session.commit()

    return {
        "buyer": buyer,
        "supplier_a": supplier_a,
        "supplier_b": supplier_b,
        "supplier_c": supplier_c,
        "concept": concept,
        "definition": definition,
        "application": application,
        "requirement": requirement,
        "delivery": delivery,
        "demand": demand,
        "facilities": {"a": facility_a, "b": facility_b, "c": facility_c},
        "profiles": {"a": profile_a, "b": profile_b, "c": profile_c},
        "observations": {"a": obs_a, "b": obs_b, "c": obs_c},
        "grants": {"a": grant_a, "b": grant_b, "c": grant_c},
        "listings": {"a": listing_a, "b": listing_b, "c": listing_c},
    }


# ---------------------------------------------------------------------------
# Sample-case integration tests
# ---------------------------------------------------------------------------


def test_phase4_sample_case_eligible_ranking_cost_geospatial_and_explanations(
    client: TestClient, db_session: Session
) -> None:
    case = _build_sample_case(client, db_session)

    set_tenant_context(db_session, case["buyer"]["organisation_id"])
    profile = MatchCostAssumptionProfile(
        id=uuid4(),
        organisation_id=UUID(str(case["buyer"]["organisation_id"])),
        name="Standard Freight & Handling",
        currency="INR",
        freight_rate_per_tonne_km=Decimal("2.0000"),
        handling_cost_per_tonne=Decimal("120.00"),
        tax_rate_percent=Decimal("5.00"),
        supplier_contribution_per_tonne=Decimal("25.00"),
        created_by_user_id=UUID(case["buyer"]["user"]["id"]),
        is_active=True,
    )
    db_session.add(profile)
    db_session.commit()

    response = client.post(
        "/api/v1/matches/run",
        headers=case["buyer"]["headers"],
        json={
            "perspective": "BUYER",
            "demand_listing_id": str(case["demand"].id),
            "cost_assumption_profile_id": str(profile.id),
        },
    )
    assert response.status_code == 201, response.text
    run = response.json()
    assert run["candidates_evaluated"] == 3
    assert run["eligible_count"] == 2
    assert run["ineligible_count"] == 1
    assert run["review_required_count"] == 0
    assert run["scoring_config_version"] == "phase4.default.v1"
    assert run["match_version"] == "4.0.0"

    results = run["results"]
    eligible = [r for r in results if r["eligibility_status"] == "ELIGIBLE"]
    ineligible = [r for r in results if r["eligibility_status"] == "INELIGIBLE"]
    assert len(eligible) == 2 and len(ineligible) == 1
    assert [r["rank"] for r in eligible] == [1, 2]
    assert all(r["rank"] is None and r["ranking_score"] is None for r in ineligible)
    assert all(r["ranking_components"] is None for r in ineligible)

    # Documented min-max normalisation within the eligible cohort: Mumbai (B) is
    # both closer and cheaper delivered (freight dominates), so it ranks first;
    # Nagpur (A) scores zero on cost and distance components.
    by_id = {r["supply_listing_id"]: r for r in eligible}
    a = by_id[str(case["listings"]["a"].id)]
    b = by_id[str(case["listings"]["b"].id)]
    assert b["rank"] == 1 and a["rank"] == 2
    assert Decimal(str(b["ranking_score"])) > Decimal(str(a["ranking_score"]))
    a_cost = a["ranking_components"]["components"]["cost"]
    b_cost = b["ranking_components"]["components"]["cost"]
    a_dist = a["ranking_components"]["components"]["distance"]
    b_dist = b["ranking_components"]["components"]["distance"]
    assert b_cost["normalised_score"] == 1.0 and a_cost["normalised_score"] == 0.0
    assert b_dist["normalised_score"] == 1.0 and a_dist["normalised_score"] == 0.0
    assert a_cost["explanation"].startswith("Min-max normalised delivered cost")
    assert b_dist["explanation"].startswith(
        "Min-max normalised PostGIS straight-line distance"
    )

    for item in eligible:
        components = item["ranking_components"]
        assert components["config_version"] == "phase4.default.v1"
        assert set(components["components"]) == {
            "evidence",
            "quality",
            "cost",
            "distance",
            "quantity",
            "timing",
            "delivery_constraints",
        }
        weighted = sum(
            c["weighted_points"]
            for c in components["components"].values()
            if c["weighted_points"] is not None
        )
        assert abs(weighted - float(item["ranking_score"])) < 0.05
        assert item["positive_reasons"] and item["evidence_inspector"]
        assert item["assessment_version"]
        assert item["generated_at"]

        # Module D: each delivered-cost component stored separately & formula exact.
        cost = item["delivered_cost"]
        assert cost["status"] == "COMPLETE"
        assert cost["confidence"] == "ESTIMATED"
        assert "material_cost" in cost["confirmed_components"]
        assert "freight" in cost["estimated_components"]
        assert Decimal(str(cost["material_cost"])) + Decimal(
            str(cost["freight"])
        ) + Decimal(str(cost["handling"])) + Decimal(str(cost["taxes"])) - Decimal(
            str(cost["supplier_contribution"])
        ) == Decimal(str(cost["delivered_cost_total"]))
        assert cost["currency"] == "INR" and cost["price_basis"] == "PER_TONNE"
        assert cost["estimate_timestamp"] and cost["assumptions_snapshot"]

        # Module H: straight-line PostGIS distance is explicitly labelled.
        distance = item["distance_estimate"]
        assert distance["method"] == "POSTGIS_STRAIGHT_LINE"
        assert distance["is_freight_route_distance"] is False
        assert distance["road_distance_km"] is None
        assert distance["travel_time_minutes"] is None
        assert "Straight-line" in distance["label"]
        assert distance["distance_km"] > 0

    # Module A/B: ineligible candidate excluded with all failure reasons visible.
    failed = ineligible[0]
    assert failed["supply_listing_id"] == str(case["listings"]["c"].id)
    failed_text = " ".join(failed["negative_reasons"])
    assert "not active and verified" in failed_text
    assert "Missing or invalid mandatory permits" in failed_text
    assert "not satisfied" in failed_text
    assert "inaccessible or invalid" in failed_text

    # Recommended matches are eligible only.
    recommended = client.get(
        "/api/v1/matches/recommended", headers=case["buyer"]["headers"]
    )
    assert recommended.status_code == 200, recommended.text
    assert [r["id"] for r in recommended.json()] == [e["id"] for e in eligible]

    # Details endpoint.
    detail = client.get(
        f"/api/v1/matches/results/{eligible[0]['id']}",
        headers=case["buyer"]["headers"],
    )
    assert detail.status_code == 200, detail.text
    assert detail.json()["suitability_summary"]["overall_outcome"] == "SATISFIED"
    assert detail.json()["suitability_summary"]["assessment_version"]

    # Side-by-side comparison rejects technically ineligible candidates.
    bad_compare = client.get(
        "/api/v1/matches/compare",
        headers=case["buyer"]["headers"],
        params={"result_ids": [eligible[0]["id"], failed["id"]]},
    )
    assert bad_compare.status_code == 422 or bad_compare.status_code == 400
    good_compare = client.get(
        "/api/v1/matches/compare",
        headers=case["buyer"]["headers"],
        params={"result_ids": [eligible[0]["id"], eligible[1]["id"]]},
    )
    assert good_compare.status_code == 200, good_compare.text
    assert len(good_compare.json()["results"]) == 2

    # Module H: nearby discovery with PostGIS ST_DWithin and straight-line label.
    nearby = client.get(
        "/api/v1/matches/nearby-supply",
        headers=case["buyer"]["headers"],
        params={"delivery_location_id": str(case["delivery"].id), "radius_km": 500},
    )
    assert nearby.status_code == 200, nearby.text
    items = nearby.json()
    assert len(items) >= 2
    assert items[0]["distance_km"] <= items[1]["distance_km"]
    assert items[0]["distance_estimate"]["is_freight_route_distance"] is False


def test_phase4_missing_technical_info_is_review_required_not_auto_pass(
    client: TestClient, db_session: Session
) -> None:
    case = _build_sample_case(client, db_session, without_application=True)
    response = client.post(
        "/api/v1/matches/run",
        headers=case["buyer"]["headers"],
        json={
            "perspective": "BUYER",
            "demand_listing_id": str(case["demand"].id),
            "cost_assumptions": COST_ASSUMPTIONS,
        },
    )
    assert response.status_code == 201, response.text
    run = response.json()
    assert run["eligible_count"] == 0
    assert run["review_required_count"] == 2
    assert run["ineligible_count"] == 1
    for result in run["results"]:
        assert result["rank"] is None
        assert result["ranking_score"] is None
    reviewed = next(
        r for r in run["results"] if r["eligibility_status"] == "REVIEW_REQUIRED"
    )
    assert (
        "no intended application" in " ".join(reviewed["missing_information"]).lower()
    )


def test_phase4_seller_visibility_redaction(
    client: TestClient, db_session: Session
) -> None:
    case = _build_sample_case(client, db_session)
    response = client.post(
        "/api/v1/matches/run",
        headers=case["supplier_a"]["headers"],
        json={
            "perspective": "SELLER",
            "supply_listing_id": str(case["listings"]["a"].id),
            "cost_assumptions": COST_ASSUMPTIONS,
        },
    )
    assert response.status_code == 201, response.text
    run = response.json()
    assert run["candidates_evaluated"] == 1
    result = run["results"][0]
    assert result["demand_listing_snapshot"].get("intended_application_id") is None
    assert result["demand_listing_snapshot"].get("organisation_id") is None
    assert result["demand_listing_snapshot"].get("delivery_location_id") is None
    assert (
        result["demand_listing_snapshot"].get("required_permits_or_compliance") is None
    )
    assert result["suitability_summary"]["application_id"] is None
    assert result["suitability_summary"]["application_name"] is None
    assert result["suitability_summary"]["demand_property_requirements"] == []
    assert result["distance_estimate"]["distance_km"] is None
    assert result["distance_estimate"]["method"] == "RESTRICTED"
    assert "Cement Blending" not in " ".join(result["positive_reasons"])


def test_phase4_history_invalidation_change_triggered_re_evaluation(
    client: TestClient, db_session: Session
) -> None:
    from app.models.audit_event import AuditEvent

    case = _build_sample_case(client, db_session)
    first = client.post(
        "/api/v1/matches/run",
        headers=case["buyer"]["headers"],
        json={
            "perspective": "BUYER",
            "demand_listing_id": str(case["demand"].id),
            "cost_assumptions": COST_ASSUMPTIONS,
        },
    )
    assert first.status_code == 201, first.text
    first_run = first.json()
    assert first_run["status"] == "COMPLETED"

    check_unchanged = client.get(
        "/api/v1/matches/re-evaluation-check", headers=case["buyer"]["headers"]
    )
    assert check_unchanged.status_code == 200, check_unchanged.text
    assert all(not item["is_stale"] for item in check_unchanged.json())

    # Change a cost assumption / listing price -> stale, must trigger re-evaluation.
    set_tenant_context(
        db_session, case["supplier_a"]["organisation_id"]
    )
    listing_a = db_session.get(SupplyListing, case["listings"]["a"].id)
    assert listing_a is not None
    listing_a.asking_price = Decimal("2200.00")
    db_session.commit()

    check_stale = client.get(
        "/api/v1/matches/re-evaluation-check", headers=case["buyer"]["headers"]
    )
    assert check_stale.status_code == 200, check_stale.text
    assert any(
        item["run_id"] == first_run["id"] and item["is_stale"]
        for item in check_stale.json()
    )

    re_eval = client.post(
        "/api/v1/matches/re-evaluate", headers=case["buyer"]["headers"]
    )
    assert re_eval.status_code == 200, re_eval.text
    new_runs = re_eval.json()
    assert len(new_runs) == 1
    assert new_runs[0]["trigger"] == "REEVALUATION"
    assert new_runs[0]["supersedes_run_id"] == first_run["id"]
    assert new_runs[0]["status"] == "COMPLETED"

    old = client.get(
        f"/api/v1/matches/runs/{first_run['id']}", headers=case["buyer"]["headers"]
    )
    assert old.status_code == 200, old.text
    assert old.json()["status"] == "INVALIDATED"
    assert old.json()["invalidation_reason"]
    assert len(old.json()["results"]) == 3  # history preserved, never overwritten

    audit_actions = [
        row[0]
        for row in db_session.query(AuditEvent.action)
        .filter(AuditEvent.organisation_id == case["buyer"]["organisation_id"])
        .all()
    ]
    assert "match.run_created" in audit_actions
    assert "match.run_invalidated" in audit_actions


def test_phase4_decisions_permissions_and_tenant_isolation(
    client: TestClient, db_session: Session
) -> None:
    case = _build_sample_case(client, db_session, buyer_role=UserRole.VIEWER)

    forbidden_run = client.post(
        "/api/v1/matches/run",
        headers=case["buyer"]["headers"],
        json={
            "perspective": "BUYER",
            "demand_listing_id": str(case["demand"].id),
            "cost_assumptions": COST_ASSUMPTIONS,
        },
    )
    assert forbidden_run.status_code == 403, forbidden_run.text

    from app.models.user import User

    buyer_user = db_session.get(User, UUID(case["buyer"]["user"]["id"]))
    assert buyer_user is not None
    buyer_user.role = UserRole.OPERATOR
    db_session.commit()

    run = client.post(
        "/api/v1/matches/run",
        headers=case["buyer"]["headers"],
        json={
            "perspective": "BUYER",
            "demand_listing_id": str(case["demand"].id),
            "cost_assumptions": COST_ASSUMPTIONS,
        },
    )
    assert run.status_code == 201, run.text
    eligible = next(
        r for r in run.json()["results"] if r["eligibility_status"] == "ELIGIBLE"
    )

    save = client.post(
        f"/api/v1/matches/results/{eligible['id']}/decisions",
        headers=case["buyer"]["headers"],
        json={"decision": "SAVED", "notes": "Shortlisted for quote"},
    )
    assert save.status_code == 201, save.text
    quote = client.post(
        f"/api/v1/matches/results/{eligible['id']}/decisions",
        headers=case["buyer"]["headers"],
        json={"decision": "QUOTE_REQUESTED"},
    )
    assert quote.status_code == 201, quote.text
    assert quote.json()["quote_reference"].startswith("Q-")
    dismiss = client.post(
        f"/api/v1/matches/results/{eligible['id']}/decisions",
        headers=case["buyer"]["headers"],
        json={"decision": "DISMISSED"},
    )
    assert dismiss.status_code == 201, dismiss.text

    decisions = client.get(
        f"/api/v1/matches/results/{eligible['id']}/decisions",
        headers=case["buyer"]["headers"],
    )
    assert decisions.status_code == 200, decisions.text
    assert [d["decision"] for d in decisions.json()] == [
        MatchDecisionType.SAVED.value,
        MatchDecisionType.QUOTE_REQUESTED.value,
        MatchDecisionType.DISMISSED.value,
    ]

    # Cross-tenant access must be blocked.
    other = client.get(
        f"/api/v1/matches/results/{eligible['id']}",
        headers=case["supplier_a"]["headers"],
    )
    assert other.status_code == 404
    other_run = client.get(
        f"/api/v1/matches/runs/{run.json()['id']}",
        headers=case["supplier_a"]["headers"],
    )
    assert other_run.status_code == 404


def test_phase4_geographic_filter_and_delivery_location_crud(
    client: TestClient, db_session: Session
) -> None:
    case = _build_sample_case(client, db_session)
    create = client.post(
        "/api/v1/matches/delivery-locations",
        headers=case["buyer"]["headers"],
        json={
            "name": "Nagpur Dispatch Hub",
            "city": "Nagpur",
            "latitude": 21.1458,
            "longitude": 79.0882,
        },
    )
    assert create.status_code == 201, create.text
    location_id = create.json()["id"]
    assert create.json()["has_coordinates"] is True

    patch = client.patch(
        f"/api/v1/matches/delivery-locations/{location_id}",
        headers=case["buyer"]["headers"],
        json={"name": "Nagpur Dispatch Hub Updated"},
    )
    assert patch.status_code == 200, patch.text
    assert patch.json()["name"] == "Nagpur Dispatch Hub Updated"

    narrow = client.post(
        "/api/v1/matches/run",
        headers=case["buyer"]["headers"],
        json={
            "perspective": "BUYER",
            "demand_listing_id": str(case["demand"].id),
            "cost_assumptions": COST_ASSUMPTIONS,
            "max_distance_km": 200,
        },
    )
    assert narrow.status_code == 201, narrow.text
    narrow_run = narrow.json()
    assert narrow_run["eligible_count"] == 1
    assert narrow_run["results"][0]["supply_listing_id"] in {
        str(case["listings"]["a"].id),
        str(case["listings"]["b"].id),
    }
    assert any(
        c["code"] == "GEOGRAPHIC_FILTER"
        for r in narrow_run["results"]
        for c in r["eligibility_checks"]
    )


def test_phase4_expired_permit_and_revoked_evidence_block_eligibility(
    client: TestClient, db_session: Session
) -> None:
    case = _build_sample_case(client, db_session)
    from app.models.evidence_access_grant import EvidenceAccessGrant

    set_tenant_context(db_session, case["supplier_a"]["organisation_id"])
    permit_a = (
        db_session.query(__import__("app.models.permit", fromlist=["Permit"]).Permit)
        .filter_by(facility_id=case["facilities"]["a"].id)
        .one()
    )
    permit_a.expiry_date = date.today() - timedelta(days=1)
    db_session.commit()

    set_tenant_context(db_session, case["supplier_b"]["organisation_id"])
    grant_b = db_session.get(EvidenceAccessGrant, case["grants"]["b"].id)
    assert grant_b is not None
    grant_b.revoked_at = datetime.now(UTC)
    db_session.commit()

    response = client.post(
        "/api/v1/matches/run",
        headers=case["buyer"]["headers"],
        json={
            "perspective": "BUYER",
            "demand_listing_id": str(case["demand"].id),
            "cost_assumptions": COST_ASSUMPTIONS,
        },
    )
    assert response.status_code == 201, response.text
    results = response.json()["results"]
    assert response.json()["eligible_count"] == 0
    fail_a = next(
        r for r in results if r["supply_listing_id"] == str(case["listings"]["a"].id)
    )
    fail_b = next(
        r for r in results if r["supply_listing_id"] == str(case["listings"]["b"].id)
    )
    assert "Missing or invalid mandatory permits" in " ".join(
        fail_a["negative_reasons"]
    )
    assert "inaccessible" in " ".join(fail_b["negative_reasons"]).lower()
