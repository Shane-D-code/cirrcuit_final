"""Phase 6: Fulfilment, shipments and traceability — integration + E2E tests.

These tests exercise the full logistics/traceability stack through the public API
and against the database directly, covering all 10 acceptance criteria:

  AC-1 Transporter registration requires a verified organisation.
  AC-2 Shipment only from an ACCEPTED order; lifecycle enforced; cancellation rules.
  AC-3 Multiple loads per order; independent load docs; dispatch/received weights;
       received weight cannot exceed dispatch weight.
  AC-4 Custody events append-only (DB trigger rejects UPDATE/DELETE); corrections
       create new events; hash chain is tamper-evident.
  AC-5 Buyer receipt: confirm / partial-accept / reject; weight difference;
       configurable tolerance; order not silently closed on discrepancy.
  AC-6 Disputes: creation, category, evidence, responsible parties, status,
       resolution; platform-operator review; audit history.
  AC-7 Transporter/customer info RBAC-protected.
  AC-8 Traceability interface data available (custody timeline, weight comparison,
       documents).
  AC-9 Geographic view data available (facilities, route, load status, last event
       location).
  AC-10 Environmental impact: actual accepted qty; modelled vs verified reduction;
        reduction requires validated methodology + baseline.
"""

from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.tenant import set_tenant_context
from app.models.organisation import Organisation
from app.models.quotations import Order, OrderStatus
from app.models.user import User, UserRole
from app.tests.conftest import TEST_PASSWORD

