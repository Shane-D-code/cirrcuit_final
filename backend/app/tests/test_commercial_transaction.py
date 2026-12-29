"""Phase 5: Quotations, negotiation and order management tests.

Covers state machines, concurrency, permissions, integration and notifications
for quote requests, offers and orders.
"""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.tenant import set_tenant_context

from app.models.listing import DemandListing, ListingStatus, QuantityUnit, SupplyListing
from app.models.matching import MatchResult
from app.models.material_concept import MaterialConcept
from app.models.material_profile import MaterialProfile
from app.models.organisation import Organisation
from app.models.quotations import (
    OfferRevision,
    OfferStatus,
    OrderStatus,
    QuoteRequestStatus,
    is_allowed_offer_transition,
    is_allowed_order_transition,
    is_allowed_quote_request_transition,
    offer_transition_action,
    order_transition_action,
    quote_request_transition_action,
)
from app.models.user import User, UserRole
from app.tests.conftest import TEST_PASSWORD

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _set_role(db_session: Session, user_id: str | UUID, role: UserRole) -> User:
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

    _set_role(db_session, user["id"], role)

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


def _create_published_supply_listing(
    db_session: Session,
    organisation_id: UUID,
    *,
    asking_price: str = "1000.00",
    quantity: str = "1000.0000",
) -> UUID:
    set_tenant_context(db_session, organisation_id)
    concept_id, profile_id = _create_material_concept_and_profile(
        db_session, organisation_id
    )
    facility_id = _create_facility(db_session, organisation_id)
    listing = SupplyListing(
        id=uuid4(),
        organisation_id=organisation_id,
        facility_id=facility_id,
        material_profile_id=profile_id,
        material_concept_id=concept_id,
        available_quantity=Decimal(quantity),
        quantity_unit=QuantityUnit.TONNE,
        supply_frequency="ONE_OFF",
        physical_form="POWDER",
        availability_date=date.today() + timedelta(days=7),
        location="Nagpur, Maharashtra",
        pricing_type="NEGOTIABLE",
        asking_price=Decimal(asking_price),
        currency="INR",
        status=ListingStatus.PUBLISHED.value,
        published_at=datetime.now(UTC),
    )
    db_session.add(listing)
    db_session.commit()
    return listing.id


def _create_published_demand_listing(
    db_session: Session,
    organisation_id: UUID,
    *,
    target_price: str | None = "900.00",
    quantity: str = "500.0000",
) -> UUID:
    set_tenant_context(db_session, organisation_id)
    concept = MaterialConcept(
        canonical_code=f"FLYASH-{uuid4().hex[:8]}",
        preferred_name="Fly Ash",
        ontology_version="1.0",
        lifecycle_status="ACTIVE",
    )
    db_session.add(concept)
    db_session.flush()

    listing = DemandListing(
        id=uuid4(),
        organisation_id=organisation_id,
        material_concept_id=concept.id,
        required_quantity=Decimal(quantity),
        quantity_unit=QuantityUnit.TONNE,
        delivery_location="Cement Plant, Maharashtra",
        target_delivery_date=date.today() + timedelta(days=30),
        delivery_frequency="ONE_OFF",
        target_price=Decimal(target_price) if target_price else None,
        currency="INR",
        status=ListingStatus.PUBLISHED.value,
        published_at=datetime.now(UTC),
    )
    db_session.add(listing)
    db_session.commit()
    return listing.id


def _create_match_result(
    db_session: Session,
    organisation_id: UUID,
    supply_listing_id: UUID,
    demand_listing_id: UUID,
    material_profile_id: UUID,
) -> UUID:
    set_tenant_context(db_session, organisation_id)
    result = MatchResult(
        id=uuid4(),
        match_run_id=uuid4(),
        organisation_id=organisation_id,
        supply_listing_id=supply_listing_id,
        demand_listing_id=demand_listing_id,
        material_profile_id=material_profile_id,
        material_concept_id=uuid4(),
        assessment_version="1.0",
        eligibility_status="ELIGIBLE",
        material_profile_snapshot={
            "id": str(material_profile_id),
            "profile_version": "1.0",
        },
        evidence_inspector=[
            {
                "evidence_record_id": str(uuid4()),
                "source_text": "Test evidence",
            }
        ],
        source_fingerprint="abc123",
    )
    db_session.add(result)
    db_session.commit()
    return result.id


