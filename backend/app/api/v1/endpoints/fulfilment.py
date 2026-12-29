"""Phase 6: Fulfilment API endpoints (Modules A–I).

Routes are mounted under ``/api/v1/fulfilment``. Role-based access control is
enforced at the route and service layers:

* Transporter/customer contact and assignment details are restricted to the
  owning organisation and platform admins (AC-7).
* Shipment creation requires an ACCEPTED order (AC-2).
* Load received weight cannot exceed dispatch weight (AC-3).
* Custody events are append-only — there are no PUT/PATCH/DELETE routes
  (AC-6 / AC-4).
* Buyer receipt recording is restricted to the buyer organisation (AC-5).
* Dispute resolution is platform-admin only (AC-6).
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.dependencies import (
    AdminUser,
    BuyerReceiptServiceDep,
    CurrentUser,
    CustodyServiceDep,
    DisputeServiceDep,
    EnvironmentalImpactServiceDep,
    LoadServiceDep,
    OrderServiceDep,
    ShipmentServiceDep,
    TransporterServiceDep,
)
from app.models.user import UserRole
from app.schemas.fulfilment import (
    BuyerReceiptCreate,
    BuyerReceiptRead,
    CustodyEventCreate,
    CustodyEventRead,
    DisputeCreate,
    DisputeRead,
    DisputeResolve,
    EnvironmentalImpactCreate,
    EnvironmentalImpactRead,
    LoadCreate,
    LoadDeliver,
    LoadDispatch,
    LoadRead,
    OrderAccept,
    OrderCreate,
    OrderRead,
    RateCardCreate,
    RateCardRead,
    ServiceAreaCreate,
    ServiceAreaRead,
    ShipmentCancel,
    ShipmentCreate,
    ShipmentDispatch,
    ShipmentPublic,
    ShipmentRestricted,
    ShipmentSchedule,
    TransporterCreate,
    TransporterPermitCreate,
    TransporterPermitRead,
    TransporterPublic,
    TransporterRestricted,
    TransporterUpdate,
    VehicleCreate,
    VehicleRead,
)

router = APIRouter(prefix="/fulfilment", tags=["fulfilment"])


# ---------------------------------------------------------------------------
# Module A — Transporter management
# ---------------------------------------------------------------------------


@router.post(
    "/transporters",
    response_model=TransporterRestricted,
    status_code=status.HTTP_201_CREATED,
    summary="Register a transporter profile (organisation must be verified)",
)
def register_transporter(
    payload: TransporterCreate,
    actor: CurrentUser,
    service: TransporterServiceDep,
) -> TransporterRestricted:
    transporter = service.register_transporter(actor, payload)
    return _to_restricted_transporter(actor, transporter)


@router.get(
    "/transporters",
    response_model=list[TransporterPublic],
    summary="List transporter public summaries (contact details excluded)",
)
def list_transporters(
    actor: CurrentUser,
    service: TransporterServiceDep,
) -> list[TransporterPublic]:
    return service.list_transporters(actor)


@router.get(
    "/transporters/{transporter_id}",
    response_model=TransporterRestricted,
    summary="Get a transporter (restricted view for owner / admin)",
)
def get_transporter(
    transporter_id: uuid.UUID,
    actor: CurrentUser,
    service: TransporterServiceDep,
) -> TransporterRestricted:
    return service.get_transporter(actor, transporter_id)


@router.patch(
    "/transporters/{transporter_id}",
    response_model=TransporterRestricted,
    summary="Update a transporter (owning organisation / admin)",
)
def update_transporter(
    transporter_id: uuid.UUID,
    payload: TransporterUpdate,
    actor: CurrentUser,
    service: TransporterServiceDep,
) -> TransporterRestricted:
    return service.update_transporter(actor, transporter_id, payload)


@router.post(
    "/transporters/{transporter_id}/verify",
    response_model=TransporterRestricted,
    summary="Verify a transporter (platform admins only)",
)
def verify_transporter(
    transporter_id: uuid.UUID,
    actor: AdminUser,
    service: TransporterServiceDep,
) -> TransporterRestricted:
    return service.verify_transporter(actor, transporter_id)


@router.post(
    "/transporters/{transporter_id}/permits",
    response_model=TransporterPermitRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a transporter permit",
)
def create_transporter_permit(
    transporter_id: uuid.UUID,
    payload: TransporterPermitCreate,
    actor: CurrentUser,
    service: TransporterServiceDep,
) -> TransporterPermitRead:
    permit = service.create_permit(actor, transporter_id, payload)
    return TransporterPermitRead.model_validate(permit)


@router.get(
    "/transporters/{transporter_id}/permits",
    response_model=list[TransporterPermitRead],
    summary="List transporter permits",
)
def list_transporter_permits(
    transporter_id: uuid.UUID,
    actor: CurrentUser,
    service: TransporterServiceDep,
) -> list[TransporterPermitRead]:
    permits = service.list_permits(actor, transporter_id)
    return [TransporterPermitRead.model_validate(p) for p in permits]


@router.post(
    "/transporters/{transporter_id}/service-areas",
    response_model=ServiceAreaRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a transporter service area",
)
def create_service_area(
    transporter_id: uuid.UUID,
    payload: ServiceAreaCreate,
    actor: CurrentUser,
    service: TransporterServiceDep,
) -> ServiceAreaRead:
    area = service.create_service_area(actor, transporter_id, payload)
    return ServiceAreaRead.model_validate(area)


@router.get(
    "/transporters/{transporter_id}/service-areas",
    response_model=list[ServiceAreaRead],
    summary="List transporter service areas",
)
def list_service_areas(
    transporter_id: uuid.UUID,
    actor: CurrentUser,
    service: TransporterServiceDep,
) -> list[ServiceAreaRead]:
    areas = service.list_service_areas(actor, transporter_id)
    return [ServiceAreaRead.model_validate(a) for a in areas]


@router.post(
    "/transporters/{transporter_id}/vehicles",
    response_model=VehicleRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a vehicle",
)
def create_vehicle(
    transporter_id: uuid.UUID,
    payload: VehicleCreate,
    actor: CurrentUser,
    service: TransporterServiceDep,
) -> VehicleRead:
    vehicle = service.create_vehicle(actor, transporter_id, payload)
    return VehicleRead.model_validate(vehicle)


@router.get(
    "/transporters/{transporter_id}/vehicles",
    response_model=list[VehicleRead],
    summary="List transporter vehicles",
)
def list_vehicles(
    transporter_id: uuid.UUID,
    actor: CurrentUser,
    service: TransporterServiceDep,
) -> list[VehicleRead]:
    vehicles = service.list_vehicles(actor, transporter_id)
    return [VehicleRead.model_validate(v) for v in vehicles]


@router.post(
    "/transporters/{transporter_id}/rate-cards",
    response_model=RateCardRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a rate card",
)
def create_rate_card(
    transporter_id: uuid.UUID,
    payload: RateCardCreate,
    actor: CurrentUser,
    service: TransporterServiceDep,
) -> RateCardRead:
    rate_card = service.create_rate_card(actor, transporter_id, payload)
    return RateCardRead.model_validate(rate_card)


@router.get(
    "/transporters/{transporter_id}/rate-cards",
    response_model=list[RateCardRead],
    summary="List transporter rate cards",
)
def list_rate_cards(
    transporter_id: uuid.UUID,
    actor: CurrentUser,
    service: TransporterServiceDep,
) -> list[RateCardRead]:
    rate_cards = service.list_rate_cards(actor, transporter_id)
    return [RateCardRead.model_validate(r) for r in rate_cards]


# ---------------------------------------------------------------------------
# Module B — Order / Shipment management
# ---------------------------------------------------------------------------


@router.post(
    "/orders",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a draft order (buyer organisation)",
)
def create_order(
    payload: OrderCreate,
    actor: CurrentUser,
    service: OrderServiceDep,
) -> OrderRead:
    order = service.create_order(actor, payload)
    return OrderRead.model_validate(order)


@router.post(
    "/orders/{order_id}/accept",
    response_model=OrderRead,
    summary="Accept a draft order (seller organisation)",
)
def accept_order(
    order_id: uuid.UUID,
    payload: OrderAccept,
    actor: CurrentUser,
    service: OrderServiceDep,
) -> OrderRead:
    order = service.accept_order(actor, order_id, payload)
    return OrderRead.model_validate(order)


@router.get(
    "/orders/{order_id}",
    response_model=OrderRead,
    summary="Get an order (buyer / seller / admin)",
)
def get_order(
    order_id: uuid.UUID,
    actor: CurrentUser,
    service: OrderServiceDep,
) -> OrderRead:
    order = service.get_order(actor, order_id)
    return OrderRead.model_validate(order)


@router.post(
    "/shipments",
    response_model=ShipmentRestricted,
    status_code=status.HTTP_201_CREATED,
    summary="Create a shipment from an accepted order",
)
def create_shipment(
    payload: ShipmentCreate,
    actor: CurrentUser,
    service: ShipmentServiceDep,
) -> ShipmentRestricted:
    shipment = service.create_shipment(actor, payload)
    return service.get_shipment(actor, shipment.id)


@router.get(
    "/shipments",
    response_model=list[ShipmentPublic],
    summary="List shipments for the caller's organisation",
)
def list_shipments(
    actor: CurrentUser,
    service: ShipmentServiceDep,
    status: str | None = Query(default=None),
) -> list[ShipmentPublic]:
    shipments = service.list_shipments_with_access(actor, status=status)
    return [ShipmentPublic.model_validate(s) for s in shipments]


@router.get(
    "/shipments/{shipment_id}",
    response_model=ShipmentPublic,
    summary="Get a shipment (restricted view for owner / admin)",
)
def get_shipment(
    shipment_id: uuid.UUID,
    actor: CurrentUser,
    service: ShipmentServiceDep,
) -> ShipmentPublic:
    return service.get_shipment(actor, shipment_id)


@router.patch(
    "/shipments/{shipment_id}/schedule",
    response_model=ShipmentPublic,
    summary="Schedule a shipment (set planned dispatch/delivery dates)",
)
def schedule_shipment(
    shipment_id: uuid.UUID,
    payload: ShipmentSchedule,
    actor: CurrentUser,
    service: ShipmentServiceDep,
) -> ShipmentPublic:
    return service.schedule_shipment(actor, shipment_id, payload)


@router.post(
    "/shipments/{shipment_id}/dispatch",
    response_model=ShipmentPublic,
    summary="Dispatch a scheduled shipment",
)
def dispatch_shipment(
    shipment_id: uuid.UUID,
    payload: ShipmentDispatch,
    actor: CurrentUser,
    service: ShipmentServiceDep,
) -> ShipmentPublic:
    return service.dispatch_shipment(actor, shipment_id, payload)


@router.post(
    "/shipments/{shipment_id}/cancel",
    response_model=ShipmentPublic,
    summary="Cancel a shipment before dispatch",
)
def cancel_shipment(
    shipment_id: uuid.UUID,
    payload: ShipmentCancel,
    actor: CurrentUser,
    service: ShipmentServiceDep,
) -> ShipmentPublic:
    return service.cancel_shipment(actor, shipment_id, payload)


# ---------------------------------------------------------------------------
# Module C — Load management
# ---------------------------------------------------------------------------


@router.post(
    "/shipments/{shipment_id}/loads",
    response_model=LoadRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a load within a shipment",
)
def create_load(
    shipment_id: uuid.UUID,
    payload: LoadCreate,
    actor: CurrentUser,
    service: LoadServiceDep,
) -> LoadRead:
    if payload.shipment_id is None:
        payload.shipment_id = shipment_id
    load = service.create_load(actor, payload)
    return LoadRead.model_validate(load)


@router.get(
    "/shipments/{shipment_id}/loads",
    response_model=list[LoadRead],
    summary="List loads for a shipment",
)
def list_loads(
    shipment_id: uuid.UUID,
    actor: CurrentUser,
    service: LoadServiceDep,
) -> list[LoadRead]:
    loads = service.list_loads_with_access(actor, shipment_id)
    return [LoadRead.model_validate(l) for l in loads]


@router.get(
    "/loads/{load_id}",
    response_model=LoadRead,
    summary="Get a load",
)
def get_load(
    load_id: uuid.UUID,
    actor: CurrentUser,
    service: LoadServiceDep,
) -> LoadRead:
    load = service.get_load_with_access(actor, load_id)
    return LoadRead.model_validate(load)


@router.patch(
    "/loads/{load_id}/dispatch",
    response_model=LoadRead,
    summary="Dispatch a load (dispatch weight required)",
)
def dispatch_load(
    load_id: uuid.UUID,
    payload: LoadDispatch,
    actor: CurrentUser,
    service: LoadServiceDep,
) -> LoadRead:
    load = service.dispatch_load(actor, load_id, payload)
    return LoadRead.model_validate(load)


@router.patch(
    "/loads/{load_id}/deliver",
    response_model=LoadRead,
    summary="Deliver a load (received weight must not exceed dispatch weight)",
)
def deliver_load(
    load_id: uuid.UUID,
    payload: LoadDeliver,
    actor: CurrentUser,
    service: LoadServiceDep,
) -> LoadRead:
    load = service.deliver_load(actor, load_id, payload)
    return LoadRead.model_validate(load)


# ---------------------------------------------------------------------------
# Module D — Chain of custody (append-only)
# ---------------------------------------------------------------------------


@router.post(
    "/custody-events",
    response_model=CustodyEventRead,
    status_code=status.HTTP_201_CREATED,
    summary="Append a custody event (hash-chained, append-only)",
)
def append_custody_event(
    payload: CustodyEventCreate,
    actor: CurrentUser,
    service: CustodyServiceDep,
) -> CustodyEventRead:
    event = service.append_custody_event(actor, payload)
    return CustodyEventRead.model_validate(event)


@router.get(
    "/custody-events",
    response_model=list[CustodyEventRead],
    summary="List custody events for a shipment or order (ordered by occurred_at)",
)
def list_custody_events(
    actor: CurrentUser,
    service: CustodyServiceDep,
    shipment_id: Annotated[uuid.UUID | None, Query()] = None,
    order_id: Annotated[uuid.UUID | None, Query()] = None,
) -> list[CustodyEventRead]:
    events = service.list_custody_events(shipment_id=shipment_id, order_id=order_id)
    return [CustodyEventRead.model_validate(e) for e in events]


# ---------------------------------------------------------------------------
# Module E — Buyer receipt
# ---------------------------------------------------------------------------


@router.post(
    "/buyer-receipts",
    response_model=BuyerReceiptRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record a buyer receipt (confirm / partial-accept / reject)",
)
def record_buyer_receipt(
    payload: BuyerReceiptCreate,
    actor: CurrentUser,
    service: BuyerReceiptServiceDep,
) -> BuyerReceiptRead:
    receipt = service.record_receipt(actor, payload)
    return BuyerReceiptRead.model_validate(receipt)


@router.get(
    "/buyer-receipts",
    response_model=list[BuyerReceiptRead],
    summary="List buyer receipts for a shipment",
)
def list_buyer_receipts(
    actor: CurrentUser,
    service: BuyerReceiptServiceDep,
    shipment_id: Annotated[uuid.UUID, Query()],
) -> list[BuyerReceiptRead]:
    receipts = service.list_receipts_for_shipment(actor, shipment_id)
    return [BuyerReceiptRead.model_validate(r) for r in receipts]


# ---------------------------------------------------------------------------
# Module F — Disputes
# ---------------------------------------------------------------------------


@router.post(
    "/disputes",
    response_model=DisputeRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a dispute",
)
def create_dispute(
    payload: DisputeCreate,
    actor: CurrentUser,
    service: DisputeServiceDep,
) -> DisputeRead:
    dispute = service.create_dispute(actor, payload)
    return DisputeRead.model_validate(dispute)


@router.get(
    "/disputes",
    response_model=list[DisputeRead],
    summary="List disputes for an organisation",
)
def list_disputes(
    actor: CurrentUser,
    service: DisputeServiceDep,
    organisation_id: Annotated[uuid.UUID | None, Query()] = None,
) -> list[DisputeRead]:
    target_org = organisation_id or actor.organisation_id
    if actor.role is not UserRole.ADMIN and actor.organisation_id != target_org:
        from app.core.exceptions import ForbiddenError

        raise ForbiddenError(
            "insufficient_permissions",
            "You can only view disputes for your own organisation.",
        )
    disputes = service.list_disputes(actor, target_org)
    return [DisputeRead.model_validate(d) for d in disputes]


@router.patch(
    "/disputes/{dispute_id}/resolve",
    response_model=DisputeRead,
    summary="Resolve a dispute (platform admins only)",
)
def resolve_dispute(
    dispute_id: uuid.UUID,
    payload: DisputeResolve,
    actor: AdminUser,
    service: DisputeServiceDep,
) -> DisputeRead:
    dispute = service.resolve_dispute(actor, dispute_id, payload)
    return DisputeRead.model_validate(dispute)


# ---------------------------------------------------------------------------
# Module I — Environmental impact
# ---------------------------------------------------------------------------


@router.post(
    "/environmental-impacts",
    response_model=EnvironmentalImpactRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record an environmental impact",
)
def record_environmental_impact(
    payload: EnvironmentalImpactCreate,
    actor: CurrentUser,
    service: EnvironmentalImpactServiceDep,
) -> EnvironmentalImpactRead:
    impact = service.record_impact(actor, payload)
    return EnvironmentalImpactRead.model_validate(impact)


@router.get(
    "/environmental-impacts",
    response_model=list[EnvironmentalImpactRead],
    summary="List environmental impacts for a shipment",
)
def list_environmental_impacts(
    actor: CurrentUser,
    service: EnvironmentalImpactServiceDep,
    shipment_id: Annotated[uuid.UUID, Query()],
) -> list[EnvironmentalImpactRead]:
    impacts = service.list_impacts_for_shipment(actor, shipment_id)
    return [EnvironmentalImpactRead.model_validate(i) for i in impacts]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _to_restricted_transporter(
    actor: CurrentUser, transporter
) -> TransporterRestricted:
    if (
        actor.role is UserRole.ADMIN
        or actor.organisation_id == transporter.organisation_id
    ):
        return TransporterRestricted(
            id=transporter.id,
            organisation_id=transporter.organisation_id,
            status=transporter.status,
            verification_status=transporter.verification_status,
            contact_name=transporter.contact_name,
            contact_email=transporter.contact_email,
            contact_phone=transporter.contact_phone,
            contact_address=transporter.contact_address,
            operating_radius_km=transporter.operating_radius_km,
            preferred_vehicle_types=transporter.preferred_vehicle_types or [],
            notes=transporter.notes,
            is_active=transporter.is_active,
            created_at=transporter.created_at,
            updated_at=transporter.updated_at,
        )
    return TransporterPublic(
        id=transporter.id,
        organisation_id=transporter.organisation_id,
        status=transporter.status,
        verification_status=transporter.verification_status,
        operating_radius_km=transporter.operating_radius_km,
        preferred_vehicle_types=transporter.preferred_vehicle_types or [],
        is_active=transporter.is_active,
        created_at=transporter.created_at,
    )
