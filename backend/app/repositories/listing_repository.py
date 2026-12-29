"""Phase 3: Listing repository.

Read/write access to supply_listings and demand_listings tables. All queries
are scoped by organisation_id; PostgreSQL RLS provides defence in depth.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.listing import DemandListing, SupplyListing


class SupplyListingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, listing_id: UUID) -> SupplyListing | None:
        return self._session.get(SupplyListing, listing_id)

    def get_with_relations(self, listing_id: UUID) -> SupplyListing | None:
        return (
            self._session.execute(
                select(SupplyListing)
                .options(
                    selectinload(SupplyListing.organisation),
                    selectinload(SupplyListing.facility),
                    selectinload(SupplyListing.material_profile),
                    selectinload(SupplyListing.material_concept),
                    selectinload(SupplyListing.suitability_assessment),
                )
                .where(SupplyListing.id == listing_id)
            )
            .scalars()
            .first()
        )

    def list_for_organisation(
        self,
        organisation_id: UUID,
        *,
        material_concept_id: UUID | None = None,
        status: str | None = None,
        location: str | None = None,
        availability_date_from: date | None = None,
        availability_date_to: date | None = None,
        min_quantity: Decimal | None = None,
        max_quantity: Decimal | None = None,
        quantity_unit: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[SupplyListing], int]:
        stmt = select(SupplyListing).where(
            SupplyListing.organisation_id == organisation_id
        )
        if material_concept_id is not None:
            stmt = stmt.where(SupplyListing.material_concept_id == material_concept_id)
        if status is not None:
            stmt = stmt.where(SupplyListing.status == status)
        if location is not None:
            stmt = stmt.where(SupplyListing.location.ilike(f"%{location}%"))
        if availability_date_from is not None:
            stmt = stmt.where(SupplyListing.availability_date >= availability_date_from)
        if availability_date_to is not None:
            stmt = stmt.where(SupplyListing.availability_date <= availability_date_to)
        if min_quantity is not None:
            stmt = stmt.where(SupplyListing.available_quantity >= min_quantity)
        if max_quantity is not None:
            stmt = stmt.where(SupplyListing.available_quantity <= max_quantity)
        if quantity_unit is not None:
            stmt = stmt.where(SupplyListing.quantity_unit == quantity_unit)

        count_stmt = select(sa.func.count()).select_from(stmt.subquery())
        total = self._session.execute(count_stmt).scalar() or 0

        offset = (page - 1) * page_size
        stmt = (
            stmt.offset(offset)
            .limit(page_size)
            .order_by(SupplyListing.created_at.desc())
        )
        items = list(self._session.scalars(stmt))
        return items, total

    def list_public(
        self,
        *,
        material_concept_id: UUID | None = None,
        status: str | None = None,
        location: str | None = None,
        availability_date_from: date | None = None,
        availability_date_to: date | None = None,
        min_quantity: Decimal | None = None,
        max_quantity: Decimal | None = None,
        quantity_unit: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[SupplyListing], int]:
        """List published supply listings visible across organisations (public view)."""
        stmt = select(SupplyListing).where(SupplyListing.status == "PUBLISHED")
        if material_concept_id is not None:
            stmt = stmt.where(SupplyListing.material_concept_id == material_concept_id)
        if status is not None:
            stmt = stmt.where(SupplyListing.status == status)
        if location is not None:
            stmt = stmt.where(SupplyListing.location.ilike(f"%{location}%"))
        if availability_date_from is not None:
            stmt = stmt.where(SupplyListing.availability_date >= availability_date_from)
        if availability_date_to is not None:
            stmt = stmt.where(SupplyListing.availability_date <= availability_date_to)
        if min_quantity is not None:
            stmt = stmt.where(SupplyListing.available_quantity >= min_quantity)
        if max_quantity is not None:
            stmt = stmt.where(SupplyListing.available_quantity <= max_quantity)
        if quantity_unit is not None:
            stmt = stmt.where(SupplyListing.quantity_unit == quantity_unit)

        count_stmt = select(sa.func.count()).select_from(stmt.subquery())
        total = self._session.execute(count_stmt).scalar() or 0

        offset = (page - 1) * page_size
        stmt = (
            stmt.offset(offset)
            .limit(page_size)
            .order_by(SupplyListing.created_at.desc())
        )
        items = list(self._session.scalars(stmt))
        return items, total

    def add(self, listing: SupplyListing) -> SupplyListing:
        self._session.add(listing)
        self._session.flush()
        return listing

    def save(self, listing: SupplyListing) -> SupplyListing:
        self._session.add(listing)
        self._session.flush()
        return listing


class DemandListingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, listing_id: UUID) -> DemandListing | None:
        return self._session.get(DemandListing, listing_id)

    def list_for_organisation(
        self,
        organisation_id: UUID,
        *,
        material_concept_id: UUID | None = None,
        status: str | None = None,
        location: str | None = None,
        target_delivery_date_from: date | None = None,
        target_delivery_date_to: date | None = None,
        min_quantity: Decimal | None = None,
        max_quantity: Decimal | None = None,
        quantity_unit: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[DemandListing], int]:
        stmt = select(DemandListing).where(
            DemandListing.organisation_id == organisation_id
        )
        if material_concept_id is not None:
            stmt = stmt.where(DemandListing.material_concept_id == material_concept_id)
        if status is not None:
            stmt = stmt.where(DemandListing.status == status)
        if location is not None:
            stmt = stmt.where(DemandListing.delivery_location.ilike(f"%{location}%"))
        if target_delivery_date_from is not None:
            stmt = stmt.where(
                DemandListing.target_delivery_date >= target_delivery_date_from
            )
        if target_delivery_date_to is not None:
            stmt = stmt.where(
                DemandListing.target_delivery_date <= target_delivery_date_to
            )
        if min_quantity is not None:
            stmt = stmt.where(DemandListing.required_quantity >= min_quantity)
        if max_quantity is not None:
            stmt = stmt.where(DemandListing.required_quantity <= max_quantity)
        if quantity_unit is not None:
            stmt = stmt.where(DemandListing.quantity_unit == quantity_unit)

        count_stmt = select(sa.func.count()).select_from(stmt.subquery())
        total = self._session.execute(count_stmt).scalar() or 0

        offset = (page - 1) * page_size
        stmt = (
            stmt.offset(offset)
            .limit(page_size)
            .order_by(DemandListing.created_at.desc())
        )
        items = list(self._session.scalars(stmt))
        return items, total

    def list_public(
        self,
        *,
        material_concept_id: UUID | None = None,
        status: str | None = None,
        location: str | None = None,
        target_delivery_date_from: date | None = None,
        target_delivery_date_to: date | None = None,
        min_quantity: Decimal | None = None,
        max_quantity: Decimal | None = None,
        quantity_unit: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[DemandListing], int]:
        """List published demand listings visible across organisations (public view)."""
        stmt = select(DemandListing).where(DemandListing.status == "PUBLISHED")
        if material_concept_id is not None:
            stmt = stmt.where(DemandListing.material_concept_id == material_concept_id)
        if status is not None:
            stmt = stmt.where(DemandListing.status == status)
        if location is not None:
            stmt = stmt.where(DemandListing.delivery_location.ilike(f"%{location}%"))
        if target_delivery_date_from is not None:
            stmt = stmt.where(
                DemandListing.target_delivery_date >= target_delivery_date_from
            )
        if target_delivery_date_to is not None:
            stmt = stmt.where(
                DemandListing.target_delivery_date <= target_delivery_date_to
            )
        if min_quantity is not None:
            stmt = stmt.where(DemandListing.required_quantity >= min_quantity)
        if max_quantity is not None:
            stmt = stmt.where(DemandListing.required_quantity <= max_quantity)
        if quantity_unit is not None:
            stmt = stmt.where(DemandListing.quantity_unit == quantity_unit)

        count_stmt = select(sa.func.count()).select_from(stmt.subquery())
        total = self._session.execute(count_stmt).scalar() or 0

        offset = (page - 1) * page_size
        stmt = (
            stmt.offset(offset)
            .limit(page_size)
            .order_by(DemandListing.created_at.desc())
        )
        items = list(self._session.scalars(stmt))
        return items, total

    def add(self, listing: DemandListing) -> DemandListing:
        self._session.add(listing)
        self._session.flush()
        return listing

    def save(self, listing: DemandListing) -> DemandListing:
        self._session.add(listing)
        self._session.flush()
        return listing