# ---------------------------------------------------------------------------
# State machine unit tests
# ---------------------------------------------------------------------------


def test_quote_request_state_machine() -> None:
    assert is_allowed_quote_request_transition(
        QuoteRequestStatus.DRAFT, QuoteRequestStatus.SUBMITTED
    )
    assert is_allowed_quote_request_transition(
        QuoteRequestStatus.DRAFT, QuoteRequestStatus.CANCELLED
    )
    assert is_allowed_quote_request_transition(
        QuoteRequestStatus.SUBMITTED, QuoteRequestStatus.AWARDED
    )
    assert is_allowed_quote_request_transition(
        QuoteRequestStatus.SUBMITTED, QuoteRequestStatus.EXPIRED
    )
    assert not is_allowed_quote_request_transition(
        QuoteRequestStatus.SUBMITTED, QuoteRequestStatus.DRAFT
    )
    assert not is_allowed_quote_request_transition(
        QuoteRequestStatus.AWARDED, QuoteRequestStatus.SUBMITTED
    )
    assert (
        quote_request_transition_action(
            QuoteRequestStatus.DRAFT, QuoteRequestStatus.SUBMITTED
        )
        == "quote_request.submitted"
    )


def test_offer_state_machine() -> None:
    assert is_allowed_offer_transition(OfferStatus.DRAFT, OfferStatus.SUBMITTED)
    assert is_allowed_offer_transition(OfferStatus.DRAFT, OfferStatus.WITHDRAWN)
    assert is_allowed_offer_transition(OfferStatus.SUBMITTED, OfferStatus.ACCEPTED)
    assert is_allowed_offer_transition(OfferStatus.SUBMITTED, OfferStatus.REJECTED)
    assert is_allowed_offer_transition(OfferStatus.SUBMITTED, OfferStatus.WITHDRAWN)
    assert is_allowed_offer_transition(OfferStatus.SUBMITTED, OfferStatus.EXPIRED)
    assert not is_allowed_offer_transition(OfferStatus.SUBMITTED, OfferStatus.DRAFT)
    assert not is_allowed_offer_transition(OfferStatus.ACCEPTED, OfferStatus.SUBMITTED)
    assert offer_transition_action(OfferStatus.DRAFT, OfferStatus.SUBMITTED) == (
        "offer.submitted"
    )


def test_order_state_machine() -> None:
    assert is_allowed_order_transition(OrderStatus.DRAFT, OrderStatus.OFFERED)
    assert is_allowed_order_transition(OrderStatus.OFFERED, OrderStatus.ACCEPTED)
    assert is_allowed_order_transition(OrderStatus.ACCEPTED, OrderStatus.SCHEDULED)
    assert is_allowed_order_transition(OrderStatus.SCHEDULED, OrderStatus.IN_TRANSIT)
    assert is_allowed_order_transition(OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED)
    assert is_allowed_order_transition(OrderStatus.DELIVERED, OrderStatus.RECEIVED)
    assert is_allowed_order_transition(OrderStatus.RECEIVED, OrderStatus.CLOSED)
    assert is_allowed_order_transition(OrderStatus.ACCEPTED, OrderStatus.CANCELLED)
    assert is_allowed_order_transition(OrderStatus.ACCEPTED, OrderStatus.DISPUTED)
    assert not is_allowed_order_transition(OrderStatus.ACCEPTED, OrderStatus.CLOSED)
    assert not is_allowed_order_transition(OrderStatus.CLOSED, OrderStatus.SCHEDULED)
    assert not is_allowed_order_transition(OrderStatus.CANCELLED, OrderStatus.CLOSED)
    assert order_transition_action(OrderStatus.DRAFT, OrderStatus.OFFERED) == (
        "order.offered"
    )


