"""Phase 6: Industrial logistics, shipments and traceability domain models.

All tables carry ``organisation_id`` (or ``actor_organisation_id`` for custody
events) and are protected by PostgreSQL row-level security policies. The
fulfilment module reuses the Phase 5 commercial ``Order`` model
(:class:`app.models.quotations.Order`) — a shipment belongs to an accepted
order — rather than redefining orders.
"""

from app.models.fulfilment.buyer_receipt import BuyerReceipt
from app.models.fulfilment.custody_event import CustodyEvent
from app.models.fulfilment.dispute import Dispute
from app.models.fulfilment.enums import (
    CustodyEventType,
    DisputeCategory,
    DisputeStatus,
    ImpactType,
    LoadStatus,
    ReceiptStatus,
    ShipmentStatus,
    TransporterStatus,
    VehicleStatus,
    VehicleType,
)
from app.models.fulfilment.environmental_impact import (
    EnvironmentalImpact,
)
from app.models.fulfilment.load import Load
from app.models.fulfilment.rate_card import RateCard
from app.models.fulfilment.service_area import ServiceArea
from app.models.fulfilment.shipment import Shipment
from app.models.fulfilment.transporter import Transporter
from app.models.fulfilment.transporter_permit import TransporterPermit
from app.models.fulfilment.vehicle import Vehicle

__all__ = [
    "BuyerReceipt",
    "CustodyEvent",
    "CustodyEventType",
    "Dispute",
    "DisputeCategory",
    "DisputeStatus",
    "EnvironmentalImpact",
    "ImpactType",
    "Load",
    "LoadStatus",
    "RateCard",
    "ReceiptStatus",
    "ServiceArea",
    "Shipment",
    "ShipmentStatus",
    "Transporter",
    "TransporterPermit",
    "TransporterStatus",
    "Vehicle",
    "VehicleStatus",
    "VehicleType",
]
