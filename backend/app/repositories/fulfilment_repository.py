"""Phase 6: Fulfilment repository layer.

Thin Session wrappers around the fulfilment domain models. All queries are
scoped by organisation_id; PostgreSQL RLS provides defence in depth. Append-only
tables (custody_events) expose ``add`` only — no update/delete.
"""

from __future__ import annotations

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.fulfilment import (
    BuyerReceipt,
    CustodyEvent,
    Dispute,
    EnvironmentalImpact,
    Load,
    RateCard,
    ServiceArea,
    Shipment,
    Transporter,
    TransporterPermit,
    Vehicle,
)
from app.models.quotations import Order


class OrderRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, order_id: UUID) -> Order | None:
        return self._session.get(Order, order_id)

    def add(self, order: Order) -> Order:
        self._session.add(order)
        self._session.flush()
        return order

    def save(self, order: Order) -> Order:
        self._session.add(order)
        self._session.flush()
        return order


class TransporterRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, transporter_id: UUID) -> Transporter | None:
        return self._session.get(Transporter, transporter_id)

    def get_by_organisation(self, organisation_id: UUID) -> Transporter | None:
        return self._session.scalar(
            select(Transporter).where(Transporter.organisation_id == organisation_id)
        )

    def list_for_organisation(
        self, organisation_id: UUID, *, status: str | None = None
    ) -> list[Transporter]:
        stmt = select(Transporter).where(Transporter.organisation_id == organisation_id)
        if status is not None:
            stmt = stmt.where(Transporter.status == status)
        return list(self._session.scalars(stmt.order_by(Transporter.created_at.desc())))

    def add(self, transporter: Transporter) -> Transporter:
        self._session.add(transporter)
        self._session.flush()
        return transporter

    def save(self, transporter: Transporter) -> Transporter:
        self._session.add(transporter)
        self._session.flush()
        return transporter


class TransporterPermitRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, permit_id: UUID) -> TransporterPermit | None:
        return self._session.get(TransporterPermit, permit_id)

    def list_for_transporter(self, transporter_id: UUID) -> list[TransporterPermit]:
        stmt = select(TransporterPermit).where(
            TransporterPermit.transporter_id == transporter_id
        )
        return list(
            self._session.scalars(stmt.order_by(TransporterPermit.expiry_date.asc()))
        )

    def add(self, permit: TransporterPermit) -> TransporterPermit:
        self._session.add(permit)
        self._session.flush()
        return permit

    def save(self, permit: TransporterPermit) -> TransporterPermit:
        self._session.add(permit)
        self._session.flush()
        return permit


class ServiceAreaRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, area_id: UUID) -> ServiceArea | None:
        return self._session.get(ServiceArea, area_id)

    def list_for_transporter(self, transporter_id: UUID) -> list[ServiceArea]:
        stmt = select(ServiceArea).where(ServiceArea.transporter_id == transporter_id)
        return list(self._session.scalars(stmt.order_by(ServiceArea.created_at.desc())))

    def add(self, area: ServiceArea) -> ServiceArea:
        self._session.add(area)
        self._session.flush()
        return area

    def save(self, area: ServiceArea) -> ServiceArea:
        self._session.add(area)
        self._session.flush()
        return area


class VehicleRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, vehicle_id: UUID) -> Vehicle | None:
        return self._session.get(Vehicle, vehicle_id)

    def list_for_transporter(self, transporter_id: UUID) -> list[Vehicle]:
        stmt = select(Vehicle).where(Vehicle.transporter_id == transporter_id)
        return list(self._session.scalars(stmt.order_by(Vehicle.created_at.desc())))

    def add(self, vehicle: Vehicle) -> Vehicle:
        self._session.add(vehicle)
        self._session.flush()
        return vehicle

    def save(self, vehicle: Vehicle) -> Vehicle:
        self._session.add(vehicle)
        self._session.flush()
        return vehicle


class RateCardRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, rate_card_id: UUID) -> RateCard | None:
        return self._session.get(RateCard, rate_card_id)

    def list_for_transporter(self, transporter_id: UUID) -> list[RateCard]:
        stmt = select(RateCard).where(RateCard.transporter_id == transporter_id)
        return list(self._session.scalars(stmt.order_by(RateCard.created_at.desc())))

    def add(self, rate_card: RateCard) -> RateCard:
        self._session.add(rate_card)
        self._session.flush()
        return rate_card

    def save(self, rate_card: RateCard) -> RateCard:
        self._session.add(rate_card)
        self._session.flush()
        return rate_card


class ShipmentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, shipment_id: UUID) -> Shipment | None:
        return self._session.get(Shipment, shipment_id)

    def get_with_relations(self, shipment_id: UUID) -> Shipment | None:
        return (
            self._session.execute(
                select(Shipment)
                .options(
                    selectinload(Shipment.transporter),
                    selectinload(Shipment.pickup_facility),
                    selectinload(Shipment.delivery_facility),
                    selectinload(Shipment.loads),
                )
                .where(Shipment.id == shipment_id)
            )
            .scalars()
            .first()
        )

    def list_for_organisation(
        self,
        organisation_id: UUID,
        *,
        status: str | None = None,
        role: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Shipment], int]:
        stmt = select(Shipment).where(Shipment.organisation_id == organisation_id)
        if status is not None:
            stmt = stmt.where(Shipment.status == status)
        count_stmt = select(sa.func.count()).select_from(stmt.subquery())
        total = self._session.execute(count_stmt).scalar() or 0
        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size).order_by(Shipment.created_at.desc())
        items = list(self._session.scalars(stmt))
        return items, total

    def add(self, shipment: Shipment) -> Shipment:
        self._session.add(shipment)
        self._session.flush()
        return shipment

    def save(self, shipment: Shipment) -> Shipment:
        self._session.add(shipment)
        self._session.flush()
        return shipment


class LoadRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, load_id: UUID) -> Load | None:
        return self._session.get(Load, load_id)

    def list_for_shipment(self, shipment_id: UUID) -> list[Load]:
        stmt = select(Load).where(Load.shipment_id == shipment_id)
        return list(self._session.scalars(stmt.order_by(Load.created_at.asc())))

    def add(self, load: Load) -> Load:
        self._session.add(load)
        self._session.flush()
        return load

    def save(self, load: Load) -> Load:
        self._session.add(load)
        self._session.flush()
        return load


class CustodyEventRepository:
    """Append-only custody event repository. Exposes ``add`` only."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, event_id: UUID) -> CustodyEvent | None:
        return self._session.get(CustodyEvent, event_id)

    def get_latest_for_shipment(self, shipment_id: UUID) -> CustodyEvent | None:
        return self._session.scalar(
            select(CustodyEvent)
            .where(CustodyEvent.shipment_id == shipment_id)
            .order_by(CustodyEvent.occurred_at.desc(), CustodyEvent.created_at.desc())
        )

    def get_latest_for_order(self, order_id: UUID) -> CustodyEvent | None:
        return self._session.scalar(
            select(CustodyEvent)
            .where(CustodyEvent.order_id == order_id)
            .order_by(CustodyEvent.occurred_at.desc(), CustodyEvent.created_at.desc())
        )

    def list_for_shipment(self, shipment_id: UUID) -> list[CustodyEvent]:
        return list(
            self._session.scalars(
                select(CustodyEvent)
                .where(CustodyEvent.shipment_id == shipment_id)
                .order_by(CustodyEvent.occurred_at.asc())
            )
        )

    def list_for_order(self, order_id: UUID) -> list[CustodyEvent]:
        return list(
            self._session.scalars(
                select(CustodyEvent)
                .where(CustodyEvent.order_id == order_id)
                .order_by(CustodyEvent.occurred_at.asc())
            )
        )

    def add(self, event: CustodyEvent) -> CustodyEvent:
        self._session.add(event)
        self._session.flush()
        return event


class BuyerReceiptRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, receipt_id: UUID) -> BuyerReceipt | None:
        return self._session.get(BuyerReceipt, receipt_id)

    def get_by_shipment(self, shipment_id: UUID) -> list[BuyerReceipt]:
        stmt = select(BuyerReceipt).where(BuyerReceipt.shipment_id == shipment_id)
        return list(
            self._session.scalars(stmt.order_by(BuyerReceipt.created_at.desc()))
        )

    def add(self, receipt: BuyerReceipt) -> BuyerReceipt:
        self._session.add(receipt)
        self._session.flush()
        return receipt

    def save(self, receipt: BuyerReceipt) -> BuyerReceipt:
        self._session.add(receipt)
        self._session.flush()
        return receipt


class DisputeRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, dispute_id: UUID) -> Dispute | None:
        return self._session.get(Dispute, dispute_id)

    def list_for_organisation(
        self, organisation_id: UUID, *, status: str | None = None
    ) -> list[Dispute]:
        stmt = select(Dispute).where(
            sa.or_(
                Dispute.buyer_organisation_id == organisation_id,
                Dispute.transporter_organisation_id == organisation_id,
            )
        )
        if status is not None:
            stmt = stmt.where(Dispute.status == status)
        return list(self._session.scalars(stmt.order_by(Dispute.created_at.desc())))

    def list_open(self) -> list[Dispute]:
        return list(
            self._session.scalars(
                select(Dispute)
                .where(Dispute.status == "OPEN")
                .order_by(Dispute.created_at.desc())
            )
        )

    def add(self, dispute: Dispute) -> Dispute:
        self._session.add(dispute)
        self._session.flush()
        return dispute

    def save(self, dispute: Dispute) -> Dispute:
        self._session.add(dispute)
        self._session.flush()
        return dispute


class EnvironmentalImpactRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, impact_id: UUID) -> EnvironmentalImpact | None:
        return self._session.get(EnvironmentalImpact, impact_id)

    def list_for_shipment(self, shipment_id: UUID) -> list[EnvironmentalImpact]:
        stmt = select(EnvironmentalImpact).where(
            EnvironmentalImpact.shipment_id == shipment_id
        )
        return list(
            self._session.scalars(stmt.order_by(EnvironmentalImpact.created_at.desc()))
        )

    def add(self, impact: EnvironmentalImpact) -> EnvironmentalImpact:
        self._session.add(impact)
        self._session.flush()
        return impact

    def save(self, impact: EnvironmentalImpact) -> EnvironmentalImpact:
        self._session.add(impact)
        self._session.flush()
        return impact


__all__ = [
    "BuyerReceiptRepository",
    "CustodyEventRepository",
    "DisputeRepository",
    "EnvironmentalImpactRepository",
    "LoadRepository",
    "OrderRepository",
    "RateCardRepository",
    "ServiceAreaRepository",
    "ShipmentRepository",
    "TransporterPermitRepository",
    "TransporterRepository",
    "VehicleRepository",
]