# ---------------------------------------------------------------------------
# API: Quote request lifecycle (integration)
# ---------------------------------------------------------------------------


def _seed_quote_scenario(
    client: TestClient,
    db_session: Session,
) -> dict[str, Any]:
    buyer = _register_verified_org(
        client,
        db_session,
        email="buyer@example.com",
        organisation_name="Buyer Cement Co",
        role=UserRole.OPERATOR,
    )
    seller = _register_verified_org(
        client,
        db_session,
        email="seller@example.com",
        organisation_name="Seller Power Co",
        role=UserRole.OPERATOR,
    )
    supply_listing_id = _create_published_supply_listing(
        db_session, seller["organisation_id"]
    )
    demand_listing_id = _create_published_demand_listing(
        db_session, buyer["organisation_id"]
    )
    return {
        "buyer": buyer,
        "seller": seller,
        "supply_listing_id": supply_listing_id,
        "demand_listing_id": demand_listing_id,
    }


def test_buyer_can_request_quote_from_match(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    response = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "additional_requirements": "Bagged in 50kg sacks.",
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "DRAFT"
    assert body["organisation_id"] == buyer["organisation_id"]
    assert body["seller_organisation_id"] == seller["organisation_id"]
    assert body["requested_quantity"] == "100.0000"

    # Submit the quote request (DRAFT -> SUBMITTED).
    submit_resp = client.post(
        f"/api/v1/quotes/{body['id']}/submit",
        headers=buyer["headers"],
        json={},
    )
    assert submit_resp.status_code == 200, submit_resp.text
    assert submit_resp.json()["status"] == "SUBMITTED"


def test_seller_receives_quote_inbox(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    inbox_resp = client.get(
        "/api/v1/quotes/inbox",
        headers=seller["headers"],
    )
    assert inbox_resp.status_code == 200, inbox_resp.text
    assert any(q["id"] == quote_id for q in inbox_resp.json()["items"])


def test_buyer_cannot_request_quote_from_own_org(
    client: TestClient,
    db_session: Session,
) -> None:
    workspace = _register_verified_org(
        client,
        db_session,
        email="ownorg@example.com",
        organisation_name="Own Org",
    )
    supply_listing_id = _create_published_supply_listing(
        db_session, workspace["organisation_id"]
    )
    demand_listing_id = _create_published_demand_listing(
        db_session, workspace["organisation_id"]
    )

    response = client.post(
        "/api/v1/quotes",
        headers=workspace["headers"],
        json={
            "seller_organisation_id": str(workspace["organisation_id"]),
            "supply_listing_id": str(supply_listing_id),
            "demand_listing_id": str(demand_listing_id),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    assert response.status_code == 422, response.text


def test_quote_request_from_unpublished_listing_rejected(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    # Create a PUBLISHED supply listing, then flip it to DRAFT (unpublished).
    listing_id = _create_published_supply_listing(db_session, seller["organisation_id"])
    listing = db_session.get(SupplyListing, listing_id)
    assert listing is not None
    listing.status = ListingStatus.DRAFT.value
    db_session.commit()

    response = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(listing_id),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    assert response.status_code == 422, response.text


# ---------------------------------------------------------------------------
# API: Offer lifecycle (integration)
# ---------------------------------------------------------------------------


def _submit_quote(client: TestClient, headers: dict[str, str], quote_id: str) -> None:
    resp = client.post(f"/api/v1/quotes/{quote_id}/submit", headers=headers, json={})
    assert resp.status_code == 200, resp.text


def test_seller_can_submit_offer(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "freight": "50.00",
            "handling": "25.00",
            "taxes": "175.00",
            "supplier_contribution": "25.00",
            "total_estimated_price": "1125.00",
            "currency": "INR",
            "delivery_terms": "FOB Nagpur",
            "validity_days": 7,
            "expires_at": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    assert offer_resp.status_code == 201, offer_resp.text
    offer = offer_resp.json()
    assert offer["status"] == "DRAFT"
    assert offer["revision_number"] == 1
    assert offer["total_estimated_price"] == "1125.00"

    # Submit the offer (DRAFT -> SUBMITTED).
    submit_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer['id']}/submit",
        headers=seller["headers"],
        json={},
    )
    assert submit_resp.status_code == 200, submit_resp.text
    assert submit_resp.json()["status"] == "SUBMITTED"


def test_buyer_cannot_submit_offer_on_sellers_quote(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]

    # Buyer tries to create an offer (only seller may).
    response = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=buyer["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
        },
    )
    assert response.status_code == 403, response.text


def test_offer_price_breakdown_must_be_consistent(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]

    response = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "9999.00",  # inconsistent with components
            "currency": "INR",
        },
    )
    assert response.status_code == 422, response.text


# ---------------------------------------------------------------------------
# API: Negotiation - accept, reject, withdraw, counteroffer
# ---------------------------------------------------------------------------


def test_buyer_can_accept_final_offer_creates_exactly_one_order(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "freight": "50.00",
            "handling": "25.00",
            "taxes": "175.00",
            "supplier_contribution": "25.00",
            "total_estimated_price": "1125.00",
            "currency": "INR",
            "delivery_terms": "FOB Nagpur",
            "validity_days": 7,
            "expires_at": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )

    # Buyer accepts the offer -> exactly one order created.
    accept_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/accept",
        headers=buyer["headers"],
        json={},
    )
    assert accept_resp.status_code == 201, accept_resp.text
    order = accept_resp.json()
    assert order["status"] == "ACCEPTED"
    assert order["buyer_organisation_id"] == buyer["organisation_id"]
    assert order["seller_organisation_id"] == seller["organisation_id"]
    assert order["offer_revision_number"] == 1
    assert order["quantity"] == "100.0000"
    assert order["delivery_terms"] == "FOB Nagpur"

    # Frozen commercial terms.
    pb = order["price_breakdown"]
    assert pb["material_price"] == "900.00"
    assert pb["freight"] == "50.00"
    assert pb["handling"] == "25.00"
    assert pb["taxes"] == "175.00"
    assert pb["supplier_contribution"] == "25.00"
    assert pb["total_estimated_price"] == "1125.00"
    assert isinstance(order["evidence_references"], list)
    assert order["material_profile_version"] == "1.0"

    # Offer and quote are now terminal.
    offer_check = client.get(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}", headers=buyer["headers"]
    )
    assert offer_check.json()["status"] == "ACCEPTED"
    quote_check = client.get(f"/api/v1/quotes/{quote_id}", headers=buyer["headers"])
    assert quote_check.json()["status"] == "AWARDED"


