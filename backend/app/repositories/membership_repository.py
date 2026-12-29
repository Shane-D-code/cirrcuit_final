"""Phase 2: Organisation membership repository."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TypeAlias
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.membership import MembershipStatus, OrganisationMembership

MembershipStatusFilter: TypeAlias = str


class OrganisationMembershipRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, membership_id: UUID) -> OrganisationMembership | None:
        return self._session.get(OrganisationMembership, membership_id)

    def get_for_user_org(
        self, user_id: UUID, organisation_id: UUID
    ) -> OrganisationMembership | None:
        return self._session.scalar(
            select(OrganisationMembership).where(
                OrganisationMembership.user_id == user_id,
                OrganisationMembership.organisation_id == organisation_id,
            )
        )

    def list_for_user(self, user_id: UUID) -> list[OrganisationMembership]:
        return list(
            self._session.scalars(
                select(OrganisationMembership).where(
                    OrganisationMembership.user_id == user_id
                )
            )
        )

    def list_for_organisation(
        self,
        organisation_id: UUID,
        status: MembershipStatusFilter | None = None,
    ) -> list[OrganisationMembership]:
        stmt = select(OrganisationMembership).where(
            OrganisationMembership.organisation_id == organisation_id
        )
        if status is not None:
            stmt = stmt.where(OrganisationMembership.status == status)
        return list(self._session.scalars(stmt))

    def list_active_for_user(self, user_id: UUID) -> list[OrganisationMembership]:
        return list(
            self._session.scalars(
                select(OrganisationMembership).where(
                    OrganisationMembership.user_id == user_id,
                    OrganisationMembership.status == "ACTIVE",
                )
            )
        )

    def add(self, membership: OrganisationMembership) -> OrganisationMembership:
        self._session.add(membership)
        self._session.flush()
        return membership

    def expire_memberships(self, organisation_id: UUID) -> int:
        """Mark all non-terminal memberships for an organisation as EXPIRED."""
        now = datetime.now(UTC)
        result = self._session.execute(
            select(OrganisationMembership).where(
                OrganisationMembership.organisation_id == organisation_id,
                OrganisationMembership.status.in_(
                    [
                        MembershipStatus.PENDING,
                        MembershipStatus.ACTIVE,
                        MembershipStatus.SUSPENDED,
                    ]
                ),
                OrganisationMembership.expires_at.isnot(None),
                OrganisationMembership.expires_at <= now,
            )
        )
        count = 0
        for membership in result.scalars():
            membership.status = MembershipStatus.EXPIRED
            count += 1
        return count
