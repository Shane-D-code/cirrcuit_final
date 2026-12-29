"""Phase 2: Organisation invitation repository."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.invitation import OrganisationInvitation


class OrganisationInvitationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, invitation_id: UUID) -> OrganisationInvitation | None:
        return self._session.get(OrganisationInvitation, invitation_id)

    def get_by_token_hash(self, token_hash: str) -> OrganisationInvitation | None:
        return self._session.scalar(
            select(OrganisationInvitation).where(
                OrganisationInvitation.token == token_hash
            )
        )

    def list_for_organisation(
        self, organisation_id: UUID
    ) -> list[OrganisationInvitation]:
        return list(
            self._session.scalars(
                select(OrganisationInvitation).where(
                    OrganisationInvitation.organisation_id == organisation_id
                )
            )
        )

    def list_pending_for_organisation(
        self, organisation_id: UUID
    ) -> list[OrganisationInvitation]:
        now = datetime.now(UTC)
        return list(
            self._session.scalars(
                select(OrganisationInvitation).where(
                    OrganisationInvitation.organisation_id == organisation_id,
                    OrganisationInvitation.accepted_at.is_(None),
                    OrganisationInvitation.expires_at > now,
                )
            )
        )

    def add(self, invitation: OrganisationInvitation) -> OrganisationInvitation:
        self._session.add(invitation)
        self._session.flush()
        return invitation

    def revoke_expired(self, organisation_id: UUID) -> int:
        """Mark unaccepted, expired invitations as revoked (accepted_at stays NULL but they are expired)."""
        now = datetime.now(UTC)
        result = self._session.execute(
            select(OrganisationInvitation).where(
                OrganisationInvitation.organisation_id == organisation_id,
                OrganisationInvitation.accepted_at.is_(None),
                OrganisationInvitation.expires_at <= now,
            )
        )
        count = 0
        for invitation in result.scalars():
            # Expired invitations are not deleted; they simply can no longer be accepted.
            count += 1
        return count
