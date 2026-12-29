"""Phase 6: Fulfilment module enumerations.

Reuses :class:`app.models.order_status.OrderStatus`, :class:`app.models.listing.QuantityUnit`,
:class:`app.models.permit.PermitType` and :class:`app.models.permit.PermitReviewStatus` from
earlier phases rather than redefining them.
"""

from __future__ import annotations

from enum import StrEnum


class TransporterStatus(StrEnum):
    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    SUSPENDED = "SUSPENDED"
    REVOKED = "REVOKED"


class VehicleType(StrEnum):
    RIGID = "RIGID"
    ARTICULATED = "ARTICULATED"
    TANKER = "TANKER"
    FLATBED = "FLATBED"
    CONTAINER = "CONTAINER"
    OTHER = "OTHER"


class VehicleStatus(StrEnum):
    ACTIVE = "ACTIVE"
    MAINTENANCE = "MAINTENANCE"
    RETIRED = "RETIRED"


class ShipmentStatus(StrEnum):
    DRAFT = "DRAFT"
    SCHEDULED = "SCHEDULED"
    DISPATCHED = "DISPATCHED"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    PARTIALLY_DELIVERED = "PARTIALLY_DELIVERED"
    CANCELLED = "CANCELLED"
    EXCEPTION = "EXCEPTION"


class LoadStatus(StrEnum):
    DRAFT = "DRAFT"
    DISPATCHED = "DISPATCHED"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    RECEIVED = "RECEIVED"
    REJECTED = "REJECTED"
    EXCEPTION = "EXCEPTION"


class CustodyEventType(StrEnum):
    ORDER_CREATED = "ORDER_CREATED"
    ORDER_ACCEPTED = "ORDER_ACCEPTED"
    SHIPMENT_CREATED = "SHIPMENT_CREATED"
    SHIPMENT_SCHEDULED = "SHIPMENT_SCHEDULED"
    SHIPMENT_DISPATCHED = "SHIPMENT_DISPATCHED"
    SHIPMENT_IN_TRANSIT = "SHIPMENT_IN_TRANSIT"
    SHIPMENT_DELIVERED = "SHIPMENT_DELIVERED"
    SHIPMENT_CANCELLED = "SHIPMENT_CANCELLED"
    LOAD_DISPATCHED = "LOAD_DISPATCHED"
    LOAD_IN_TRANSIT = "LOAD_IN_TRANSIT"
    LOAD_DELIVERED = "LOAD_DELIVERED"
    LOAD_RECEIVED = "LOAD_RECEIVED"
    CUSTODY_TRANSFER = "CUSTODY_TRANSFER"
    DISCREPANCY_REPORTED = "DISCREPANCY_REPORTED"


class ReceiptStatus(StrEnum):
    CONFIRMED = "CONFIRMED"
    PARTIAL_ACCEPT = "PARTIAL_ACCEPT"
    REJECTED = "REJECTED"
    DISPUTED = "DISPUTED"


class DisputeCategory(StrEnum):
    WEIGHT_DISCREPANCY = "WEIGHT_DISCREPANCY"
    QUALITY_DISCREPANCY = "QUALITY_DISCREPANCY"
    DAMAGE = "DAMAGE"
    LATE_DELIVERY = "LATE_DELIVERY"
    MISSING_DOCUMENT = "MISSING_DOCUMENT"
    OTHER = "OTHER"


class DisputeStatus(StrEnum):
    OPEN = "OPEN"
    IN_REVIEW = "IN_REVIEW"
    RESOLVED = "RESOLVED"
    REJECTED = "REJECTED"
    CLOSED = "CLOSED"


class ImpactType(StrEnum):
    ACTUAL_ACCEPTED_QTY = "ACTUAL_ACCEPTED_QTY"
    ESTIMATED_DIVERSION = "ESTIMATED_DIVERSION"
    MODELLED_EMISSIONS_IMPACT = "MODELLED_EMISSIONS_IMPACT"
    VERIFIED_EMISSIONS_REDUCTION = "VERIFIED_EMISSIONS_REDUCTION"


__all__ = [
    "CustodyEventType",
    "DisputeCategory",
    "DisputeStatus",
    "ImpactType",
    "LoadStatus",
    "ReceiptStatus",
    "ShipmentStatus",
    "TransporterStatus",
    "VehicleStatus",
    "VehicleType",
]
