"""Phase 3: Industrial exchange listing tests.

Covers supply and demand listing creation, lifecycle transitions,
publication validation, privacy separation, and audit.
"""

from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.listing import (
    DemandListing,
    ListingStatus,
    SupplyListing,
    is_allowed_transition,
)
from app.models.material_concept import MaterialConcept
from app.models.material_profile import MaterialProfile
from app.models.user import UserRole
from app.db.tenant import set_tenant_context
from app.tests.conftest import TEST_PASSWORD


def _login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _set_role(db_session: Session, user_id: str | UUID, role: UserRole) -> Any:
    from app.models.user import User

    user = db_session.get(User, user_id)
    assert user is not None
    user.role = role
    db_session.commit()
    return user


def _register_verified_org(
    client: TestClient,
    db_session: Session,
    *,
    email: str,
    organisation_name: str,
    role: UserRole = UserRole.OPERATOR,
) -> dict[str, Any]:
    """Register, verify, and return an organisation with an authenticated user."""
    from app.models.organisation import Organisation

    register_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": TEST_PASSWORD,
            "full_name": "Test User",
            "organisation_name": organisation_name,
        },
    )
    assert register_resp.status_code == 201, register_resp.text
    user = register_resp.json()
    org_id = user["organisation_id"]

    # Set role
    _set_role(db_session, user["id"], role)

    # Verify organisation
    org = db_session.get(Organisation, org_id)
    assert org is not None
    org.verification_status = "VERIFIED"
    db_session.commit()

    token = _login(client, email)
    return {
        "user": user,
        "organisation_id": org_id,
        "token": token,
        "headers": _headers(token),
    }


def _create_material_concept_and_profile(
    db_session: Session,
    organisation_id: UUID,
) -> tuple[UUID, UUID]:
    """Create a material concept and an organisation-scoped material profile."""
    set_tenant_context(db_session, organisation_id)
    concept = MaterialConcept(
        canonical_code=f"FLYASH-{uuid4().hex[:8]}",
        preferred_name="Fly Ash",
        ontology_version="1.0",
        lifecycle_status="ACTIVE",
    )
    db_session.add(concept)
    db_session.flush()

    profile = MaterialProfile(
        id=uuid4(),
        material_concept_id=concept.id,
        organisation_id=organisation_id,
        profile_type="ORGANISATION",
        profile_name="Fly Ash - Thermal Power Plant",
        profile_status="ACTIVE",
    )
    db_session.add(profile)
    db_session.commit()
    return concept.id, profile.id


def _create_facility(
    db_session: Session,
    organisation_id: UUID,
) -> UUID:
    from app.modules.knowledge_graph.models.facility import Facility

    set_tenant_context(db_session, organisation_id)
    facility = Facility(
        id=uuid4(),
        organisation_id=organisation_id,
        name="Thermal Power Plant Unit 1",
        facility_type="POWER_PLANT",
        industrial_sector="ENERGY",
        address="123 Plant Road, Industrial Area",
        country="India",
        state="Maharashtra",
        city="Nagpur",
        status="ACTIVE",
        verification_status="VERIFIED",
        data_source="INDEPENDENTLY_VERIFIED",
    )
    db_session.add(facility)
    db_session.commit()
    return facility.id


# ---------------------------------------------------------------------------
# Model / lifecycle unit tests
# ---------------------------------------------------------------------------


def test_listing_status_enum_values() -> None:
    assert ListingStatus.DRAFT == "DRAFT"
    assert ListingStatus.PENDING_REVIEW == "PENDING_REVIEW"
    assert ListingStatus.PUBLISHED == "PUBLISHED"
    assert ListingStatus.PAUSED == "PAUSED"
    assert ListingStatus.CLOSED == "CLOSED"
    assert ListingStatus.EXPIRED == "EXPIRED"
    assert ListingStatus.REJECTED == "REJECTED"