def test_accept_offer_is_idempotent_exactly_one_order(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )

    # Accept twice concurrently (sequentially here).
    first = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/accept",
        headers=buyer["headers"],
        json={},
    )
    assert first.status_code == 201, first.text
    first_order_id = first.json()["id"]

    second = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/accept",
        headers=buyer["headers"],
        json={},
    )
    assert second.status_code == 201, second.text
    second_order_id = second.json()["id"]

    # Exactly one order (same id returned both times).
    assert first_order_id == second_order_id

    orders_resp = client.get(
        "/api/v1/orders",
        headers=buyer["headers"],
        params={"role": "buyer"},
    )
    assert orders_resp.status_code == 200, orders_resp.text
    orders = [o for o in orders_resp.json()["items"] if o["offer_id"] == offer_id]
    assert len(orders) == 1


def test_seller_cannot_accept_own_offer(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )

    # Seller tries to accept their own offer (only buyer may).
    response = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/accept",
        headers=seller["headers"],
        json={},
    )
    assert response.status_code == 403, response.text


def test_buyer_can_reject_offer(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )

    reject_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/reject",
        headers=buyer["headers"],
        json={"reason": "Price too high."},
    )
    assert reject_resp.status_code == 200, reject_resp.text
    assert reject_resp.json()["status"] == "REJECTED"


