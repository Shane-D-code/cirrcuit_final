"""Phase 5: Quotation, offer, order and notification repositories.

All queries are scoped by organisation_id; PostgreSQL RLS provides defence in
depth. Repositories are the only place that builds SQLAlchemy statements for
these entities.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.listing import DemandListing, SupplyListing
from app.models.quotations import (
    NotificationDelivery,
    NotificationEvent,
    OfferRevision,
    Order,
    OrderStatusHistory,
    QuoteRequest,
)


class QuoteRequestRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, quote_request_id: UUID) -> QuoteRequest | None:
        return self._session.get(QuoteRequest, quote_request_id)

    def get_with_relations(self, quote_request_id: UUID) -> QuoteRequest | None:
        return (
            self._session.execute(
                select(QuoteRequest)
                .options(
                    selectinload(QuoteRequest.supply_listing).selectinload(
                        SupplyListing.organisation
                    ),
                    selectinload(QuoteRequest.demand_listing).selectinload(
                        DemandListing.organisation
                    ),
                    selectinload(QuoteRequest.match_result),
                    selectinload(QuoteRequest.match_decision),
                    selectinload(QuoteRequest.offers),
                    selectinload(QuoteRequest.order),
                )
                .where(QuoteRequest.id == quote_request_id)
            )
            .scalars()
            .first()
        )

    def list_for_buyer(
        self,
        organisation_id: UUID,
        *,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[QuoteRequest], int]:
        """Quote requests sent by the buyer organisation (sent quotes inbox)."""
        stmt = select(QuoteRequest).where(
            QuoteRequest.organisation_id == organisation_id
        )
        if status is not None:
            stmt = stmt.where(QuoteRequest.status == status)
        return self._page(stmt)

    def list_for_seller(
        self,
        organisation_id: UUID,
        *,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[QuoteRequest], int]:
        """Quote requests received by the seller organisation (quote inbox)."""
        stmt = select(QuoteRequest).where(
            QuoteRequest.seller_organisation_id == organisation_id
        )
        if status is not None:
            stmt = stmt.where(QuoteRequest.status == status)
        return self._page(stmt)

    def _page(self, stmt: sa.Select) -> tuple[list[QuoteRequest], int]:
        count_stmt = select(sa.func.count()).select_from(stmt.subquery())
        total = self._session.execute(count_stmt).scalar() or 0
        stmt = stmt.order_by(QuoteRequest.created_at.desc())
        items = list(self._session.scalars(stmt))
        return items, int(total)

    def add(self, quote_request: QuoteRequest) -> QuoteRequest:
        self._session.add(quote_request)
        self._session.flush()
        return quote_request

    def save(self, quote_request: QuoteRequest) -> QuoteRequest:
        self._session.add(quote_request)
        self._session.flush()
        return quote_request


class OfferRevisionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, offer_id: UUID) -> OfferRevision | None:
        return self._session.get(OfferRevision, offer_id)

    def get_with_relations(self, offer_id: UUID) -> OfferRevision | None:
        return (
            self._session.execute(
                select(OfferRevision)
                .options(
                    selectinload(OfferRevision.quote_request).selectinload(
                        QuoteRequest.supply_listing
                    ),
                    selectinload(OfferRevision.quote_request).selectinload(
                        QuoteRequest.demand_listing
                    ),
                )
                .where(OfferRevision.id == offer_id)
            )
            .scalars()
            .first()
        )

    def lock_for_update(self, offer_id: UUID) -> OfferRevision | None:
        """Lock the offer row (with relations) for concurrent acceptance."""
        return (
            self._session.execute(
                select(OfferRevision)
                .options(
                    selectinload(OfferRevision.quote_request).selectinload(
                        QuoteRequest.supply_listing
                    ),
                    selectinload(OfferRevision.quote_request).selectinload(
                        QuoteRequest.demand_listing
                    ),
                )
                .where(OfferRevision.id == offer_id)
                .with_for_update()
            )
            .scalars()
            .first()
        )

    def get_by_id_for_update(self, offer_id: UUID) -> OfferRevision | None:
        """Lock the offer row for concurrent acceptance/revision handling."""
        return (
            self._session.execute(
                select(OfferRevision)
                .where(OfferRevision.id == offer_id)
                .with_for_update()
            )
            .scalars()
            .first()
        )

    def get_current_submitted(self, quote_request_id: UUID) -> OfferRevision | None:
        """The single SUBMITTED revision for a quote request, if any."""
        return (
            self._session.execute(
                select(OfferRevision).where(
                    OfferRevision.quote_request_id == quote_request_id,
                    OfferRevision.status == "SUBMITTED",
                )
            )
            .scalars()
            .first()
        )

    def list_for_quote_request(self, quote_request_id: UUID) -> list[OfferRevision]:
        return list(
            self._session.execute(
                select(OfferRevision)
                .where(OfferRevision.quote_request_id == quote_request_id)
                .order_by(OfferRevision.revision_number.asc())
            )
            .scalars()
            .all()
        )

    def list_for_organisation(
        self,
        organisation_id: UUID,
        *,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[OfferRevision], int]:
        stmt = select(OfferRevision).where(
            OfferRevision.organisation_id == organisation_id
        )
        if status is not None:
            stmt = stmt.where(OfferRevision.status == status)
        count_stmt = select(sa.func.count()).select_from(stmt.subquery())
        total = self._session.execute(count_stmt).scalar() or 0
        stmt = (
            stmt.order_by(OfferRevision.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self._session.scalars(stmt))
        return items, int(total)

    def supersede_current_submitted(
        self, quote_request_id: UUID
    ) -> list[OfferRevision]:
        """Mark the current SUBMITTED revision (if any) as SUPERSEDED."""
        current = self.get_current_submitted(quote_request_id)
        if current is None:
            return []
        current.status = "SUPERSEDED"
        self._session.add(current)
        self._session.flush()
        return [current]

    def add(self, offer: OfferRevision) -> OfferRevision:
        self._session.add(offer)
        self._session.flush()
        return offer

    def save(self, offer: OfferRevision) -> OfferRevision:
        self._session.add(offer)
        self._session.flush()
        return offer


class OrderRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, order_id: UUID) -> Order | None:
        return self._session.get(Order, order_id)

    def get_by_id_for_update(self, order_id: UUID) -> Order | None:
        return (
            self._session.execute(
                select(Order).where(Order.id == order_id).with_for_update()
            )
            .scalars()
            .first()
        )

    def get_by_offer_id(self, offer_id: UUID) -> Order | None:
        """Idempotency lookup: an order already exists for this offer."""
        return (
            self._session.execute(select(Order).where(Order.offer_id == offer_id))
            .scalars()
            .first()
        )

    def list_for_organisation(
        self,
        organisation_id: UUID,
        *,
        status: str | None = None,
        role: str | None = None,  # "buyer" | "seller" | None
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Order], int]:
        stmt = select(Order)
        if role == "buyer":
            stmt = stmt.where(Order.buyer_organisation_id == organisation_id)
        elif role == "seller":
            stmt = stmt.where(Order.seller_organisation_id == organisation_id)
        else:
            stmt = stmt.where(Order.organisation_id == organisation_id)
        if status is not None:
            stmt = stmt.where(Order.status == status)
        count_stmt = select(sa.func.count()).select_from(stmt.subquery())
        total = self._session.execute(count_stmt).scalar() or 0
        stmt = (
            stmt.order_by(Order.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self._session.scalars(stmt))
        return items, int(total)

    def add(self, order: Order) -> Order:
        self._session.add(order)
        self._session.flush()
        return order

    def save(self, order: Order) -> Order:
        self._session.add(order)
        self._session.flush()
        return order


class OrderStatusHistoryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, history: OrderStatusHistory) -> OrderStatusHistory:
        self._session.add(history)
        self._session.flush()
        return history

    def list_for_order(self, order_id: UUID) -> Sequence[OrderStatusHistory]:
        return list(
            self._session.execute(
                select(OrderStatusHistory)
                .where(OrderStatusHistory.order_id == order_id)
                .order_by(OrderStatusHistory.created_at.asc())
            )
            .scalars()
            .all()
        )


class NotificationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, event_id: UUID):
        return self._session.get(NotificationEvent, event_id)

    def add(self, event: NotificationEvent) -> None:
        self._session.add(event)
        self._session.flush()

    def list_pending(self, limit: int = 100):
        return list(
            self._session.execute(
                select(NotificationEvent)
                .where(NotificationEvent.status == "PENDING")
                .where(NotificationEvent.attempts < NotificationEvent.max_attempts)
                .order_by(NotificationEvent.created_at.asc())
                .limit(limit)
            )
            .scalars()
            .all()
        )

    def list_for_organisation(
        self,
        organisation_id: UUID,
        *,
        type: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ):
        stmt = select(NotificationEvent).where(
            NotificationEvent.organisation_id == organisation_id
        )
        if type is not None:
            stmt = stmt.where(NotificationEvent.type == type)
        count_stmt = select(sa.func.count()).select_from(stmt.subquery())
        total = self._session.execute(count_stmt).scalar() or 0
        stmt = (
            stmt.order_by(NotificationEvent.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self._session.scalars(stmt))
        return items, int(total)

    def mark_sent(self, event: NotificationEvent, at: datetime) -> None:
        event.status = "SENT"
        event.sent_at = at
        event.attempts = (event.attempts or 0) + 1
        self._session.add(event)
        self._session.add(
            NotificationDelivery(
                notification_event_id=event.id,
                organisation_id=event.organisation_id,
                channel="in_app",
                attempt_no=(event.attempts or 0),
                status="sent",
            )
        )
        self._session.flush()

    def mark_failed(self, event: NotificationEvent, at: datetime, error: str) -> None:
        event.attempts = (event.attempts or 0) + 1
        if event.attempts >= (event.max_attempts or 5):
            event.status = "FAILED"
            event.sent_at = at
        else:
            event.status = "PENDING"
        event.last_error = error
        self._session.add(event)
        self._session.flush()

    def list_failed_retryable(self, limit: int = 100):
        return list(
            self._session.execute(
                select(NotificationEvent)
                .where(NotificationEvent.status == "PENDING")
                .where(NotificationEvent.attempts < NotificationEvent.max_attempts)
                .order_by(NotificationEvent.created_at.asc())
                .limit(limit)
            )
            .scalars()
            .all()
        )