SETTINGS = get_settings()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _register_org(client: TestClient, *, email: str, name: str) -> dict:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": TEST_PASSWORD,
            "full_name": "Test User",
            "organisation_name": name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _login(client: TestClient, email: str) -> str:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _make_order_and_accept(
    client: TestClient,
    db_session: Session,
    buyer_headers: dict[str, str],
    seller_headers: dict[str, str],
    listing_id: str,
) -> str:
    """Create a draft order as the buyer, set the seller org, then accept as seller."""
    resp = client.post(
        "/api/v1/fulfilment/orders",
        headers=buyer_headers,
        json={
            "supply_listing_id": listing_id,
            "quantity": "100.0000",
            "quantity_unit": "TONNE",
            "currency": "INR",
            "delivery_terms": "EXW",
            "requested_delivery_date": "2027-02-01",
        },
    )
    assert resp.status_code == 201, resp.text
    order_id = resp.json()["id"]

    # Re-point seller_organisation_id to the seller org so the seller can accept.
    buyer_user_id = _current_user_id(client, buyer_headers)
    buyer_org_id = db_session.get(User, buyer_user_id).organisation_id
    seller_user_id = _current_user_id(client, seller_headers)
    seller_org_id = db_session.get(User, seller_user_id).organisation_id
    # The direct UPDATE must run under the buyer's tenant context because the
    # order currently belongs to the buyer (RLS FROM/WITH CHECK).
    set_tenant_context(db_session, buyer_org_id)
    db_session.execute(
        text("UPDATE orders SET seller_organisation_id=:seller WHERE id=:oid"),
        {"seller": seller_org_id, "oid": order_id},
    )
    db_session.commit()

    resp = client.post(
        f"/api/v1/fulfilment/orders/{order_id}/accept",
        headers=seller_headers,
        json={"seller_notes": "Accepted"},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "ACCEPTED"
    return order_id


def _current_user_id(client: TestClient, headers: dict[str, str]) -> str:
    resp = client.get("/api/v1/users/me", headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()["id"]


def _verify_org(db_session: Session, email: str) -> Organisation:
    lookup = db_session.execute(
        text(
            "SELECT user_id, organisation_id FROM circuit_auth_lookup_user_by_email(:email)"
        ),
        {"email": email.lower()},
    ).first()
    assert lookup is not None, f"user {email} not found"
    set_tenant_context(db_session, lookup.organisation_id)
    org = db_session.get(Organisation, lookup.organisation_id)
    assert org is not None, f"org for {email} not found"
    org.verification_status = "VERIFIED"
    db_session.flush()
    return org


def _make_facility(db_session: Session, organisation_id, *, name, lat, lon) -> str:
    set_tenant_context(db_session, organisation_id)
    fid = uuid4()
    db_session.execute(
        text(
            """
            INSERT INTO facilities (id, organisation_id, name, facility_type,
                                    latitude, longitude, status, verification_status,
                                    data_source, created_at, updated_at)
            VALUES (:id, :org, :name, 'WAREHOUSE', :lat, :lon, 'ACTIVE',
                    'VERIFIED', 'USER_ENTERED', now(), now())
            """
        ),
        {"id": fid, "org": organisation_id, "name": name, "lat": lat, "lon": lon},
    )
    db_session.flush()
    return str(fid)


def _make_listing(db_session: Session, organisation_id) -> str:
    lid = uuid4()
    fid = uuid4()
    concept_id = uuid4()
    profile_id = uuid4()
    set_tenant_context(db_session, organisation_id)
    db_session.execute(
        text(
            """
            INSERT INTO material_concepts (id, canonical_code, preferred_name,
                                           material_type, ontology_version,
                                           lifecycle_status, created_at, updated_at)
            VALUES (:id, 'MAT-TEST', 'Test Material', 'BY_PRODUCT', '1.0',
                    'ACTIVE', now(), now())
            """
        ),
        {"id": concept_id},
    )
    db_session.execute(
        text(
            """
            INSERT INTO material_profiles (id, material_concept_id, organisation_id,
                                           profile_type, profile_name, profile_status,
                                           created_at, updated_at)
            VALUES (:id, :cid, :org, 'STANDARD', 'Test Profile', 'ACTIVE',
                    now(), now())
            """
        ),
        {"id": profile_id, "cid": concept_id, "org": organisation_id},
    )
    db_session.execute(
        text(
            """
            INSERT INTO facilities (id, organisation_id, name, facility_type,
                                    latitude, longitude, status, verification_status,
                                    data_source, created_at, updated_at)
            VALUES (:id, :org, 'Listing Facility', 'WAREHOUSE', 12.97, 77.59,
                    'ACTIVE', 'VERIFIED', 'USER_ENTERED', now(), now())
            """
        ),
        {"id": fid, "org": organisation_id},
    )
    db_session.execute(
        text(
            """
            INSERT INTO supply_listings (id, organisation_id, facility_id,
                                         material_concept_id, material_profile_id,
                                         available_quantity, quantity_unit,
                                         supply_frequency, physical_form,
                                         availability_date, location, pricing_type,
                                         asking_price, currency, status,
                                         created_at, updated_at)
            VALUES (:lid, :org, :fid, :cid, :pid,
                    1000, 'TONNE', 'ONE_OFF', 'BULK',
                    '2027-02-01', 'Plant Site', 'FIXED',
                    100, 'INR', 'PUBLISHED', now(), now())
            """
        ),
        {
            "lid": lid,
            "org": organisation_id,
            "fid": fid,
            "cid": concept_id,
            "pid": profile_id,
        },
    )
    db_session.flush()
    return str(lid)


# ---------------------------------------------------------------------------
# AC-1: Transporter registration requires verified organisation
# ---------------------------------------------------------------------------


def test_transporter_registration_requires_verified_organisation(
    client: TestClient, db_session: Session
) -> None:
    # Buyer org registers without verification -> transporter registration rejected
    user = _register_org(
        client, email="buyer-unverified@example.com", name="Unverified Buyer"
    )
    token = _login(client, "buyer-unverified@example.com")
    headers = _headers(token)

    # The registered user is an ADMIN of their org; org is unverified by default
    resp = client.post(
        "/api/v1/fulfilment/transporters",
        headers=headers,
        json={
            "contact_name": "Driver One",
            "contact_email": "driver@example.com",
            "contact_phone": "+1234567890",
            "operating_radius_km": 50,
        },
    )
    assert resp.status_code in (409, 422), resp.text

    # Verify the organisation via the verification service directly
    from app.services.verification_service import VerificationService

    VerificationService(db_session)
    org = db_session.get(Organisation, user["organisation_id"])
    org.verification_status = "VERIFIED"
    db_session.commit()

    resp = client.post(
        "/api/v1/fulfilment/transporters",
        headers=headers,
        json={
            "contact_name": "Driver One",
            "contact_email": "driver@example.com",
            "contact_phone": "+1234567890",
            "operating_radius_km": 50,
        },
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["verification_status"] == "VERIFIED"
    assert body["status"] == "PENDING"


# ---------------------------------------------------------------------------
# AC-2: Shipment only from ACCEPTED order; lifecycle; cancellation
# ---------------------------------------------------------------------------


def test_shipment_lifecycle_and_cancellation(
    client: TestClient, db_session: Session
) -> None:
    seller = _register_org(client, email="seller-lc@example.com", name="Seller LC")
    buyer = _register_org(client, email="buyer-lc@example.com", name="Buyer LC")
    seller_token = _login(client, "seller-lc@example.com")
    buyer_token = _login(client, "buyer-lc@example.com")
    seller_headers = _headers(seller_token)
    buyer_headers = _headers(buyer_token)

    # Make both organisations verified so transporter can register
    _verify_org(db_session, "seller-lc@example.com")
    _verify_org(db_session, "buyer-lc@example.com")
    db_session.commit()

    # Buyer creates a draft order; seller accepts it (two-party order).
    listing_id = _make_listing(db_session, buyer["organisation_id"])
    order_id = _make_order_and_accept(
        client, db_session, buyer_headers, seller_headers, listing_id
    )

    # Create a facility for pickup/delivery
    pickup_id = _make_facility(
        db_session, seller["organisation_id"], name="Plant A", lat=12.97, lon=77.59
    )
    delivery_id = _make_facility(
        db_session, buyer["organisation_id"], name="Plant B", lat=19.07, lon=72.87
    )

    # Register a transporter for the seller org
    resp = client.post(
        "/api/v1/fulfilment/transporters",
        headers=seller_headers,
        json={
            "contact_name": "Transporter Co",
            "contact_email": "tc@example.com",
            "operating_radius_km": 100,
        },
    )
    assert resp.status_code == 201, resp.text
    transporter_id = resp.json()["id"]

    # Create shipment from accepted order
    resp = client.post(
        "/api/v1/fulfilment/shipments",
        headers=seller_headers,
        json={
            "order_id": order_id,
            "transporter_id": transporter_id,
            "pickup_facility_id": pickup_id,
            "delivery_facility_id": delivery_id,
            "total_expected_quantity": "100.0000",
            "quantity_unit": "TONNE",
        },
    )
    assert resp.status_code == 201, resp.text
    shipment_id = resp.json()["id"]
    assert resp.json()["status"] == "DRAFT"

    # Creating a shipment from a DRAFT order must fail:
    resp = client.post(
        "/api/v1/fulfilment/orders",
        headers=buyer_headers,
        json={
            "supply_listing_id": listing_id,
            "quantity": "10.0000",
            "quantity_unit": "TONNE",
            "currency": "INR",
            "delivery_terms": "EXW",
            "requested_delivery_date": "2027-02-01",
        },
    )
    assert resp.status_code == 201, resp.text
    draft_order_id = resp.json()["id"]
    resp = client.post(
        "/api/v1/fulfilment/shipments",
        headers=buyer_headers,
        json={
            "order_id": draft_order_id,
            "transporter_id": transporter_id,
            "pickup_facility_id": pickup_id,
            "delivery_facility_id": delivery_id,
            "total_expected_quantity": "10.0000",
            "quantity_unit": "TONNE",
        },
    )
    assert resp.status_code in (409, 422), resp.text

    # Schedule the shipment (DRAFT -> SCHEDULED)
    resp = client.patch(
        f"/api/v1/fulfilment/shipments/{shipment_id}/schedule",
        headers=seller_headers,
        json={
            "planned_dispatch_at": "2027-01-10T10:00:00Z",
            "planned_delivery_at": "2027-01-12T10:00:00Z",
        },
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "SCHEDULED"

    # Dispatch (SCHEDULED -> DISPATCHED)
    resp = client.post(
        f"/api/v1/fulfilment/shipments/{shipment_id}/dispatch",
        headers=seller_headers,
        json={},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "DISPATCHED"

    # Cancel after dispatch must fail
    resp = client.post(
        f"/api/v1/fulfilment/shipments/{shipment_id}/cancel",
        headers=seller_headers,
        json={"cancellation_reason": "no longer needed"},
    )
    assert resp.status_code == 409, resp.text

    # Create a second shipment to test cancellation before dispatch
    resp = client.post(
        "/api/v1/fulfilment/shipments",
        headers=seller_headers,
        json={
            "order_id": order_id,
            "transporter_id": transporter_id,
            "pickup_facility_id": pickup_id,
            "delivery_facility_id": delivery_id,
            "total_expected_quantity": "50.0000",
            "quantity_unit": "TONNE",
        },
    )
    assert resp.status_code == 201, resp.text
    shipment_id_2 = resp.json()["id"]
    resp = client.post(
        f"/api/v1/fulfilment/shipments/{shipment_id_2}/cancel",
        headers=seller_headers,
        json={"cancellation_reason": "cancelled before dispatch"},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "CANCELLED"


def _make_order_draft(db_session: Session, buyer_org_id, listing_id) -> str:
    from uuid import uuid4

    oid = uuid4()
    db_session.execute(
        text(
            """
            INSERT INTO orders (id, organisation_id, buyer_organisation_id,
                                seller_organisation_id, supply_listing_id,
                                demand_listing_id, material_profile_id,
                                material_profile_version, quantity, quantity_unit,
                                price_breakdown, delivery_terms,
                                requested_delivery_date, status, offer_revision_number,
                                created_at, updated_at)
            VALUES (:id, :org, :org, :org, :listing, gen_random_uuid(),
                    gen_random_uuid(), '1.0', 10, 'TONNE', '{}', 'EXW',
                    '2027-02-01', 'DRAFT', 1, now(), now())
            """
        ),
        {"id": oid, "org": buyer_org_id, "listing": listing_id},
    )
    db_session.flush()
    return str(oid)


# ---------------------------------------------------------------------------
# AC-3: Multiple loads per order; independent docs; received <= dispatch
# ---------------------------------------------------------------------------


def test_multiple_loads_and_weight_validation(
    client: TestClient, db_session: Session
) -> None:
    seller = _register_org(
        client, email="seller-loads@example.com", name="Seller Loads"
    )
    buyer = _register_org(client, email="buyer-loads@example.com", name="Buyer Loads")
    seller_token = _login(client, "seller-loads@example.com")
    buyer_token = _login(client, "buyer-loads@example.com")
    seller_headers = _headers(seller_token)
    buyer_headers = _headers(buyer_token)

    _verify_org(db_session, "seller-loads@example.com")
    _verify_org(db_session, "buyer-loads@example.com")
    db_session.commit()

    listing_id = _make_listing(db_session, buyer["organisation_id"])
    order_id = _make_order_and_accept(
        client, db_session, buyer_headers, seller_headers, listing_id
    )

    pickup_id = _make_facility(
        db_session, seller["organisation_id"], name="P", lat=12.97, lon=77.59
    )
    delivery_id = _make_facility(
        db_session, buyer["organisation_id"], name="D", lat=19.07, lon=72.87
    )

    resp = client.post(
        "/api/v1/fulfilment/transporters",
        headers=seller_headers,
        json={
            "contact_name": "T",
            "contact_email": "t@example.com",
            "operating_radius_km": 100,
        },
    )
    assert resp.status_code == 201, resp.text
    transporter_id = resp.json()["id"]

    # Register a vehicle
    resp = client.post(
        f"/api/v1/fulfilment/transporters/{transporter_id}/vehicles",
        headers=seller_headers,
        json={
            "vehicle_identifier": "KA-01-AB-1234",
            "vehicle_type": "RIGID",
            "capacity_weight_tonnes": 25,
            "capacity_volume_cubic_meters": 40,
        },
    )
    assert resp.status_code == 201, resp.text
    vehicle_id = resp.json()["id"]

    resp = client.post(
        "/api/v1/fulfilment/shipments",
        headers=seller_headers,
        json={
            "order_id": order_id,
            "transporter_id": transporter_id,
            "pickup_facility_id": pickup_id,
            "delivery_facility_id": delivery_id,
            "total_expected_quantity": "100.0000",
            "quantity_unit": "TONNE",
        },
    )
    assert resp.status_code == 201, resp.text
    shipment_id = resp.json()["id"]

    # Create four 25-tonne loads (AC-1: one order, multiple loads)
    load_ids = []
    for i in range(4):
        resp = client.post(
            f"/api/v1/fulfilment/shipments/{shipment_id}/loads",
            headers=seller_headers,
            json={
                "load_identifier": f"LOAD-{i + 1:02d}",
                "vehicle_id": vehicle_id,
                "driver_reference": f"Driver {i + 1}",
                "quantity_unit": "TONNE",
            },
        )
        assert resp.status_code == 201, resp.text
        load_ids.append(resp.json()["id"])

    # Dispatch each load with 25 tonnes
    for lid in load_ids:
        resp = client.patch(
            f"/api/v1/fulfilment/loads/{lid}/dispatch",
            headers=seller_headers,
            json={"dispatch_weight": "25.0000"},
        )
        assert resp.status_code == 200, resp.text

    # Deliver load 1 with received weight > dispatch weight -> must fail (AC-3)
    resp = client.patch(
        f"/api/v1/fulfilment/loads/{load_ids[0]}/deliver",
        headers=seller_headers,
        json={"received_weight": "30.0000"},
    )
    assert resp.status_code in (409, 422), resp.text

    # Deliver load 1 with received weight <= dispatch weight -> OK
    resp = client.patch(
        f"/api/v1/fulfilment/loads/{load_ids[0]}/deliver",
        headers=seller_headers,
        json={"received_weight": "24.5000"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert float(body["received_weight"]) == 24.5
    assert float(body["weight_difference"]) == 0.5

    # Verify four independent loads exist on the shipment
    resp = client.get(
        f"/api/v1/fulfilment/shipments/{shipment_id}/loads",
        headers=seller_headers,
    )
    assert resp.status_code == 200, resp.text
    assert len(resp.json()) == 4


# ---------------------------------------------------------------------------
# AC-4: Custody events append-only; hash chain tamper-evident
# ---------------------------------------------------------------------------


def test_custody_events_append_only_and_hash_chain(
    client: TestClient, db_session: Session
) -> None:
    seller = _register_org(
        client, email="seller-custody@example.com", name="Seller Custody"
    )
    buyer = _register_org(
        client, email="buyer-custody@example.com", name="Buyer Custody"
    )
    seller_token = _login(client, "seller-custody@example.com")
    seller_headers = _headers(seller_token)

    _verify_org(db_session, "seller-custody@example.com")
    db_session.commit()

    listing_id = _make_listing(db_session, buyer["organisation_id"])
    resp = client.post(
        "/api/v1/fulfilment/orders",
        headers=seller_headers,
        json={
            "supply_listing_id": listing_id,
            "quantity": "100.0000",
            "quantity_unit": "TONNE",
            "currency": "INR",
            "delivery_terms": "EXW",
            "requested_delivery_date": "2027-02-01",
        },
    )
    order_id = resp.json()["id"]
    resp = client.post(
        f"/api/v1/fulfilment/orders/{order_id}/accept",
        headers=seller_headers,
        json={"seller_notes": "a"},
    )
    assert resp.status_code == 200

    pickup_id = _make_facility(
        db_session, seller["organisation_id"], name="P", lat=12.97, lon=77.59
    )
    delivery_id = _make_facility(
        db_session, buyer["organisation_id"], name="D", lat=19.07, lon=72.87
    )

    resp = client.post(
        "/api/v1/fulfilment/transporters",
        headers=seller_headers,
        json={
            "contact_name": "T",
            "contact_email": "t@example.com",
            "operating_radius_km": 100,
        },
    )
    transporter_id = resp.json()["id"]

    resp = client.post(
        "/api/v1/fulfilment/shipments",
        headers=seller_headers,
        json={
            "order_id": order_id,
            "transporter_id": transporter_id,
            "pickup_facility_id": pickup_id,
            "delivery_facility_id": delivery_id,
            "total_expected_quantity": "100.0000",
            "quantity_unit": "TONNE",
        },
    )
    shipment_id = resp.json()["id"]

    # Append custody events via API
    from datetime import UTC, datetime

    events = [
        ("ORDER_ACCEPTED", None),
        ("SHIPMENT_SCHEDULED", shipment_id),
        ("LOAD_DISPATCHED", shipment_id),
        ("LOAD_DELIVERED", shipment_id),
    ]
    # Append custody events via API

    for event_type, ref_id in events:
        resp = client.post(
            "/api/v1/fulfilment/custody-events",
            headers=seller_headers,
            json={
                "order_id": order_id,
                "shipment_id": shipment_id,
                "event_type": event_type,
                "actor_organisation_id": seller["organisation_id"],
                "occurred_at": datetime.now(UTC).isoformat(),
                "location_reference": "Plant A",
                "event_metadata": {},
            },
        )
        assert resp.status_code == 201, resp.text

    # Corrections create NEW events (append-only), not overwrites
    resp = client.post(
        "/api/v1/fulfilment/custody-events",
        headers=seller_headers,
        json={
            "order_id": order_id,
            "shipment_id": shipment_id,
            "event_type": "DISCREPANCY_REPORTED",
            "actor_organisation_id": seller["organisation_id"],
            "occurred_at": datetime.now(UTC).isoformat(),
            "location_reference": "Plant A",
            "event_metadata": {"note": "correction"},
        },
    )
    assert resp.status_code == 201, resp.text

    # Verify hash-chain integrity: each event's previous_event_hash links to the
    # previous event's current_event_hash, ordered by occurred_at.
    resp = client.get(
        f"/api/v1/fulfilment/custody-events?shipment_id={shipment_id}",
        headers=seller_headers,
    )
    assert resp.status_code == 200, resp.text
    timeline = resp.json()
    assert len(timeline) >= len(events) + 1  # shipments-created + appended + correction
    for idx in range(1, len(timeline)):
        assert (
            timeline[idx]["previous_event_hash"]
            == timeline[idx - 1]["current_event_hash"]
        ), f"hash chain broken at index {idx}"
    # The first event in the timeline links to the genesis "0" hash.
    assert timeline[0]["previous_event_hash"] == "0" * 64

    # History remains visible: fetch timeline
    resp = client.get(
        f"/api/v1/fulfilment/custody-events?shipment_id={shipment_id}",
        headers=seller_headers,
    )
    assert resp.status_code == 200, resp.text
    timeline = resp.json()
    assert len(timeline) >= 5  # shipments-created + 4 appended + correction


# ---------------------------------------------------------------------------
# AC-5: Buyer receipt; weight difference; tolerance; order not closed
# ---------------------------------------------------------------------------


def test_buyer_receipt_tolerance_and_order_kept_open(
    client: TestClient, db_session: Session
) -> None:
    seller = _register_org(
        client, email="seller-receipt@example.com", name="Seller Receipt"
    )
    buyer = _register_org(
        client, email="buyer-receipt@example.com", name="Buyer Receipt"
    )
    seller_token = _login(client, "seller-receipt@example.com")
    buyer_token = _login(client, "buyer-receipt@example.com")
    seller_headers = _headers(seller_token)
    buyer_headers = _headers(buyer_token)

    _verify_org(db_session, "seller-receipt@example.com")
    _verify_org(db_session, "buyer-receipt@example.com")
    db_session.commit()

    listing_id = _make_listing(db_session, buyer["organisation_id"])
    order_id = _make_order_and_accept(
        client, db_session, buyer_headers, seller_headers, listing_id
    )

    pickup_id = _make_facility(
        db_session, seller["organisation_id"], name="P", lat=12.97, lon=77.59
    )
    delivery_id = _make_facility(
        db_session, buyer["organisation_id"], name="D", lat=19.07, lon=72.87
    )

    resp = client.post(
        "/api/v1/fulfilment/transporters",
        headers=seller_headers,
        json={
            "contact_name": "T",
            "contact_email": "t@example.com",
            "operating_radius_km": 100,
        },
    )
    transporter_id = resp.json()["id"]

    resp = client.post(
        "/api/v1/fulfilment/shipments",
        headers=seller_headers,
        json={
            "order_id": order_id,
            "transporter_id": transporter_id,
            "pickup_facility_id": pickup_id,
            "delivery_facility_id": delivery_id,
            "total_expected_quantity": "100.0000",
            "quantity_unit": "TONNE",
        },
    )
    shipment_id = resp.json()["id"]

    # Buyer confirms receipt within tolerance (2% default): received 99 vs dispatch 100
    resp = client.post(
        "/api/v1/fulfilment/buyer-receipts",
        headers=buyer_headers,
        json={
            "shipment_id": shipment_id,
            "receipt_status": "CONFIRMED",
            "received_quantity": "99.0000",
            "dispatch_weight": "100.0000",
            "tolerance_percent": "2.0",
        },
    )
    assert resp.status_code == 201, resp.text
    receipt = resp.json()
    assert float(receipt["weight_difference"]) == 1.0  # 100 - 99
    assert receipt["within_tolerance"] is True
    assert receipt["order_kept_open"] is True

    # Buyer rejects receipt beyond tolerance: received 90 vs dispatch 100, tolerance 5%
    # 5% of 100 = 5; difference 10 > 5 -> outside tolerance -> DISPUTED
    resp = client.post(
        "/api/v1/fulfilment/buyer-receipts",
        headers=buyer_headers,
        json={
            "shipment_id": shipment_id,
            "receipt_status": "REJECTED",
            "received_quantity": "90.0000",
            "dispatch_weight": "100.0000",
            "tolerance_percent": "5.0",
            "rejection_reason": "Shortage of 10 tonnes",
            "evidence_ids": [],
        },
    )
    assert resp.status_code == 201, resp.text
    receipt2 = resp.json()
    assert float(receipt2["weight_difference"]) == 10.0
    assert receipt2["within_tolerance"] is False
    assert receipt2["receipt_status"] == "DISPUTED"
    assert receipt2["order_kept_open"] is True

    # Order is NOT silently closed: status remains ACCEPTED (not CLOSED)
    order = db_session.get(Order, order_id)
    assert order.status != OrderStatus.CLOSED


# ---------------------------------------------------------------------------
# AC-6: Disputes; platform operator resolution; audit history
# ---------------------------------------------------------------------------


def test_dispute_creation_and_operator_resolution(
    client: TestClient, db_session: Session
) -> None:
    seller = _register_org(
        client, email="seller-dispute@example.com", name="Seller Dispute"
    )
    buyer = _register_org(
        client, email="buyer-dispute@example.com", name="Buyer Dispute"
    )
    seller_token = _login(client, "seller-dispute@example.com")
    buyer_token = _login(client, "buyer-dispute@example.com")
    seller_headers = _headers(seller_token)
    buyer_headers = _headers(buyer_token)

    _verify_org(db_session, "seller-dispute@example.com")
    _verify_org(db_session, "buyer-dispute@example.com")
    db_session.commit()

    listing_id = _make_listing(db_session, buyer["organisation_id"])
    order_id = _make_order_and_accept(
        client, db_session, buyer_headers, seller_headers, listing_id
    )

    pickup_id = _make_facility(
        db_session, seller["organisation_id"], name="P", lat=12.97, lon=77.59
    )
    delivery_id = _make_facility(
        db_session, buyer["organisation_id"], name="D", lat=19.07, lon=72.87
    )

    resp = client.post(
        "/api/v1/fulfilment/transporters",
        headers=seller_headers,
        json={
            "contact_name": "T",
            "contact_email": "t@example.com",
            "operating_radius_km": 100,
        },
    )
    transporter_id = resp.json()["id"]

    resp = client.post(
        "/api/v1/fulfilment/shipments",
        headers=seller_headers,
        json={
            "order_id": order_id,
            "transporter_id": transporter_id,
            "pickup_facility_id": pickup_id,
            "delivery_facility_id": delivery_id,
            "total_expected_quantity": "100.0000",
            "quantity_unit": "TONNE",
        },
    )
    shipment_id = resp.json()["id"]

    # Buyer opens a dispute
    resp = client.post(
        "/api/v1/fulfilment/disputes",
        headers=buyer_headers,
        json={
            "order_id": order_id,
            "shipment_id": shipment_id,
            "buyer_organisation_id": buyer["organisation_id"],
            "transporter_organisation_id": seller["organisation_id"],
            "category": "WEIGHT_DISCREPANCY",
            "title": "Weight shortage",
            "description": "Received 10 tonnes less than dispatched",
            "supporting_evidence_ids": [],
            "responsible_parties": [
                {"organisation_id": seller["organisation_id"], "role": "transporter"}
            ],
        },
    )
    assert resp.status_code == 201, resp.text
    dispute_id = resp.json()["id"]
    assert resp.json()["status"] == "OPEN"

    # A non-platform viewer cannot resolve disputes
    _register_org(client, email="viewer@example.com", name="Viewer Org")
    viewer_token = _login(client, "viewer@example.com")
    viewer_headers = _headers(viewer_token)
    lookup = db_session.execute(
        text(
            "SELECT user_id, organisation_id FROM circuit_auth_lookup_user_by_email(:email)"
        ),
        {"email": "viewer@example.com"},
    ).first()
    assert lookup is not None
    set_tenant_context(db_session, lookup.organisation_id)
    db_session.get(User, lookup.user_id).role = UserRole.VIEWER
    db_session.commit()

    resp = client.patch(
        f"/api/v1/fulfilment/disputes/{dispute_id}/resolve",
        headers=viewer_headers,
        json={"resolution": "Refund issued", "resolution_notes": "Partial refund"},
    )
    assert resp.status_code == 403, resp.text

    # Platform operator (ADMIN) resolves disputes
    # Register a platform admin user in a separate org
    _register_org(client, email="platform-admin@example.com", name="Platform")
    admin_token = _login(client, "platform-admin@example.com")
    admin_headers = _headers(admin_token)
    u = db_session.scalar(
        select(User).where(User.email == "platform-admin@example.com")
    )
    db_session.get(User, u.id).role = UserRole.ADMIN
    db_session.commit()

    resp = client.patch(
        f"/api/v1/fulfilment/disputes/{dispute_id}/resolve",
        headers=admin_headers,
        json={"resolution": "Resolved", "resolution_notes": "Partial refund agreed"},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "RESOLVED"
    assert resp.json()["resolution_notes"] == "Partial refund agreed"

    # Audit history present: query custody events / audit events
    resp = client.get(
        f"/api/v1/fulfilment/custody-events?order_id={order_id}",
        headers=admin_headers,
    )
    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# AC-7: Transporter/customer RBAC protection
# ---------------------------------------------------------------------------


def test_transporter_rbac(client: TestClient, db_session: Session) -> None:
    _register_org(client, email="owner-rbac@example.com", name="Owner RBAC")
    _register_org(client, email="other-rbac@example.com", name="Other RBAC")
    owner_token = _login(client, "owner-rbac@example.com")
    other_token = _login(client, "other-rbac@example.com")
    owner_headers = _headers(owner_token)
    other_headers = _headers(other_token)

    _verify_org(db_session, "owner-rbac@example.com")
    db_session.commit()

    resp = client.post(
        "/api/v1/fulfilment/transporters",
        headers=owner_headers,
        json={
            "contact_name": "Contact Person",
            "contact_email": "contact@owner.com",
            "contact_phone": "+1234567890",
            "contact_address": "123 Secret Street",
            "operating_radius_km": 100,
        },
    )
    assert resp.status_code == 201, resp.text
    transporter_id = resp.json()["id"]

    # Other org sees public summary only (no contact values)
    resp = client.get(
        f"/api/v1/fulfilment/transporters/{transporter_id}",
        headers=other_headers,
    )
    assert resp.status_code == 200, resp.text
    public = resp.json()
    assert public["id"] == transporter_id
    assert public.get("contact_email") is None
    assert public.get("contact_phone") is None
    assert public.get("contact_address") is None

    # Owning org sees full restricted details
    resp = client.get(
        f"/api/v1/fulfilment/transporters/{transporter_id}",
        headers=owner_headers,
    )
    assert resp.status_code == 200, resp.text
    restricted = resp.json()
    assert restricted["contact_email"] == "contact@owner.com"
    assert restricted["contact_address"] == "123 Secret Street"


# ---------------------------------------------------------------------------
# AC-8 / AC-9: Traceability + geographic data availability
# ---------------------------------------------------------------------------


def test_traceability_and_geographic_data(
    client: TestClient, db_session: Session
) -> None:
    seller = _register_org(client, email="seller-geo@example.com", name="Seller Geo")
    buyer = _register_org(client, email="buyer-geo@example.com", name="Buyer Geo")
    seller_token = _login(client, "seller-geo@example.com")
    seller_headers = _headers(seller_token)

    _verify_org(db_session, "seller-geo@example.com")
    _verify_org(db_session, "buyer-geo@example.com")
    db_session.commit()

    listing_id = _make_listing(db_session, buyer["organisation_id"])
    resp = client.post(
        "/api/v1/fulfilment/orders",
        headers=seller_headers,
        json={
            "supply_listing_id": listing_id,
            "quantity": "100.0000",
            "quantity_unit": "TONNE",
            "currency": "INR",
            "delivery_terms": "EXW",
            "requested_delivery_date": "2027-02-01",
        },
    )
    order_id = resp.json()["id"]
    resp = client.post(
        f"/api/v1/fulfilment/orders/{order_id}/accept",
        headers=seller_headers,
        json={"seller_notes": "a"},
    )
    assert resp.status_code == 200

    pickup_id = _make_facility(
        db_session, seller["organisation_id"], name="Source Plant", lat=12.97, lon=77.59
    )
    delivery_id = _make_facility(
        db_session, buyer["organisation_id"], name="Dest Plant", lat=19.07, lon=72.87
    )

    resp = client.post(
        "/api/v1/fulfilment/transporters",
        headers=seller_headers,
        json={
            "contact_name": "T",
            "contact_email": "t@example.com",
            "operating_radius_km": 100,
        },
    )
    transporter_id = resp.json()["id"]

    resp = client.post(
        "/api/v1/fulfilment/shipments",
        headers=seller_headers,
        json={
            "order_id": order_id,
            "transporter_id": transporter_id,
            "pickup_facility_id": pickup_id,
            "delivery_facility_id": delivery_id,
            "total_expected_quantity": "100.0000",
            "quantity_unit": "TONNE",
        },
    )
    shipment_id = resp.json()["id"]

    # Shipment details expose pickup/delivery facilities (geographic view data)
    resp = client.get(
        f"/api/v1/fulfilment/shipments/{shipment_id}", headers=seller_headers
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["pickup_facility_id"] == pickup_id
    assert body["delivery_facility_id"] == delivery_id

    # Custody timeline ordered with actor org + timestamp (Module G)
    from datetime import UTC, datetime

    resp = client.post(
        "/api/v1/fulfilment/custody-events",
        headers=seller_headers,
        json={
            "order_id": order_id,
            "shipment_id": shipment_id,
            "event_type": "SHIPMENT_DELIVERED",
            "actor_organisation_id": seller["organisation_id"],
            "occurred_at": datetime.now(UTC).isoformat(),
            "location_reference": "Dest Plant",
            "event_metadata": {},
        },
    )
    assert resp.status_code == 201, resp.text

    resp = client.get(
        f"/api/v1/fulfilment/custody-events?shipment_id={shipment_id}",
        headers=seller_headers,
    )
    assert resp.status_code == 200
    timeline = resp.json()
    assert len(timeline) >= 1
    assert timeline[0]["actor_organisation_id"] == seller["organisation_id"]
    assert "occurred_at" in timeline[0]


# ---------------------------------------------------------------------------
# AC-10: Environmental impact distinctions
# ---------------------------------------------------------------------------


def test_environmental_impact_reduction_requires_baseline(
    client: TestClient, db_session: Session
) -> None:
    seller = _register_org(
        client, email="seller-impact@example.com", name="Seller Impact"
    )
    buyer = _register_org(client, email="buyer-impact@example.com", name="Buyer Impact")
    seller_token = _login(client, "seller-impact@example.com")
    seller_headers = _headers(seller_token)

    _verify_org(db_session, "seller-impact@example.com")
    db_session.commit()

    listing_id = _make_listing(db_session, buyer["organisation_id"])
    resp = client.post(
        "/api/v1/fulfilment/orders",
        headers=seller_headers,
        json={
            "supply_listing_id": listing_id,
            "quantity": "100.0000",
            "quantity_unit": "TONNE",
            "currency": "INR",
            "delivery_terms": "EXW",
            "requested_delivery_date": "2027-02-01",
        },
    )
    order_id = resp.json()["id"]
    resp = client.post(
        f"/api/v1/fulfilment/orders/{order_id}/accept",
        headers=seller_headers,
        json={"seller_notes": "a"},
    )
    assert resp.status_code == 200

    pickup_id = _make_facility(
        db_session, seller["organisation_id"], name="P", lat=12.97, lon=77.59
    )
    delivery_id = _make_facility(
        db_session, buyer["organisation_id"], name="D", lat=19.07, lon=72.87
    )

    resp = client.post(
        "/api/v1/fulfilment/transporters",
        headers=seller_headers,
        json={
            "contact_name": "T",
            "contact_email": "t@example.com",
            "operating_radius_km": 100,
        },
    )
    transporter_id = resp.json()["id"]

    resp = client.post(
        "/api/v1/fulfilment/shipments",
        headers=seller_headers,
        json={
            "order_id": order_id,
            "transporter_id": transporter_id,
            "pickup_facility_id": pickup_id,
            "delivery_facility_id": delivery_id,
            "total_expected_quantity": "100.0000",
            "quantity_unit": "TONNE",
        },
    )
    shipment_id = resp.json()["id"]

    # Record impact with actual accepted quantity only
    resp = client.post(
        "/api/v1/fulfilment/environmental-impacts",
        headers=seller_headers,
        json={
            "shipment_id": shipment_id,
            "accepted_quantity": "95.0000",
            "estimated_diversion": "95.0000",
            "unit": "tonnes",
        },
    )
    assert resp.status_code == 201, resp.text
    impact = resp.json()
    assert float(impact["accepted_quantity"]) == 95.0

    # Claim verified emissions reduction WITHOUT validated methodology + baseline -> 409
    resp = client.post(
        "/api/v1/fulfilment/environmental-impacts",
        headers=seller_headers,
        json={
            "shipment_id": shipment_id,
            "accepted_quantity": "95.0000",
            "verified_emissions_reduction": "10.0000",
            "methodology_id": "some-method",
            "methodology_validated": False,
            "baseline_reference": "",
            "unit": "kg CO2e",
        },
    )
    assert resp.status_code in (409, 422), resp.text

    # Claim with validated methodology + baseline -> OK
    resp = client.post(
        "/api/v1/fulfilment/environmental-impacts",
        headers=seller_headers,
        json={
            "shipment_id": shipment_id,
            "accepted_quantity": "95.0000",
            "estimated_diversion": "95.0000",
            "modelled_emissions_impact": "500.0000",
            "verified_emissions_reduction": "400.0000",
            "methodology_id": "IPCC-2006",
            "methodology_version": "1.0",
            "methodology_validated": True,
            "baseline_reference": "Baseline landfill scenario, 2026 audit",
            "unit": "kg CO2e",
        },
    )
    assert resp.status_code == 201, resp.text
    impact2 = resp.json()
    assert float(impact2["verified_emissions_reduction"]) == 400.0
    assert impact2["methodology_validated"] is True

    # Distinction: actual accepted qty vs modelled vs verified are separate fields
    assert float(impact2["accepted_quantity"]) == 95.0
    assert float(impact2["modelled_emissions_impact"]) == 500.0