def test_seller_can_withdraw_submitted_offer(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )

    withdraw_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/withdraw",
        headers=seller["headers"],
        json={"reason": "No longer available."},
    )
    assert withdraw_resp.status_code == 200, withdraw_resp.text
    assert withdraw_resp.json()["status"] == "WITHDRAWN"


def test_seller_can_counteroffer_creates_new_revision(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )

    # Seller counteroffers with revised price -> new revision 2, old is SUPERSEDED.
    counter_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/counteroffer",
        headers=seller["headers"],
        json={
            "material_price": "950.00",
            "total_estimated_price": "950.00",
            "currency": "INR",
        },
    )
    assert counter_resp.status_code == 200, counter_resp.text
    new_offer = counter_resp.json()
    assert new_offer["revision_number"] == 2
    assert new_offer["status"] == "SUBMITTED"
    assert new_offer["material_price"] == "950.00"

    # Original offer is SUPERSEDED (preserved, never overwritten).
    offers_resp = client.get(
        f"/api/v1/quotes/{quote_id}/offers", headers=buyer["headers"]
    )
    offers = offers_resp.json()
    assert len(offers) == 2
    rev1 = next(o for o in offers if o["revision_number"] == 1)
    rev2 = next(o for o in offers if o["revision_number"] == 2)
    assert rev1["status"] == "SUPERSEDED"
    assert rev1["material_price"] == "900.00"  # preserved
    assert rev2["status"] == "SUBMITTED"


def test_counteroffer_preserves_negotiation_history(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )

    # Multiple counteroffers: revision 2 then revision 3.
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/counteroffer",
        headers=seller["headers"],
        json={
            "material_price": "920.00",
            "total_estimated_price": "920.00",
            "currency": "INR",
        },
    )
    offers_after_2 = client.get(
        f"/api/v1/quotes/{quote_id}/offers", headers=buyer["headers"]
    ).json()
    rev2_id = next(o for o in offers_after_2 if o["revision_number"] == 2)["id"]

    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{rev2_id}/counteroffer",
        headers=seller["headers"],
        json={
            "material_price": "935.00",
            "total_estimated_price": "935.00",
            "currency": "INR",
        },
    )
    offers_after_3 = client.get(
        f"/api/v1/quotes/{quote_id}/offers", headers=buyer["headers"]
    ).json()
    revisions = {o["revision_number"]: o for o in offers_after_3}
    assert set(revisions.keys()) == {1, 2, 3}
    assert revisions[1]["status"] == "SUPERSEDED"
    assert revisions[2]["status"] == "SUPERSEDED"
    assert revisions[3]["status"] == "SUBMITTED"
    assert revisions[1]["material_price"] == "900.00"
    assert revisions[2]["material_price"] == "920.00"
    assert revisions[3]["material_price"] == "935.00"


# ---------------------------------------------------------------------------
# API: Order lifecycle transitions
# ---------------------------------------------------------------------------