def test_allowed_transitions() -> None:
    # DRAFT -> PENDING_REVIEW allowed
    assert is_allowed_transition(ListingStatus.DRAFT, ListingStatus.PENDING_REVIEW)
    # DRAFT -> PUBLISHED not allowed
    assert not is_allowed_transition(ListingStatus.DRAFT, ListingStatus.PUBLISHED)
    # PENDING_REVIEW -> PUBLISHED allowed
    assert is_allowed_transition(ListingStatus.PENDING_REVIEW, ListingStatus.PUBLISHED)
    # PENDING_REVIEW -> REJECTED allowed
    assert is_allowed_transition(ListingStatus.PENDING_REVIEW, ListingStatus.REJECTED)
    # PUBLISHED -> PAUSED allowed
    assert is_allowed_transition(ListingStatus.PUBLISHED, ListingStatus.PAUSED)
    # PAUSED -> PUBLISHED allowed
    assert is_allowed_transition(ListingStatus.PAUSED, ListingStatus.PUBLISHED)
    # CLOSED -> anything not allowed
    assert not is_allowed_transition(ListingStatus.CLOSED, ListingStatus.DRAFT)
    # EXPIRED -> anything not allowed
    assert not is_allowed_transition(ListingStatus.EXPIRED, ListingStatus.PUBLISHED)


# ---------------------------------------------------------------------------
# API: Supply listing CRUD
# ---------------------------------------------------------------------------


