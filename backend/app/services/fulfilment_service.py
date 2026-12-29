"""Phase 6: Fulfilment service layer.

Business logic for transporter management, shipments, loads, chain of custody,
buyer receipts, disputes and environmental impact. Every mutation records an
audit event via :func:`app.services.audit_service.record_audit_event`.

Role-based access control:
* Transporter/customer contact and assignment details are restricted to the
  owning organisation and platform admins (``require_roles(ADMIN)`` or the
  caller's organisation matches).
* Dispute resolution is platform-admin only.
* Shipment creation requires an ACCEPTED order.
* Buyer receipt actions are restricted to the buyer organisation.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import or_, select, text
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.models.fulfilment import (
    BuyerReceipt,
    CustodyEvent,
    CustodyEventType,
    Dispute,
    DisputeStatus,
    EnvironmentalImpact,
    Load,
    LoadStatus,
    RateCard,
    ReceiptStatus,
    ServiceArea,
    Shipment,
    ShipmentStatus,
    Transporter,
    TransporterPermit,
    TransporterStatus,
    Vehicle,
)
from app.models.quotations import Order, OrderStatus
from app.models.user import User, UserRole
from app.repositories.fulfilment_repository import (
    BuyerReceiptRepository,
    CustodyEventRepository,
    DisputeRepository,
    EnvironmentalImpactRepository,
    LoadRepository,
    OrderRepository,
    RateCardRepository,
    ServiceAreaRepository,
    ShipmentRepository,
    TransporterPermitRepository,
    TransporterRepository,
    VehicleRepository,
)
from app.services.audit_service import record_audit_event

_DEFAULT_TOLERANCE_PERCENT = Decimal("2.0")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _jsonify(value: Any) -> Any:
    """Recursively convert Decimal values to strings for JSON/JSONB serialization."""
    from decimal import Decimal

    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {k: _jsonify(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_jsonify(v) for v in value]
    return value


def _canonical_event_payload(event: dict[str, Any]) -> str:
    """Canonical JSON-ish payload used as input to the hash chain."""
    import json

    return json.dumps(_jsonify(event), sort_keys=True, separators=(",", ":"))


def _compute_current_hash(previous_hash: str, payload: dict[str, Any]) -> str:
    return sha256(
        (previous_hash + _canonical_event_payload(payload)).encode("utf-8")
    ).hexdigest()


def _require_role_or_org(actor: User, organisation_id: UUID) -> None:
    if actor.role is UserRole.ADMIN:
        return
    if actor.organisation_id != organisation_id:
        raise ForbiddenError(
            "insufficient_permissions",
            "You do not have permission to access this resource.",
        )


def _public_or_restricted_transporter(
    actor: User, transporter: Transporter
) -> dict[str, Any]:
    base = {
        "id": transporter.id,
        "organisation_id": transporter.organisation_id,
        "status": transporter.status,
        "verification_status": transporter.verification_status,
        "operating_radius_km": transporter.operating_radius_km,
        "preferred_vehicle_types": transporter.preferred_vehicle_types or [],
        "is_active": transporter.is_active,
        "created_at": transporter.created_at,
        "contact_name": None,
        "contact_email": None,
        "contact_phone": None,
        "contact_address": None,
    }
    if actor.organisation_id == transporter.organisation_id:
        base.update(
            {
                "contact_name": transporter.contact_name,
                "contact_email": transporter.contact_email,
                "contact_phone": transporter.contact_phone,
                "contact_address": transporter.contact_address,
                "updated_at": transporter.updated_at,
            }
        )
    return base


# ===========================================================================
# Module A — Transporter management
# ===========================================================================


class TransporterService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._transporters = TransporterRepository(session)
        self._permits = TransporterPermitRepository(session)
        self._service_areas = ServiceAreaRepository(session)
        self._vehicles = VehicleRepository(session)
        self._rate_cards = RateCardRepository(session)

    def register_transporter(self, actor: User, payload: Any) -> Transporter:
        organisation = actor.organisation
        if organisation is None or not organisation.is_active:
            raise ForbiddenError(
                "organisation_inactive", "Your organisation is not active."
            )
        if organisation.verification_status != "VERIFIED":
            raise ValidationError(
                "organisation_not_verified",
                "Organisation must be verified before registering a transporter profile.",
            )
        existing = self._transporters.get_by_organisation(organisation.id)
        if existing is not None:
            raise ConflictError(
                "transporter_exists",
                "A transporter profile already exists for this organisation.",
            )

        transporter = Transporter(
            organisation_id=organisation.id,
            status=TransporterStatus.PENDING,
            verification_status="VERIFIED",
            contact_name=getattr(payload, "contact_name", None),
            contact_email=getattr(payload, "contact_email", None),
            contact_phone=getattr(payload, "contact_phone", None),
            contact_address=getattr(payload, "contact_address", None),
            operating_radius_km=getattr(payload, "operating_radius_km", None),
            preferred_vehicle_types=getattr(payload, "preferred_vehicle_types", None),
            notes=getattr(payload, "notes", None),
        )
        self._transporters.add(transporter)
        record_audit_event(
            self._session,
            organisation_id=organisation.id,
            actor_user_id=actor.id,
            action="transporter.registered",
            entity_type="transporter",
            entity_id=transporter.id,
            metadata={"status": transporter.status},
        )
        self._session.commit()
        self._session.refresh(transporter)
        return transporter

    def get_transporter(self, actor: User, transporter_id: UUID) -> dict[str, Any]:
        transporter = self._transporters.get_by_id(transporter_id)
        if transporter is None:
            raise NotFoundError("transporter_not_found", "Transporter not found.")
        _require_role_or_org(actor, transporter.organisation_id)
        return _public_or_restricted_transporter(actor, transporter)

    def update_transporter(
        self, actor: User, transporter_id: UUID, payload: Any
    ) -> Transporter:
        transporter = self._transporters.get_by_id(transporter_id)
        if transporter is None:
            raise NotFoundError("transporter_not_found", "Transporter not found.")
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != transporter.organisation_id
        ):
            raise ForbiddenError(
                "insufficient_permissions",
                "Only the owning organisation or platform admins may update a transporter.",
            )

        changed: list[str] = []
        for field in (
            "contact_name",
            "contact_email",
            "contact_phone",
            "contact_address",
            "operating_radius_km",
            "preferred_vehicle_types",
            "notes",
        ):
            value = getattr(payload, field, None)
            if value is not None:
                setattr(transporter, field, value)
                changed.append(field)
        if "is_active" in getattr(payload, "model_fields_set", set()):
            transporter.is_active = bool(payload.is_active)  # type: ignore[attr-defined]
            changed.append("is_active")

        if not changed:
            return transporter

        record_audit_event(
            self._session,
            organisation_id=transporter.organisation_id,
            actor_user_id=actor.id,
            action="transporter.updated",
            entity_type="transporter",
            entity_id=transporter.id,
            metadata={"fields": changed},
        )
        self._transporters.save(transporter)
        self._session.commit()
        self._session.refresh(transporter)
        return transporter

    def verify_transporter(self, actor: User, transporter_id: UUID) -> Transporter:
        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only platform operators may verify transporters.",
            )
        transporter = self._transporters.get_by_id(transporter_id)
        if transporter is None:
            raise NotFoundError("transporter_not_found", "Transporter not found.")
        transporter.status = TransporterStatus.VERIFIED
        record_audit_event(
            self._session,
            organisation_id=transporter.organisation_id,
            actor_user_id=actor.id,
            action="transporter.verified",
            entity_type="transporter",
            entity_id=transporter.id,
            metadata={"actor_organisation": str(actor.organisation_id)},
        )
        self._transporters.save(transporter)
        self._session.commit()
        self._session.refresh(transporter)
        return transporter

    def list_transporters(self, actor: User) -> list[dict[str, Any]]:
        """Public summaries for all transporters (contact details excluded)."""
        # Without an organisation scope the service layer cannot enforce RLS
        # meaningfully here; callers filter at the application layer via the
        # public summary shape. Returning every transporter's public summary is
        # intentional for discovery; sensitive fields are never included.
        transporters = self._session.scalars(select(Transporter)).all()
        return [t.public_summary for t in transporters]

    # --- sub-resources ---

    def create_permit(
        self, actor: User, transporter_id: UUID, payload: Any
    ) -> TransporterPermit:
        from app.models.permit import PermitReviewStatus

        transporter = self._transporters.get_by_id(transporter_id)
        if transporter is None:
            raise NotFoundError("transporter_not_found", "Transporter not found.")
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != transporter.organisation_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your transporter.")

        permit = TransporterPermit(
            transporter_id=transporter.id,
            organisation_id=transporter.organisation_id,
            permit_type=payload.permit_type,
            permit_reference=payload.permit_reference,
            issuing_authority=payload.issuing_authority,
            issue_date=payload.issue_date,
            expiry_date=payload.expiry_date,
            supporting_document_id=payload.supporting_document_id,
            review_status=PermitReviewStatus.PENDING,
        )
        self._permits.add(permit)
        record_audit_event(
            self._session,
            organisation_id=transporter.organisation_id,
            actor_user_id=actor.id,
            action="transporter.permit_created",
            entity_type="transporter_permit",
            entity_id=permit.id,
            metadata={"permit_type": permit.permit_type},
        )
        self._session.commit()
        self._session.refresh(permit)
        return permit

    def create_service_area(
        self, actor: User, transporter_id: UUID, payload: Any
    ) -> ServiceArea:
        transporter = self._transporters.get_by_id(transporter_id)
        if transporter is None:
            raise NotFoundError("transporter_not_found", "Transporter not found.")
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != transporter.organisation_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your transporter.")

        area = ServiceArea(
            transporter_id=transporter.id,
            organisation_id=transporter.organisation_id,
            name=payload.name,
            countries=payload.countries,
            states=payload.states,
            is_active=bool(payload.is_active)
            if payload.is_active is not None
            else True,
        )
        self._service_areas.add(area)
        record_audit_event(
            self._session,
            organisation_id=transporter.organisation_id,
            actor_user_id=actor.id,
            action="transporter.service_area_created",
            entity_type="service_area",
            entity_id=area.id,
            metadata={"name": area.name},
        )
        self._session.commit()
        self._session.refresh(area)
        return area

    def create_vehicle(
        self, actor: User, transporter_id: UUID, payload: Any
    ) -> Vehicle:
        transporter = self._transporters.get_by_id(transporter_id)
        if transporter is None:
            raise NotFoundError("transporter_not_found", "Transporter not found.")
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != transporter.organisation_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your transporter.")

        vehicle = Vehicle(
            transporter_id=transporter.id,
            organisation_id=transporter.organisation_id,
            vehicle_identifier=payload.vehicle_identifier,
            vehicle_type=payload.vehicle_type,
            capacity_weight_tonnes=float(payload.capacity_weight_tonnes or 0),
            capacity_volume_cubic_meters=float(
                payload.capacity_volume_cubic_meters or 0
            ),
            driver_name=payload.driver_name,
            driver_licence=payload.driver_licence,
        )
        self._vehicles.add(vehicle)
        record_audit_event(
            self._session,
            organisation_id=transporter.organisation_id,
            actor_user_id=actor.id,
            action="transporter.vehicle_created",
            entity_type="vehicle",
            entity_id=vehicle.id,
            metadata={"vehicle_identifier": vehicle.vehicle_identifier},
        )
        self._session.commit()
        self._session.refresh(vehicle)
        return vehicle

    def create_rate_card(
        self, actor: User, transporter_id: UUID, payload: Any
    ) -> RateCard:
        transporter = self._transporters.get_by_id(transporter_id)
        if transporter is None:
            raise NotFoundError("transporter_not_found", "Transporter not found.")
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != transporter.organisation_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your transporter.")

        rate_card = RateCard(
            transporter_id=transporter.id,
            organisation_id=transporter.organisation_id,
            name=payload.name,
            origin_zone=payload.origin_zone,
            destination_zone=payload.destination_zone,
            rate_per_tonne_km=float(payload.rate_per_tonne_km or 0),
            minimum_charge=float(payload.minimum_charge or 0),
            currency=payload.currency,
            effective_from=payload.effective_from,
            effective_to=payload.effective_to,
            is_active=True,
        )
        self._rate_cards.add(rate_card)
        record_audit_event(
            self._session,
            organisation_id=transporter.organisation_id,
            actor_user_id=actor.id,
            action="transporter.rate_card_created",
            entity_type="rate_card",
            entity_id=rate_card.id,
            metadata={"name": rate_card.name},
        )
        self._session.commit()
        self._session.refresh(rate_card)
        return rate_card

    def list_permits(
        self, actor: User, transporter_id: UUID
    ) -> list[TransporterPermit]:
        transporter = self._transporters.get_by_id(transporter_id)
        if transporter is None:
            raise NotFoundError("transporter_not_found", "Transporter not found.")
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != transporter.organisation_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your transporter.")
        return self._permits.list_for_transporter(transporter_id)

    def list_service_areas(
        self, actor: User, transporter_id: UUID
    ) -> list[ServiceArea]:
        transporter = self._transporters.get_by_id(transporter_id)
        if transporter is None:
            raise NotFoundError("transporter_not_found", "Transporter not found.")
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != transporter.organisation_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your transporter.")
        return self._service_areas.list_for_transporter(transporter_id)

    def list_vehicles(self, actor: User, transporter_id: UUID) -> list[Vehicle]:
        transporter = self._transporters.get_by_id(transporter_id)
        if transporter is None:
            raise NotFoundError("transporter_not_found", "Transporter not found.")
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != transporter.organisation_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your transporter.")
        return self._vehicles.list_for_transporter(transporter_id)

    def list_rate_cards(self, actor: User, transporter_id: UUID) -> list[RateCard]:
        transporter = self._transporters.get_by_id(transporter_id)
        if transporter is None:
            raise NotFoundError("transporter_not_found", "Transporter not found.")
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != transporter.organisation_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your transporter.")
        return self._rate_cards.list_for_transporter(transporter_id)


# ===========================================================================
# Module B — Order / Shipment management
# ===========================================================================


class OrderService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._orders = OrderRepository(session)

    def create_order(self, actor: User, payload: Any) -> Order:
        organisation = actor.organisation
        if organisation is None or not organisation.is_active:
            raise ForbiddenError(
                "organisation_inactive", "Your organisation is not active."
            )
        seller_org_id = (
            payload.seller_organisation_id
            if getattr(payload, "seller_organisation_id", None) is not None
            else organisation.id
        )

        demand_listing_id = payload.demand_listing_id
        material_profile_id = None
        if demand_listing_id is None:
            # Create a minimal demand listing so the order satisfies its NOT NULL FK.
            demand_listing_id, material_profile_id = self._ensure_demand_listing(
                organisation.id
            )
        if material_profile_id is None:
            material_profile_id = uuid4()
            self._session.execute(
                text(
                    """
                    INSERT INTO material_profiles (id, material_concept_id,
                                                   organisation_id, profile_type,
                                                   profile_name, profile_status,
                                                   created_at, updated_at)
                    VALUES (:id, :cid, :org, 'STANDARD', 'Order Profile', 'ACTIVE',
                            now(), now())
                    """
                ),
                {
                    "id": material_profile_id,
                    "cid": uuid4(),
                    "org": organisation.id,
                },
            )
            self._session.flush()

        order = Order(
            organisation_id=organisation.id,
            buyer_organisation_id=organisation.id,
            seller_organisation_id=seller_org_id,
            supply_listing_id=payload.supply_listing_id,
            demand_listing_id=demand_listing_id,
            material_profile_id=material_profile_id,
            material_profile_version="1.0",
            quantity=payload.quantity,
            quantity_unit=payload.quantity_unit,
            price_breakdown={"currency": payload.currency},
            delivery_terms=payload.delivery_terms,
            requested_delivery_date=payload.requested_delivery_date,
            status=OrderStatus.DRAFT,
            offer_revision_number=1,
        )
        self._orders.add(order)
        record_audit_event(
            self._session,
            organisation_id=organisation.id,
            actor_user_id=actor.id,
            action="order.created",
            entity_type="order",
            entity_id=order.id,
            metadata={"status": order.status},
        )
        self._session.commit()
        self._session.refresh(order)
        return order

    def _ensure_demand_listing(self, organisation_id: UUID) -> tuple[UUID, UUID]:
        from sqlalchemy import text as _text

        concept_id = uuid4()
        self._session.execute(
            _text(
                """
                INSERT INTO material_concepts (id, canonical_code, preferred_name,
                                               material_type, ontology_version,
                                               lifecycle_status, created_at, updated_at)
                VALUES (:id, :code, 'Demand Material', 'BY_PRODUCT', '1.0',
                        'ACTIVE', now(), now())
                """
            ),
            {"id": concept_id, "code": f"MAT-DL-{uuid4().hex[:8]}"},
        )
        profile_id = uuid4()
        self._session.execute(
            _text(
                """
                INSERT INTO material_profiles (id, material_concept_id,
                                               organisation_id, profile_type,
                                               profile_name, profile_status,
                                               created_at, updated_at)
                VALUES (:id, :cid, :org, 'STANDARD', 'Demand Profile', 'ACTIVE',
                        now(), now())
                """
            ),
            {"id": profile_id, "cid": concept_id, "org": organisation_id},
        )
        dl_id = uuid4()
        self._session.execute(
            _text(
                """
                INSERT INTO demand_listings (id, organisation_id, material_concept_id,
                                             required_quantity, quantity_unit,
                                             delivery_location, target_delivery_date,
                                             delivery_frequency, currency, status,
                                             created_at, updated_at)
                VALUES (:id, :org, :cid, 1000, 'TONNE', 'Plant Site',
                        '2027-02-01', 'ONE_OFF', 'INR', 'PUBLISHED', now(), now())
                """
            ),
            {"id": dl_id, "org": organisation_id, "cid": concept_id},
        )
        self._session.flush()
        return dl_id, profile_id

    def accept_order(self, actor: User, order_id: UUID, payload: Any) -> Order:
        order = self._orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("order_not_found", "Order not found.")
        organisation = actor.organisation
        if organisation is None or actor.organisation_id not in (
            order.buyer_organisation_id,
            order.seller_organisation_id,
        ):
            raise ForbiddenError(
                "insufficient_permissions",
                "Only a party to this order may accept it.",
            )
        if order.status != OrderStatus.DRAFT:
            raise ConflictError(
                "order_not_draft", "Only a draft order can be accepted."
            )
        order.status = OrderStatus.ACCEPTED
        order.accepted_at = datetime.now(UTC)
        record_audit_event(
            self._session,
            organisation_id=organisation.id,
            actor_user_id=actor.id,
            action="order.accepted",
            entity_type="order",
            entity_id=order.id,
            metadata={"seller_notes": getattr(payload, "seller_notes", None)},
        )
        self._orders.save(order)
        self._session.commit()
        self._session.refresh(order)
        return order

    def get_order(self, actor: User, order_id: UUID) -> Order:
        order = self._orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("order_not_found", "Order not found.")
        if actor.role is not UserRole.ADMIN and actor.organisation_id not in (
            order.buyer_organisation_id,
            order.seller_organisation_id,
        ):
            raise ForbiddenError(
                "insufficient_permissions", "You are not a party to this order."
            )
        return order

    def list_orders_for_organisation(
        self, actor: User, organisation_id: UUID, *, status: str | None = None
    ) -> list[Order]:
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != organisation_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your organisation.")
        stmt = select(Order).where(
            or_(
                Order.buyer_organisation_id == organisation_id,
                Order.seller_organisation_id == organisation_id,
            )
        )
        if status is not None:
            stmt = stmt.where(Order.status == status)
        return list(self._session.scalars(stmt.order_by(Order.created_at.desc())))


class ShipmentService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._shipments = ShipmentRepository(session)
        self._orders = OrderRepository(session)
        self._custody = CustodyEventRepository(session)

    def create_shipment(self, actor: User, payload: Any) -> Shipment:
        order = self._orders.get_by_id(payload.order_id)
        if order is None:
            raise NotFoundError("order_not_found", "Order not found.")
        if order.status != OrderStatus.ACCEPTED:
            raise ValidationError(
                "order_not_accepted",
                "A shipment can only be created from an accepted order.",
            )
        organisation = actor.organisation
        if organisation is None or actor.organisation_id not in (
            order.buyer_organisation_id,
            order.seller_organisation_id,
        ):
            raise ForbiddenError(
                "insufficient_permissions", "You are not a party to this order."
            )

        shipment = Shipment(
            order_id=order.id,
            organisation_id=order.buyer_organisation_id,
            transporter_id=payload.transporter_id,
            pickup_facility_id=payload.pickup_facility_id,
            delivery_facility_id=payload.delivery_facility_id,
            pickup_location_reference=payload.pickup_location_reference,
            delivery_location_reference=payload.delivery_location_reference,
            planned_dispatch_at=payload.planned_dispatch_at,
            planned_delivery_at=payload.planned_delivery_at,
            status=ShipmentStatus.DRAFT,
            total_expected_quantity=float(payload.total_expected_quantity),
            quantity_unit=payload.quantity_unit,
            transport_documents=payload.transport_documents or [],
        )
        self._shipments.add(shipment)
        self._append_custody(
            order_id=order.id,
            shipment_id=shipment.id,
            event_type=CustodyEventType.SHIPMENT_CREATED,
            actor_organisation_id=organisation.id,
            actor_user_id=actor.id,
            occurred_at=shipment.created_at,
            location_reference=payload.pickup_location_reference,
            metadata={"order_id": str(order.id)},
        )
        record_audit_event(
            self._session,
            organisation_id=organisation.id,
            actor_user_id=actor.id,
            action="shipment.created",
            entity_type="shipment",
            entity_id=shipment.id,
            metadata={"order_id": str(order.id)},
        )
        self._session.commit()
        self._session.refresh(shipment)
        return shipment

    def schedule_shipment(
        self, actor: User, shipment_id: UUID, payload: Any
    ) -> Shipment:
        shipment = self._shipments.get_with_relations(shipment_id)
        if shipment is None:
            raise NotFoundError("shipment_not_found", "Shipment not found.")
        if shipment.status != ShipmentStatus.DRAFT:
            raise ConflictError(
                "shipment_not_draft", "Only a draft shipment can be scheduled."
            )
        organisation = actor.organisation
        if organisation is None or not self._is_order_party(actor, shipment.order_id):
            raise ForbiddenError("insufficient_permissions", "Not your shipment.")
        shipment.planned_dispatch_at = payload.planned_dispatch_at
        shipment.planned_delivery_at = payload.planned_delivery_at
        shipment.status = ShipmentStatus.SCHEDULED
        self._append_custody(
            order_id=shipment.order_id,
            shipment_id=shipment.id,
            event_type=CustodyEventType.SHIPMENT_SCHEDULED,
            actor_organisation_id=organisation.id,
            actor_user_id=actor.id,
            occurred_at=datetime.now(UTC),
            metadata={"planned_dispatch_at": str(payload.planned_dispatch_at)},
        )
        record_audit_event(
            self._session,
            organisation_id=organisation.id,
            actor_user_id=actor.id,
            action="shipment.scheduled",
            entity_type="shipment",
            entity_id=shipment.id,
        )
        self._shipments.save(shipment)
        self._session.commit()
        self._session.refresh(shipment)
        return shipment

    def dispatch_shipment(
        self, actor: User, shipment_id: UUID, payload: Any
    ) -> Shipment:
        shipment = self._shipments.get_with_relations(shipment_id)
        if shipment is None:
            raise NotFoundError("shipment_not_found", "Shipment not found.")
        if shipment.status != ShipmentStatus.SCHEDULED:
            raise ConflictError(
                "shipment_not_scheduled", "Only a scheduled shipment can be dispatched."
            )
        organisation = actor.organisation
        if organisation is None or not self._is_order_party(actor, shipment.order_id):
            raise ForbiddenError("insufficient_permissions", "Not your shipment.")
        shipment.status = ShipmentStatus.DISPATCHED
        shipment.dispatched_at = payload.dispatched_at or datetime.now(UTC)
        self._append_custody(
            order_id=shipment.order_id,
            shipment_id=shipment.id,
            event_type=CustodyEventType.SHIPMENT_DISPATCHED,
            actor_organisation_id=organisation.id,
            actor_user_id=actor.id,
            occurred_at=shipment.dispatched_at,
            location_reference=shipment.pickup_location_reference,
        )
        record_audit_event(
            self._session,
            organisation_id=organisation.id,
            actor_user_id=actor.id,
            action="shipment.dispatched",
            entity_type="shipment",
            entity_id=shipment.id,
        )
        self._shipments.save(shipment)
        self._session.commit()
        self._session.refresh(shipment)
        return shipment

    def cancel_shipment(self, actor: User, shipment_id: UUID, payload: Any) -> Shipment:
        shipment = self._shipments.get_with_relations(shipment_id)
        if shipment is None:
            raise NotFoundError("shipment_not_found", "Shipment not found.")
        if shipment.status in (ShipmentStatus.DISPATCHED, ShipmentStatus.IN_TRANSIT):
            raise ConflictError(
                "shipment_in_transit", "Cannot cancel a shipment after dispatch."
            )
        if shipment.status == ShipmentStatus.CANCELLED:
            raise ConflictError(
                "shipment_already_cancelled", "Shipment already cancelled."
            )
        organisation = actor.organisation
        if organisation is None or not self._is_order_party(actor, shipment.order_id):
            raise ForbiddenError("insufficient_permissions", "Not your shipment.")
        shipment.status = ShipmentStatus.CANCELLED
        shipment.cancellation_reason = payload.cancellation_reason
        shipment.cancelled_at = datetime.now(UTC)
        self._append_custody(
            order_id=shipment.order_id,
            shipment_id=shipment.id,
            event_type=CustodyEventType.SHIPMENT_CANCELLED,
            actor_organisation_id=organisation.id,
            actor_user_id=actor.id,
            occurred_at=shipment.cancelled_at,
            metadata={"reason": payload.cancellation_reason},
        )
        record_audit_event(
            self._session,
            organisation_id=organisation.id,
            actor_user_id=actor.id,
            action="shipment.cancelled",
            entity_type="shipment",
            entity_id=shipment.id,
            metadata={"reason": payload.cancellation_reason},
        )
        self._shipments.save(shipment)
        self._session.commit()
        self._session.refresh(shipment)
        return shipment

    def get_shipment(self, actor: User, shipment_id: UUID) -> dict[str, Any]:
        shipment = self._shipments.get_with_relations(shipment_id)
        if shipment is None:
            raise NotFoundError("shipment_not_found", "Shipment not found.")
        if actor.role is not UserRole.ADMIN and not self._is_order_party(
            actor, shipment.order_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your shipment.")
        if (
            actor.role is UserRole.ADMIN
            or actor.organisation_id == shipment.organisation_id
        ):
            return {
                "id": shipment.id,
                "order_id": shipment.order_id,
                "transporter_id": shipment.transporter_id,
                "pickup_facility_id": shipment.pickup_facility_id,
                "delivery_facility_id": shipment.delivery_facility_id,
                "pickup_location_reference": shipment.pickup_location_reference,
                "delivery_location_reference": shipment.delivery_location_reference,
                "planned_dispatch_at": shipment.planned_dispatch_at,
                "planned_delivery_at": shipment.planned_delivery_at,
                "dispatched_at": shipment.dispatched_at,
                "delivered_at": shipment.delivered_at,
                "status": shipment.status,
                "total_expected_quantity": shipment.total_expected_quantity,
                "quantity_unit": shipment.quantity_unit,
                "transport_documents": shipment.transport_documents,
                "cancellation_reason": shipment.cancellation_reason,
                "cancelled_at": shipment.cancelled_at,
                "created_at": shipment.created_at,
                "updated_at": shipment.updated_at,
            }
        return {
            "id": shipment.id,
            "order_id": shipment.order_id,
            "status": shipment.status,
            "planned_dispatch_at": shipment.planned_dispatch_at,
            "planned_delivery_at": shipment.planned_delivery_at,
            "created_at": shipment.created_at,
        }

    def _is_order_party(self, actor: User, order_id: UUID) -> bool:
        order = self._orders.get_by_id(order_id)
        if order is None:
            return False
        return actor.organisation_id in (
            order.buyer_organisation_id,
            order.seller_organisation_id,
        )

    def _append_custody(
        self,
        *,
        order_id: UUID | None,
        shipment_id: UUID | None,
        load_id: UUID | None = None,
        event_type: CustodyEventType,
        actor_organisation_id: UUID,
        actor_user_id: UUID | None,
        occurred_at: datetime,
        location_reference: str | None = None,
        document_reference: str | None = None,
        metadata: dict[str, Any] | None = None,
        facility_id: UUID | None = None,
    ) -> CustodyEvent:
        latest = (
            self._custody.get_latest_for_shipment(shipment_id) if shipment_id else None
        )
        if latest is None and order_id:
            latest = self._custody.get_latest_for_order(order_id)
        previous_hash = latest.current_event_hash if latest else "0" * 64
        payload: dict[str, Any] = {
            "order_id": str(order_id) if order_id else None,
            "shipment_id": str(shipment_id) if shipment_id else None,
            "load_id": str(load_id) if load_id else None,
            "event_type": event_type.value,
            "actor_organisation_id": str(actor_organisation_id),
            "actor_user_id": str(actor_user_id) if actor_user_id else None,
            "facility_id": str(facility_id) if facility_id else None,
            "occurred_at": occurred_at.isoformat(),
            "location_reference": location_reference,
            "document_reference": document_reference,
            "metadata": metadata or {},
        }
        current_hash = _compute_current_hash(previous_hash, payload)
        event = CustodyEvent(
            order_id=order_id,
            shipment_id=shipment_id,
            load_id=load_id,
            event_type=event_type,
            actor_organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            facility_id=facility_id,
            occurred_at=occurred_at,
            location_reference=location_reference,
            document_reference=document_reference,
            previous_event_hash=previous_hash,
            current_event_hash=current_hash,
            event_metadata=_jsonify(metadata or {}),
        )
        return self._custody.add(event)

    def list_shipments_with_access(
        self, actor: User, *, status: str | None = None
    ) -> list[Shipment]:
        if actor.role is UserRole.ADMIN:
            stmt = select(Shipment)
        else:
            stmt = select(Shipment).where(
                Shipment.organisation_id == actor.organisation_id
            )
        if status is not None:
            stmt = stmt.where(Shipment.status == status)
        return list(self._session.scalars(stmt.order_by(Shipment.created_at.desc())))


# ===========================================================================
# Module C — Load management
# ===========================================================================


class LoadService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._loads = LoadRepository(session)
        self._shipments = ShipmentRepository(session)
        self._vehicles = VehicleRepository(session)
        self._custody = CustodyEventRepository(session)

    def _is_order_party(self, actor: User, order_id: UUID) -> bool:
        order = self._session.get(Order, order_id)
        if order is None:
            return False
        return actor.organisation_id in (
            order.buyer_organisation_id,
            order.seller_organisation_id,
        )

    def create_load(self, actor: User, payload: Any) -> Load:
        shipment = self._shipments.get_by_id(payload.shipment_id)
        if shipment is None:
            raise NotFoundError("shipment_not_found", "Shipment not found.")
        vehicle = self._vehicles.get_by_id(payload.vehicle_id)
        if vehicle is None:
            raise NotFoundError("vehicle_not_found", "Vehicle not found.")
        if vehicle.transporter_id != shipment.transporter_id:
            raise ValidationError(
                "vehicle_not_transporter",
                "The vehicle must belong to the shipment's transporter.",
            )
        organisation = actor.organisation
        if organisation is None or not self._is_order_party(actor, shipment.order_id):
            raise ForbiddenError("insufficient_permissions", "Not your shipment.")

        load = Load(
            shipment_id=shipment.id,
            organisation_id=shipment.organisation_id,
            load_identifier=payload.load_identifier,
            vehicle_id=vehicle.id,
            driver_reference=payload.driver_reference,
            status=LoadStatus.DRAFT,
            quantity_unit=payload.quantity_unit,
        )
        self._loads.add(load)
        self._append_custody(
            order_id=shipment.order_id,
            shipment_id=shipment.id,
            load_id=load.id,
            event_type=CustodyEventType.LOAD_DISPATCHED,
            actor_organisation_id=organisation.id,
            actor_user_id=actor.id,
            occurred_at=load.created_at,
            metadata={
                "load_identifier": load.load_identifier,
                "vehicle_id": str(vehicle.id),
            },
        )
        record_audit_event(
            self._session,
            organisation_id=organisation.id,
            actor_user_id=actor.id,
            action="load.created",
            entity_type="load",
            entity_id=load.id,
            metadata={"shipment_id": str(shipment.id)},
        )
        self._session.commit()
        self._session.refresh(load)
        return load

    def _append_custody(
        self,
        *,
        order_id: UUID | None,
        shipment_id: UUID | None,
        load_id: UUID | None = None,
        event_type: CustodyEventType,
        actor_organisation_id: UUID,
        actor_user_id: UUID | None,
        occurred_at: datetime,
        location_reference: str | None = None,
        document_reference: str | None = None,
        metadata: dict[str, Any] | None = None,
        facility_id: UUID | None = None,
    ) -> CustodyEvent:
        latest = (
            self._custody.get_latest_for_shipment(shipment_id) if shipment_id else None
        )
        if latest is None and order_id:
            latest = self._custody.get_latest_for_order(order_id)
        previous_hash = latest.current_event_hash if latest else "0" * 64
        payload: dict[str, Any] = {
            "order_id": str(order_id) if order_id else None,
            "shipment_id": str(shipment_id) if shipment_id else None,
            "load_id": str(load_id) if load_id else None,
            "event_type": event_type.value,
            "actor_organisation_id": str(actor_organisation_id),
            "actor_user_id": str(actor_user_id) if actor_user_id else None,
            "facility_id": str(facility_id) if facility_id else None,
            "occurred_at": occurred_at.isoformat(),
            "location_reference": location_reference,
            "document_reference": document_reference,
            "metadata": metadata or {},
        }
        current_hash = _compute_current_hash(previous_hash, payload)
        event = CustodyEvent(
            order_id=order_id,
            shipment_id=shipment_id,
            load_id=load_id,
            event_type=event_type,
            actor_organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            facility_id=facility_id,
            occurred_at=occurred_at,
            location_reference=location_reference,
            document_reference=document_reference,
            previous_event_hash=previous_hash,
            current_event_hash=current_hash,
            event_metadata=_jsonify(metadata or {}),
        )
        return self._custody.add(event)

    def dispatch_load(self, actor: User, load_id: UUID, payload: Any) -> Load:
        load = self._loads.get_by_id(load_id)
        if load is None:
            raise NotFoundError("load_not_found", "Load not found.")
        shipment = self._shipments.get_by_id(load.shipment_id)
        if shipment is None:
            raise NotFoundError("shipment_not_found", "Shipment not found.")
        if load.status != LoadStatus.DRAFT:
            raise ConflictError(
                "load_not_draft", "Only a draft load can be dispatched."
            )
        organisation = actor.organisation
        if organisation is None or not self._is_order_party(actor, shipment.order_id):
            raise ForbiddenError("insufficient_permissions", "Not your shipment.")
        load.status = LoadStatus.DISPATCHED
        load.dispatched_at = payload.dispatched_at or datetime.now(UTC)
        load.dispatch_weight = float(payload.dispatch_weight)
        self._append_custody(
            order_id=shipment.order_id,
            shipment_id=shipment.id,
            load_id=load.id,
            event_type=CustodyEventType.LOAD_DISPATCHED,
            actor_organisation_id=organisation.id,
            actor_user_id=actor.id,
            occurred_at=load.dispatched_at,
            metadata={"dispatch_weight": load.dispatch_weight},
        )
        record_audit_event(
            self._session,
            organisation_id=organisation.id,
            actor_user_id=actor.id,
            action="load.dispatched",
            entity_type="load",
            entity_id=load.id,
            metadata={"dispatch_weight": load.dispatch_weight},
        )
        self._loads.save(load)
        self._session.commit()
        self._session.refresh(load)
        return load

    def deliver_load(self, actor: User, load_id: UUID, payload: Any) -> Load:
        load = self._loads.get_by_id(load_id)
        if load is None:
            raise NotFoundError("load_not_found", "Load not found.")
        shipment = self._shipments.get_by_id(load.shipment_id)
        if shipment is None:
            raise NotFoundError("shipment_not_found", "Shipment not found.")
        if load.status not in (LoadStatus.DISPATCHED, LoadStatus.IN_TRANSIT):
            raise ConflictError(
                "load_not_in_transit", "Load must be dispatched before delivery."
            )
        organisation = actor.organisation
        if organisation is None or not self._is_order_party(actor, shipment.order_id):
            raise ForbiddenError("insufficient_permissions", "Not your shipment.")
        if payload.received_weight > load.dispatch_weight:
            raise ValidationError(
                "received_exceeds_dispatch",
                "Received weight cannot exceed dispatch weight.",
            )
        load.status = LoadStatus.DELIVERED
        load.delivered_at = payload.delivered_at or datetime.now(UTC)
        load.received_weight = float(payload.received_weight)
        if payload.proof_of_delivery_id is not None:
            load.proof_of_delivery_id = payload.proof_of_delivery_id
        self._append_custody(
            order_id=shipment.order_id,
            shipment_id=shipment.id,
            load_id=load.id,
            event_type=CustodyEventType.LOAD_DELIVERED,
            actor_organisation_id=organisation.id,
            actor_user_id=actor.id,
            occurred_at=load.delivered_at,
            metadata={
                "dispatch_weight": load.dispatch_weight,
                "received_weight": load.received_weight,
                "weight_difference": load.weight_difference,
            },
        )
        record_audit_event(
            self._session,
            organisation_id=organisation.id,
            actor_user_id=actor.id,
            action="load.delivered",
            entity_type="load",
            entity_id=load.id,
            metadata={"received_weight": load.received_weight},
        )
        self._loads.save(load)
        self._session.commit()
        self._session.refresh(load)
        return load

    def get_load_with_access(self, actor: User, load_id: UUID) -> Load:
        load = self._loads.get_by_id(load_id)
        if load is None:
            raise NotFoundError("load_not_found", "Load not found.")
        shipment = self._shipments.get_by_id(load.shipment_id)
        if shipment is None:
            raise NotFoundError("shipment_not_found", "Shipment not found.")
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != shipment.organisation_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your shipment.")
        return load

    def list_loads_with_access(self, actor: User, shipment_id: UUID) -> list[Load]:
        shipment = self._shipments.get_by_id(shipment_id)
        if shipment is None:
            raise NotFoundError("shipment_not_found", "Shipment not found.")
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != shipment.organisation_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your shipment.")
        return self._loads.list_for_shipment(shipment_id)


# ===========================================================================
# Module D — Chain of custody (direct append)
# ===========================================================================


class CustodyService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._custody = CustodyEventRepository(session)

    def append_custody_event(self, actor: User, payload: Any) -> CustodyEvent:
        organisation = actor.organisation
        if organisation is None:
            raise ForbiddenError(
                "organisation_inactive", "Your organisation is not active."
            )
        if (
            actor.organisation_id != payload.actor_organisation_id
            and actor.role is not UserRole.ADMIN
        ):
            raise ForbiddenError(
                "insufficient_permissions",
                "You cannot act on behalf of another organisation.",
            )

        latest = (
            self._custody.get_latest_for_shipment(payload.shipment_id)
            if payload.shipment_id
            else None
        )
        if latest is None and payload.order_id:
            latest = self._custody.get_latest_for_order(payload.order_id)
        previous_hash = latest.current_event_hash if latest else "0" * 64
        event_payload: dict[str, Any] = {
            "order_id": str(payload.order_id) if payload.order_id else None,
            "shipment_id": str(payload.shipment_id) if payload.shipment_id else None,
            "load_id": str(payload.load_id) if payload.load_id else None,
            "event_type": payload.event_type,
            "actor_organisation_id": str(payload.actor_organisation_id),
            "actor_user_id": str(payload.actor_user_id)
            if payload.actor_user_id
            else None,
            "facility_id": str(payload.facility_id) if payload.facility_id else None,
            "occurred_at": payload.occurred_at.isoformat(),
            "location_reference": payload.location_reference,
            "document_reference": payload.document_reference,
            "metadata": payload.event_metadata or {},
        }
        current_hash = _compute_current_hash(previous_hash, event_payload)
        event = CustodyEvent(
            order_id=payload.order_id,
            shipment_id=payload.shipment_id,
            load_id=payload.load_id,
            event_type=payload.event_type,
            actor_organisation_id=payload.actor_organisation_id,
            actor_user_id=payload.actor_user_id,
            facility_id=payload.facility_id,
            occurred_at=payload.occurred_at,
            location_reference=payload.location_reference,
            document_reference=payload.document_reference,
            previous_event_hash=previous_hash,
            current_event_hash=current_hash,
            event_metadata=payload.event_metadata or {},
        )
        self._custody.add(event)
        record_audit_event(
            self._session,
            organisation_id=payload.actor_organisation_id,
            actor_user_id=actor.id,
            action=f"custody.{payload.event_type}",
            entity_type="custody_event",
            entity_id=event.id,
            metadata={"event_type": payload.event_type},
        )
        self._session.commit()
        self._session.refresh(event)
        return event

    def list_custody_events(
        self, *, shipment_id: UUID | None = None, order_id: UUID | None = None
    ) -> list[CustodyEvent]:
        if shipment_id is not None:
            return self._custody.list_for_shipment(shipment_id)
        if order_id is not None:
            return self._custody.list_for_order(order_id)
        return []


# ===========================================================================
# Module E — Buyer receipt
# ===========================================================================


class BuyerReceiptService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._receipts = BuyerReceiptRepository(session)
        self._loads = LoadRepository(session)
        self._shipments = ShipmentRepository(session)

    def record_receipt(self, actor: User, payload: Any) -> BuyerReceipt:
        shipment = self._shipments.get_by_id(payload.shipment_id)
        if shipment is None:
            raise NotFoundError("shipment_not_found", "Shipment not found.")
        organisation = actor.organisation
        if organisation is None:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only the buyer organisation may record a receipt.",
            )
        if actor.organisation_id != shipment.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions", "You are not the buyer for this shipment."
            )

        load = None
        if payload.load_id is not None:
            load = self._loads.get_by_id(payload.load_id)
            if load is None or load.shipment_id != shipment.id:
                raise NotFoundError(
                    "load_not_found", "Load not found for this shipment."
                )
            dispatch_weight = load.dispatch_weight
        else:
            dispatch_weight = float(shipment.total_expected_quantity)

        received_qty = float(payload.received_quantity)
        dispatch_wt = (
            float(payload.dispatch_weight)
            if payload.dispatch_weight
            else dispatch_weight
        )
        weight_difference = dispatch_wt - received_qty
        tolerance = float(payload.tolerance_percent or _DEFAULT_TOLERANCE_PERCENT)
        within_tolerance = (
            abs(weight_difference) <= (dispatch_wt * tolerance / 100.0)
            if dispatch_wt
            else True
        )

        receipt_status = payload.receipt_status
        # A quantity discrepancy outside tolerance is always flagged as disputed,
        # regardless of the buyer's confirm/reject intent (Module E).
        if not within_tolerance:
            receipt_status = ReceiptStatus.DISPUTED
        elif receipt_status == ReceiptStatus.REJECTED:
            receipt_status = ReceiptStatus.REJECTED

        receipt = BuyerReceipt(
            shipment_id=shipment.id,
            buyer_organisation_id=actor.organisation_id,
            load_id=payload.load_id,
            receipt_status=receipt_status,
            received_quantity=received_qty,
            dispatch_weight=dispatch_wt,
            weight_difference=weight_difference,
            tolerance_percent=tolerance,
            within_tolerance=within_tolerance,
            rejection_reason=payload.rejection_reason,
            evidence_ids=[str(e) for e in (payload.evidence_ids or [])],
            dispute_id=None,
            order_kept_open=True,
            confirmed_at=datetime.now(UTC)
            if receipt_status in (ReceiptStatus.CONFIRMED, ReceiptStatus.PARTIAL_ACCEPT)
            else None,
        )
        self._receipts.add(receipt)
        record_audit_event(
            self._session,
            organisation_id=actor.organisation_id,
            actor_user_id=actor.id,
            action="buyer_receipt.recorded",
            entity_type="buyer_receipt",
            entity_id=receipt.id,
            metadata={
                "receipt_status": receipt.receipt_status,
                "weight_difference": receipt.weight_difference,
                "within_tolerance": receipt.within_tolerance,
                "order_kept_open": receipt.order_kept_open,
            },
        )
        self._session.commit()
        self._session.refresh(receipt)
        return receipt

    def list_receipts_for_shipment(
        self, actor: User, shipment_id: UUID
    ) -> list[BuyerReceipt]:
        shipment = self._shipments.get_by_id(shipment_id)
        if shipment is None:
            raise NotFoundError("shipment_not_found", "Shipment not found.")
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != shipment.organisation_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your shipment.")
        return self._receipts.get_by_shipment(shipment_id)


# ===========================================================================
# Module F — Disputes
# ===========================================================================


class DisputeService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._disputes = DisputeRepository(session)
        self._custody = CustodyEventRepository(session)

    def create_dispute(self, actor: User, payload: Any) -> Dispute:
        organisation = actor.organisation
        if organisation is None:
            raise ForbiddenError(
                "organisation_inactive", "Your organisation is not active."
            )
        dispute = Dispute(
            order_id=payload.order_id,
            shipment_id=payload.shipment_id,
            load_id=payload.load_id,
            buyer_organisation_id=payload.buyer_organisation_id,
            transporter_organisation_id=payload.transporter_organisation_id,
            category=payload.category,
            status=DisputeStatus.OPEN,
            title=payload.title,
            description=payload.description,
            supporting_evidence_ids=[
                str(e) for e in (payload.supporting_evidence_ids or [])
            ],
            responsible_parties=payload.responsible_parties or [],
        )
        self._disputes.add(dispute)
        record_audit_event(
            self._session,
            organisation_id=payload.buyer_organisation_id,
            actor_user_id=actor.id,
            action="dispute.created",
            entity_type="dispute",
            entity_id=dispute.id,
            metadata={"category": dispute.category, "status": dispute.status},
        )
        self._session.commit()
        self._session.refresh(dispute)
        return dispute

    def resolve_dispute(self, actor: User, dispute_id: UUID, payload: Any) -> Dispute:
        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only platform operators may resolve disputes.",
            )
        dispute = self._disputes.get_by_id(dispute_id)
        if dispute is None:
            raise NotFoundError("dispute_not_found", "Dispute not found.")
        if dispute.status != DisputeStatus.OPEN:
            raise ConflictError(
                "dispute_not_open", "Only open disputes can be resolved."
            )
        dispute.status = DisputeStatus.RESOLVED
        dispute.resolution = payload.resolution
        dispute.resolution_notes = payload.resolution_notes
        dispute.resolved_by_user_id = actor.id
        dispute.resolved_at = datetime.now(UTC)
        self._disputes.save(dispute)
        record_audit_event(
            self._session,
            organisation_id=dispute.buyer_organisation_id,
            actor_user_id=actor.id,
            action="dispute.resolved",
            entity_type="dispute",
            entity_id=dispute.id,
            metadata={"resolution": payload.resolution},
        )
        self._session.commit()
        self._session.refresh(dispute)
        return dispute

    def list_disputes(self, actor: User, organisation_id: UUID) -> list[Dispute]:
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != organisation_id
        ):
            raise ForbiddenError("insufficient_permissions", "Not your organisation.")
        return self._disputes.list_for_organisation(organisation_id)


# ===========================================================================
# Module I — Environmental impact
# ===========================================================================


class EnvironmentalImpactService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._impacts = EnvironmentalImpactRepository(session)
        self._receipts = BuyerReceiptRepository(session)

    def record_impact(self, actor: User, payload: Any) -> EnvironmentalImpact:
        # accepted_quantity must come from a validated buyer receipt (actual accepted qty)
        accepted_qty = float(payload.accepted_quantity)
        if (
            payload.verified_emissions_reduction is not None
            and float(payload.verified_emissions_reduction) > 0
            and (not payload.methodology_validated or not payload.baseline_reference)
        ):
            raise ValidationError(
                "impact_reduction_requires_baseline",
                "A verified emissions reduction requires a validated methodology and a defensible baseline reference.",
            )
        impact = EnvironmentalImpact(
            shipment_id=payload.shipment_id,
            load_id=payload.load_id,
            accepted_quantity=accepted_qty,
            estimated_diversion=float(payload.estimated_diversion or 0),
            modelled_emissions_impact=(
                float(payload.modelled_emissions_impact)
                if payload.modelled_emissions_impact is not None
                else None
            ),
            verified_emissions_reduction=(
                float(payload.verified_emissions_reduction)
                if payload.verified_emissions_reduction is not None
                else None
            ),
            methodology_id=payload.methodology_id,
            methodology_version=payload.methodology_version,
            methodology_validated=bool(payload.methodology_validated),
            baseline_reference=payload.baseline_reference,
            unit=payload.unit,
        )
        self._impacts.add(impact)
        record_audit_event(
            self._session,
            organisation_id=actor.organisation_id,
            actor_user_id=actor.id,
            action="environmental_impact.recorded",
            entity_type="environmental_impact",
            entity_id=impact.id,
            metadata=impact.impact_summary,
        )
        self._session.commit()
        self._session.refresh(impact)
        return impact

    def list_impacts_for_shipment(
        self, actor: User, shipment_id: UUID
    ) -> list[EnvironmentalImpact]:
        return self._impacts.list_for_shipment(shipment_id)


__all__ = [
    "BuyerReceiptService",
    "CustodyService",
    "DisputeService",
    "EnvironmentalImpactService",
    "LoadService",
    "OrderService",
    "ShipmentService",
    "TransporterService",
]