def test_order_full_lifecycle_transitions(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )
    accept_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/accept",
        headers=buyer["headers"],
        json={},
    )
    order_id = accept_resp.json()["id"]

    # ACCEPTED -> SCHEDULED (buyer or seller)
    r = client.post(
        f"/api/v1/orders/{order_id}/transition",
        headers=seller["headers"],
        json={"to_status": "SCHEDULED", "comment": "Ready for dispatch."},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "SCHEDULED"

    # SCHEDULED -> IN_TRANSIT (seller only)
    r = client.post(
        f"/api/v1/orders/{order_id}/transition",
        headers=seller["headers"],
        json={"to_status": "IN_TRANSIT"},
    )
    assert r.status_code == 200, r.text

    # IN_TRANSIT -> DELIVERED (seller only)
    r = client.post(
        f"/api/v1/orders/{order_id}/transition",
        headers=seller["headers"],
        json={"to_status": "DELIVERED"},
    )
    assert r.status_code == 200, r.text

    # DELIVERED -> RECEIVED (buyer only)
    r = client.post(
        f"/api/v1/orders/{order_id}/transition",
        headers=buyer["headers"],
        json={"to_status": "RECEIVED"},
    )
    assert r.status_code == 200, r.text

    # RECEIVED -> CLOSED (buyer or seller)
    r = client.post(
        f"/api/v1/orders/{order_id}/transition",
        headers=buyer["headers"],
        json={"to_status": "CLOSED"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "CLOSED"


def test_order_history_records_every_transition(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )
    order_id = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/accept",
        headers=buyer["headers"],
        json={},
    ).json()["id"]

    client.post(
        f"/api/v1/orders/{order_id}/transition",
        headers=buyer["headers"],
        json={"to_status": "CANCELLED", "comment": "Buyer cancelled."},
    )

    history_resp = client.get(
        f"/api/v1/orders/{order_id}/history", headers=buyer["headers"]
    )
    assert history_resp.status_code == 200, history_resp.text
    history = history_resp.json()
    statuses = [h["to_status"] for h in history]
    assert "CANCELLED" in statuses
    cancelled = next(h for h in history if h["to_status"] == "CANCELLED")
    assert cancelled["actor_organisation_id"] == buyer["organisation_id"]
    assert cancelled["action"] == "order.cancelled"


def test_unauthorised_order_transition_rejected(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )
    order_id = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/accept",
        headers=buyer["headers"],
        json={},
    ).json()["id"]

    # A third organisation cannot transition the order.
    third = _register_verified_org(
        client,
        db_session,
        email="third@example.com",
        organisation_name="Third Org",
    )
    r = client.post(
        f"/api/v1/orders/{order_id}/transition",
        headers=third["headers"],
        json={"to_status": "CANCELLED"},
    )
    assert r.status_code in (403, 404), r.text


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------


def test_notifications_emitted_for_quote_and_offer_events(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    client.post(f"/api/v1/quotes/{quote_id}/submit", headers=buyer["headers"], json={})

    # Seller inbox should have QUOTE_RECEIVED.
    inbox = client.get("/api/v1/notifications", headers=seller["headers"])
    assert inbox.status_code == 200, inbox.text
    types = [n["type"] for n in inbox.json()["items"]]
    assert "QUOTE_RECEIVED" in types

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )

    # Buyer inbox should have OFFER_SUBMITTED.
    buyer_inbox = client.get("/api/v1/notifications", headers=buyer["headers"])
    assert buyer_inbox.status_code == 200, buyer_inbox.text
    buyer_types = [n["type"] for n in buyer_inbox.json()["items"]]
    assert "OFFER_SUBMITTED" in buyer_types

    # Accept -> ORDER_CREATED + OFFER_ACCEPTED notifications.
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/accept",
        headers=buyer["headers"],
        json={},
    )
    for org_headers in (buyer["headers"], seller["headers"]):
        org_notifications = client.get("/api/v1/notifications", headers=org_headers)
        assert org_notifications.status_code == 200
        org_types = [n["type"] for n in org_notifications.json()["items"]]
        assert "ORDER_CREATED" in org_types or "OFFER_ACCEPTED" in org_types


# ---------------------------------------------------------------------------
# Persistence: historical order unchanged when listing changes
# ---------------------------------------------------------------------------