def test_create_supply_listing_draft(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    workspace = _register_verified_org(
        client,
        db_session,
        email="supply-creator@example.com",
        organisation_name="Thermal Power Co",
    )
    concept_id, profile_id = _create_material_concept_and_profile(
        db_session, workspace["organisation_id"]
    )
    facility_id = _create_facility(db_session, workspace["organisation_id"])

    response = client.post(
        "/api/v1/listings/supply",
        headers=workspace["headers"],
        json={
            "facility_id": str(facility_id),
            "material_profile_id": str(profile_id),
            "material_concept_id": str(concept_id),
            "available_quantity": "1000.0000",
            "quantity_unit": "TONNE",
            "supply_frequency": "MONTHLY",
            "physical_form": "POWDER",
            "packaging": "Bulk bags",
            "availability_date": (date.today() + timedelta(days=7)).isoformat(),
            "expected_recurring_availability": True,
            "location": "Nagpur, Maharashtra",
            "pricing_type": "POA",
            "currency": "INR",
            "listing_description": "Fly ash supply from thermal power plant.",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "DRAFT"
    assert body["available_quantity"] == "1000.0000"
    assert body["quantity_unit"] == "TONNE"
    assert body["organisation_id"] == workspace["organisation_id"]
    assert body["facility_id"] == str(facility_id)


def test_create_supply_listing_draft_unverified_org_allowed(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    # DRAFT creation does not require org verification (only publication does).
    workspace = _register_verified_org(
        client,
        db_session,
        email="unverified@example.com",
        organisation_name="Unverified Org",
    )
    # Revert to unverified
    from app.models.organisation import Organisation

    org = db_session.get(Organisation, workspace["organisation_id"])
    assert org is not None
    org.verification_status = "DRAFT"
    db_session.commit()

    concept_id, profile_id = _create_material_concept_and_profile(
        db_session, workspace["organisation_id"]
    )
    facility_id = _create_facility(db_session, workspace["organisation_id"])

    response = client.post(
        "/api/v1/listings/supply",
        headers=workspace["headers"],
        json={
            "facility_id": str(facility_id),
            "material_profile_id": str(profile_id),
            "material_concept_id": str(concept_id),
            "available_quantity": "100.0000",
            "quantity_unit": "TONNE",
            "supply_frequency": "ONE_OFF",
            "physical_form": "POWDER",
            "availability_date": date.today().isoformat(),
            "location": "Somewhere",
            "pricing_type": "POA",
            "currency": "INR",
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["status"] == "DRAFT"


def test_submit_supply_listing_unverified_org_rejected(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    # Submission (DRAFT -> PENDING_REVIEW) requires org verification.
    workspace = _register_verified_org(
        client,
        db_session,
        email="unverified-submit@example.com",
        organisation_name="Unverified Submit Org",
    )
    from app.models.organisation import Organisation

    org = db_session.get(Organisation, workspace["organisation_id"])
    assert org is not None
    org.verification_status = "DRAFT"
    db_session.commit()

    concept_id, profile_id = _create_material_concept_and_profile(
        db_session, workspace["organisation_id"]
    )
    facility_id = _create_facility(db_session, workspace["organisation_id"])

    create_resp = client.post(
        "/api/v1/listings/supply",
        headers=workspace["headers"],
        json={
            "facility_id": str(facility_id),
            "material_profile_id": str(profile_id),
            "material_concept_id": str(concept_id),
            "available_quantity": "100.0000",
            "quantity_unit": "TONNE",
            "supply_frequency": "ONE_OFF",
            "physical_form": "POWDER",
            "availability_date": date.today().isoformat(),
            "location": "Somewhere",
            "pricing_type": "POA",
            "currency": "INR",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    listing_id = create_resp.json()["id"]

    response = client.post(
        f"/api/v1/listings/supply/{listing_id}/submit",
        headers=workspace["headers"],
        json={},
    )
    assert response.status_code == 422, response.text
    assert "organisation_not_verified" in response.text


def test_create_supply_listing_draft_unverified_facility_allowed(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    # DRAFT creation does not require facility verification
    # (only submission/publication does).
    workspace = _register_verified_org(
        client,
        db_session,
        email="supply-creator2@example.com",
        organisation_name="Thermal Power Co 2",
    )
    concept_id, profile_id = _create_material_concept_and_profile(
        db_session, workspace["organisation_id"]
    )
    # Unverified facility
    facility_id = _create_facility(db_session, workspace["organisation_id"])
    from app.modules.knowledge_graph.models.facility import Facility

    facility = db_session.get(Facility, facility_id)
    assert facility is not None
    facility.verification_status = "UNVERIFIED"
    db_session.commit()

    response = client.post(
        "/api/v1/listings/supply",
        headers=workspace["headers"],
        json={
            "facility_id": str(facility_id),
            "material_profile_id": str(profile_id),
            "material_concept_id": str(concept_id),
            "available_quantity": "100.0000",
            "quantity_unit": "TONNE",
            "supply_frequency": "ONE_OFF",
            "physical_form": "POWDER",
            "availability_date": date.today().isoformat(),
            "location": "Somewhere",
            "pricing_type": "POA",
            "currency": "INR",
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["status"] == "DRAFT"


def test_submit_supply_listing_unverified_facility_rejected(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    # Submission requires facility verification.
    workspace = _register_verified_org(
        client,
        db_session,
        email="supply-unverified-fac@example.com",
        organisation_name="Thermal Power Co 3",
    )
    concept_id, profile_id = _create_material_concept_and_profile(
        db_session, workspace["organisation_id"]
    )
    # Unverified facility
    facility_id = _create_facility(db_session, workspace["organisation_id"])
    from app.modules.knowledge_graph.models.facility import Facility

    facility = db_session.get(Facility, facility_id)
    assert facility is not None
    facility.verification_status = "UNVERIFIED"
    db_session.commit()

    create_resp = client.post(
        "/api/v1/listings/supply",
        headers=workspace["headers"],
        json={
            "facility_id": str(facility_id),
            "material_profile_id": str(profile_id),
            "material_concept_id": str(concept_id),
            "available_quantity": "100.0000",
            "quantity_unit": "TONNE",
            "supply_frequency": "ONE_OFF",
            "physical_form": "POWDER",
            "availability_date": date.today().isoformat(),
            "location": "Somewhere",
            "pricing_type": "POA",
            "currency": "INR",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    listing_id = create_resp.json()["id"]

    response = client.post(
        f"/api/v1/listings/supply/{listing_id}/submit",
        headers=workspace["headers"],
        json={},
    )
    assert response.status_code == 422, response.text
    assert "facility_not_verified" in response.text


def test_list_my_supply_listings(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    workspace = _register_verified_org(
        client,
        db_session,
        email="supply-lister@example.com",
        organisation_name="Supply Org",
    )
    concept_id, profile_id = _create_material_concept_and_profile(
        db_session, workspace["organisation_id"]
    )
    facility_id = _create_facility(db_session, workspace["organisation_id"])

    # Create a listing directly via model
    listing = SupplyListing(
        id=uuid4(),
        organisation_id=workspace["organisation_id"],
        facility_id=facility_id,
        material_profile_id=profile_id,
        material_concept_id=concept_id,
        available_quantity=Decimal("500.0000"),
        quantity_unit="TONNE",
        supply_frequency="MONTHLY",
        physical_form="POWDER",
        availability_date=date.today(),
        location="Nagpur",
        pricing_type="POA",
        currency="INR",
        status="DRAFT",
    )
    db_session.add(listing)
    db_session.commit()

    response = client.get(
        "/api/v1/listings/supply",
        headers=workspace["headers"],
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body) >= 1
    assert any(b["id"] == str(listing.id) for b in body)


def test_public_supply_listing_excludes_restricted_fields(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    workspace = _register_verified_org(
        client,
        db_session,
        email="supply-public@example.com",
        organisation_name="Public Supply Org",
    )
    concept_id, profile_id = _create_material_concept_and_profile(
        db_session, workspace["organisation_id"]
    )
    facility_id = _create_facility(db_session, workspace["organisation_id"])

    # Create and publish
    create_resp = client.post(
        "/api/v1/listings/supply",
        headers=workspace["headers"],
        json={
            "facility_id": str(facility_id),
            "material_profile_id": str(profile_id),
            "material_concept_id": str(concept_id),
            "available_quantity": "500.0000",
            "quantity_unit": "TONNE",
            "supply_frequency": "MONTHLY",
            "physical_form": "POWDER",
            "availability_date": date.today().isoformat(),
            "location": "Nagpur, Maharashtra",
            "pricing_type": "FIXED",
            "asking_price": "3000.00",
            "currency": "INR",
            "listing_description": "Fly ash supply.",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    listing_id = create_resp.json()["id"]

    # Submit and publish
    submit_resp = client.post(
        f"/api/v1/listings/supply/{listing_id}/submit",
        headers=workspace["headers"],
        json={},
    )
    assert submit_resp.status_code == 200, submit_resp.text

    publish_resp = client.post(
        f"/api/v1/listings/supply/{listing_id}/publish",
        headers=workspace["headers"],
        json={},
    )
    assert publish_resp.status_code == 200, publish_resp.text

    # Public view should NOT include organisation_id, facility_id, etc.
    public_resp = client.get(
        f"/api/v1/listings/supply/public/{listing_id}",
    )
    assert public_resp.status_code == 200, public_resp.text
    public_body = public_resp.json()
    assert "organisation_id" not in public_body
    assert "facility_id" not in public_body
    assert "suitability_assessment_id" not in public_body
    assert "supporting_evidence" not in public_body
    assert "allocation_reference" not in public_body
    assert public_body["status"] == "PUBLISHED"
    assert public_body["available_quantity"] == "500.0000"
    assert public_body["location"] == "Nagpur, Maharashtra"


def test_supply_listing_lifecycle_transitions(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    workspace = _register_verified_org(
        client,
        db_session,
        email="supply-lifecycle@example.com",
        organisation_name="Lifecycle Org",
    )
    concept_id, profile_id = _create_material_concept_and_profile(
        db_session, workspace["organisation_id"]
    )
    facility_id = _create_facility(db_session, workspace["organisation_id"])

    create_resp = client.post(
        "/api/v1/listings/supply",
        headers=workspace["headers"],
        json={
            "facility_id": str(facility_id),
            "material_profile_id": str(profile_id),
            "material_concept_id": str(concept_id),
            "available_quantity": "100.0000",
            "quantity_unit": "TONNE",
            "supply_frequency": "ONE_OFF",
            "physical_form": "POWDER",
            "availability_date": date.today().isoformat(),
            "location": "Nagpur",
            "pricing_type": "POA",
            "currency": "INR",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    listing_id = create_resp.json()["id"]

    # DRAFT -> PENDING_REVIEW
    r = client.post(
        f"/api/v1/listings/supply/{listing_id}/submit",
        headers=workspace["headers"],
        json={},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "PENDING_REVIEW"

    # PENDING_REVIEW -> PUBLISHED
    r = client.post(
        f"/api/v1/listings/supply/{listing_id}/publish",
        headers=workspace["headers"],
        json={},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "PUBLISHED"

    # PUBLISHED -> PAUSED
    r = client.post(
        f"/api/v1/listings/supply/{listing_id}/pause",
        headers=workspace["headers"],
        json={"reason": "Maintenance"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "PAUSED"

    # PAUSED -> PUBLISHED
    r = client.post(
        f"/api/v1/listings/supply/{listing_id}/resume",
        headers=workspace["headers"],
        json={},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "PUBLISHED"

    # PUBLISHED -> CLOSED
    r = client.post(
        f"/api/v1/listings/supply/{listing_id}/close",
        headers=workspace["headers"],
        json={"reason": "Fulfilled"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "CLOSED"

    # CLOSED -> DRAFT not allowed
    r = client.post(
        f"/api/v1/listings/supply/{listing_id}/resubmit",
        headers=workspace["headers"],
        json={},
    )
    assert r.status_code == 422, r.text


def test_supply_listing_reject_and_resubmit(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    workspace = _register_verified_org(
        client,
        db_session,
        email="supply-reject@example.com",
        organisation_name="Reject Org",
    )
    concept_id, profile_id = _create_material_concept_and_profile(
        db_session, workspace["organisation_id"]
    )
    facility_id = _create_facility(db_session, workspace["organisation_id"])

    create_resp = client.post(
        "/api/v1/listings/supply",
        headers=workspace["headers"],
        json={
            "facility_id": str(facility_id),
            "material_profile_id": str(profile_id),
            "material_concept_id": str(concept_id),
            "available_quantity": "100.0000",
            "quantity_unit": "TONNE",
            "supply_frequency": "ONE_OFF",
            "physical_form": "POWDER",
            "availability_date": date.today().isoformat(),
            "location": "Nagpur",
            "pricing_type": "POA",
            "currency": "INR",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    listing_id = create_resp.json()["id"]

    # Submit
    client.post(
        f"/api/v1/listings/supply/{listing_id}/submit",
        headers=workspace["headers"],
        json={},
    )

    # Reject
    r = client.post(
        f"/api/v1/listings/supply/{listing_id}/reject",
        headers=workspace["headers"],
        json={"rejection_reason": "Insufficient evidence"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "REJECTED"
    assert r.json()["rejection_reason"] == "Insufficient evidence"

    # Resubmit -> DRAFT
    r = client.post(
        f"/api/v1/listings/supply/{listing_id}/resubmit",
        headers=workspace["headers"],
        json={},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "DRAFT"


# ---------------------------------------------------------------------------
# API: Demand listing CRUD
# ---------------------------------------------------------------------------


def test_create_demand_listing(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    workspace = _register_verified_org(
        client,
        db_session,
        email="demand-creator@example.com",
        organisation_name="Cement Mfg",
        role=UserRole.OPERATOR,
    )
    from app.models.material_concept import MaterialConcept

    concept = MaterialConcept(
        canonical_code=f"CEMENT-MAT-{uuid4().hex[:8]}",
        preferred_name="Fly Ash for Cement",
        ontology_version="1.0",
        lifecycle_status="ACTIVE",
    )
    db_session.add(concept)
    db_session.commit()

    response = client.post(
        "/api/v1/listings/demand",
        headers=workspace["headers"],
        json={
            "material_concept_id": str(concept.id),
            "required_quantity": "2000.0000",
            "minimum_quantity": "1000.0000",
            "maximum_quantity": "3000.0000",
            "quantity_unit": "TONNE",
            "required_material_properties": [
                {
                    "property_code": "SIO2",
                    "min_value": "50",
                    "max_value": "70",
                    "unit": "percentage",
                    "is_mandatory": True,
                }
            ],
            "delivery_location": "Cement Plant, Gujarat",
            "target_delivery_date": (date.today() + timedelta(days=30)).isoformat(),
            "delivery_frequency": "MONTHLY",
            "target_price": "2500.00",
            "currency": "INR",
            "required_permits_or_compliance": ["ENVIRONMENTAL_PERMIT"],
            "listing_description": "Fly ash required for cement manufacturing.",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "DRAFT"
    assert body["required_quantity"] == "2000.0000"
    assert body["quantity_unit"] == "TONNE"


def test_list_my_demand_listings(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    workspace = _register_verified_org(
        client,
        db_session,
        email="demand-lister@example.com",
        organisation_name="Demand Org",
    )
    from app.models.material_concept import MaterialConcept

    concept = MaterialConcept(
        canonical_code=f"DEMAND-MAT-{uuid4().hex[:8]}",
        preferred_name="Test Material",
        ontology_version="1.0",
        lifecycle_status="ACTIVE",
    )
    db_session.add(concept)
    db_session.commit()

    listing = DemandListing(
        id=uuid4(),
        organisation_id=workspace["organisation_id"],
        material_concept_id=concept.id,
        required_quantity=Decimal("1000.0000"),
        quantity_unit="TONNE",
        delivery_location="Site A",
        target_delivery_date=date.today() + timedelta(days=14),
        delivery_frequency="ONE_OFF",
        currency="INR",
        status="DRAFT",
    )
    db_session.add(listing)
    db_session.commit()

    response = client.get(
        "/api/v1/listings/demand",
        headers=workspace["headers"],
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body) >= 1
    assert any(b["id"] == str(listing.id) for b in body)


def test_public_demand_listing_excludes_restricted_fields(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    workspace = _register_verified_org(
        client,
        db_session,
        email="demand-public@example.com",
        organisation_name="Public Demand Org",
    )
    from app.models.material_concept import MaterialConcept

    concept = MaterialConcept(
        canonical_code=f"PUB-DEMAND-{uuid4().hex[:8]}",
        preferred_name="Test Material",
        ontology_version="1.0",
        lifecycle_status="ACTIVE",
    )
    db_session.add(concept)
    db_session.commit()

    create_resp = client.post(
        "/api/v1/listings/demand",
        headers=workspace["headers"],
        json={
            "material_concept_id": str(concept.id),
            "required_quantity": "1000.0000",
            "quantity_unit": "TONNE",
            "delivery_location": "Site A",
            "target_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "delivery_frequency": "ONE_OFF",
            "currency": "INR",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    listing_id = create_resp.json()["id"]

    # Submit and publish
    client.post(
        f"/api/v1/listings/demand/{listing_id}/submit",
        headers=workspace["headers"],
        json={},
    )
    client.post(
        f"/api/v1/listings/demand/{listing_id}/publish",
        headers=workspace["headers"],
        json={},
    )

    # Public view
    public_resp = client.get(
        f"/api/v1/listings/demand/public/{listing_id}",
    )
    assert public_resp.status_code == 200, public_resp.text
    public_body = public_resp.json()
    assert "organisation_id" not in public_body
    assert "required_permits_or_compliance" not in public_body
    assert "supporting_specifications" not in public_body
    assert public_body["status"] == "PUBLISHED"


def test_listing_cross_org_access_forbidden(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    org_a = _register_verified_org(
        client,
        db_session,
        email="org-a@example.com",
        organisation_name="Org A",
    )
    org_b = _register_verified_org(
        client,
        db_session,
        email="org-b@example.com",
        organisation_name="Org B",
    )

    concept_id, profile_id = _create_material_concept_and_profile(
        db_session, org_a["organisation_id"]
    )
    facility_id = _create_facility(db_session, org_a["organisation_id"])

    create_resp = client.post(
        "/api/v1/listings/supply",
        headers=org_a["headers"],
        json={
            "facility_id": str(facility_id),
            "material_profile_id": str(profile_id),
            "material_concept_id": str(concept_id),
            "available_quantity": "100.0000",
            "quantity_unit": "TONNE",
            "supply_frequency": "ONE_OFF",
            "physical_form": "POWDER",
            "availability_date": date.today().isoformat(),
            "location": "Nagpur",
            "pricing_type": "POA",
            "currency": "INR",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    listing_id = create_resp.json()["id"]

    # Org B trying to access Org A's restricted listing -> 403 or 404 (access denied)
    response = client.get(
        f"/api/v1/listings/supply/{listing_id}",
        headers=org_b["headers"],
    )
    assert response.status_code in (403, 404), response.text


# ---------------------------------------------------------------------------
# Listing list / filter (public)
# ---------------------------------------------------------------------------


def test_public_supply_listing_filter_by_status(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    workspace = _register_verified_org(
        client,
        db_session,
        email="supply-filter@example.com",
        organisation_name="Filter Org",
    )
    concept_id, profile_id = _create_material_concept_and_profile(
        db_session, workspace["organisation_id"]
    )
    facility_id = _create_facility(db_session, workspace["organisation_id"])

    client.post(
        "/api/v1/listings/supply",
        headers=workspace["headers"],
        json={
            "facility_id": str(facility_id),
            "material_profile_id": str(profile_id),
            "material_concept_id": str(concept_id),
            "available_quantity": "100.0000",
            "quantity_unit": "TONNE",
            "supply_frequency": "ONE_OFF",
            "physical_form": "POWDER",
            "availability_date": date.today().isoformat(),
            "location": "Nagpur",
            "pricing_type": "POA",
            "currency": "INR",
        },
    )

    # Filter by PUBLISHED - should be empty since listing is DRAFT
    resp = client.get(
        "/api/v1/listings/supply/public?status=PUBLISHED",
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["items"] == []

    # Filter by DRAFT - public view only shows PUBLISHED, so also empty
    resp = client.get(
        "/api/v1/listings/supply/public?status=DRAFT",
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["items"] == []


# ---------------------------------------------------------------------------
# Decimal precision: quantities and money stored as strings (not float)
# ---------------------------------------------------------------------------


def test_decimal_precision_preserved(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    workspace = _register_verified_org(
        client,
        db_session,
        email="supply-decimal@example.com",
        organisation_name="Decimal Org",
    )
    concept_id, profile_id = _create_material_concept_and_profile(
        db_session, workspace["organisation_id"]
    )
    facility_id = _create_facility(db_session, workspace["organisation_id"])

    resp = client.post(
        "/api/v1/listings/supply",
        headers=workspace["headers"],
        json={
            "facility_id": str(facility_id),
            "material_profile_id": str(profile_id),
            "material_concept_id": str(concept_id),
            "available_quantity": "12345.6789",
            "quantity_unit": "TONNE",
            "supply_frequency": "ONE_OFF",
            "physical_form": "POWDER",
            "availability_date": date.today().isoformat(),
            "location": "Nagpur",
            "pricing_type": "FIXED",
            "asking_price": "99999.99",
            "currency": "INR",
        },
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["available_quantity"] == "12345.6789"
    assert body["asking_price"] == "99999.99"


__all__ = [
    "test_allowed_transitions",
    "test_listing_status_enum_values",
]