def test_historical_order_preserves_frozen_terms_when_listing_changes(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )
    order_id = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/accept",
        headers=buyer["headers"],
        json={},
    ).json()["id"]

    order_before = client.get(
        f"/api/v1/orders/{order_id}", headers=buyer["headers"]
    ).json()

    # Mutate the underlying supply listing (asking price, quantity) as the
    # owning seller organisation (RLS update requires the owning tenant).
    set_tenant_context(db_session, seller["organisation_id"])
    listing = db_session.get(SupplyListing, scenario["supply_listing_id"])
    assert listing is not None
    listing.asking_price = Decimal("9999.00")
    listing.available_quantity = Decimal("1.0000")
    db_session.commit()

    order_after = client.get(
        f"/api/v1/orders/{order_id}", headers=buyer["headers"]
    ).json()

    # Historical order must not silently change.
    assert order_after["price_breakdown"] == order_before["price_breakdown"]
    assert order_after["quantity"] == order_before["quantity"]
    assert order_after["delivery_terms"] == order_before["delivery_terms"]
    assert (
        order_after["material_profile_version"]
        == order_before["material_profile_version"]
    )


# ---------------------------------------------------------------------------
# Offer expiry
# ---------------------------------------------------------------------------


def test_expired_offer_cannot_be_accepted(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
            "expires_at": (datetime.now(UTC) + timedelta(days=7)).isoformat(),
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )

    # Simulate elapsed time so the offer is past its expiry while still
    # satisfying the DB invariant expires_at > created_at.

    offer = db_session.get(OfferRevision, offer_id)
    assert offer is not None
    offer.created_at = datetime.now(UTC) - timedelta(days=2)
    offer.expires_at = datetime.now(UTC) - timedelta(days=1)
    db_session.commit()

    response = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/accept",
        headers=buyer["headers"],
        json={},
    )
    assert response.status_code == 422, response.text


# ---------------------------------------------------------------------------
# Order cancellation (terminal)
# ---------------------------------------------------------------------------


def test_order_cancellation_emits_notification(
    client: TestClient,
    db_session: Session,
) -> None:
    scenario = _seed_quote_scenario(client, db_session)
    buyer, seller = scenario["buyer"], scenario["seller"]

    create_resp = client.post(
        "/api/v1/quotes",
        headers=buyer["headers"],
        json={
            "seller_organisation_id": str(seller["organisation_id"]),
            "supply_listing_id": str(scenario["supply_listing_id"]),
            "demand_listing_id": str(scenario["demand_listing_id"]),
            "requested_quantity": "100.0000",
            "delivery_terms": "FOB Nagpur",
            "requested_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
            "expiry_date": (datetime.now(UTC) + timedelta(days=21)).isoformat(),
        },
    )
    quote_id = create_resp.json()["id"]
    _submit_quote(client, buyer["headers"], quote_id)

    offer_resp = client.post(
        f"/api/v1/quotes/{quote_id}/offers",
        headers=seller["headers"],
        json={
            "material_price": "900.00",
            "quantity": "100.0000",
            "unit": "TONNE",
            "total_estimated_price": "900.00",
            "currency": "INR",
        },
    )
    offer_id = offer_resp.json()["id"]
    client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/submit",
        headers=seller["headers"],
        json={},
    )
    order_id = client.post(
        f"/api/v1/quotes/{quote_id}/offers/{offer_id}/accept",
        headers=buyer["headers"],
        json={},
    ).json()["id"]

    # Cancel the order (buyer).
    r = client.post(
        f"/api/v1/orders/{order_id}/transition",
        headers=buyer["headers"],
        json={"to_status": "CANCELLED", "comment": "No longer needed."},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "CANCELLED"

    # Both parties should have ORDER_CANCELLED notifications.
    for org_headers in (buyer["headers"], seller["headers"]):
        notifications = client.get("/api/v1/notifications", headers=org_headers)
        assert notifications.status_code == 200
        types = [n["type"] for n in notifications.json()["items"]]
        assert "ORDER_CANCELLED" in types


__all__ = [
    "test_buyer_can_request_quote_from_match",
    "test_offer_state_machine",
    "test_order_state_machine",
    "test_quote_request_state_machine",
]
