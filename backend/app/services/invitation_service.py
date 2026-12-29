"""Phase 2: Organisation invitation service.

Handles invitation creation, acceptance, expiry and revocation.
Accepting an invitation creates an OrganisationMembership (ACTIVE).
Invitation tokens are hashed at rest; the raw token is returned once at
creation time for out-of-band delivery.
"""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
)
from app.core.security import hash_refresh_token
from app.db.tenant import set_tenant_context
from app.models.invitation import OrganisationInvitation
from app.models.membership import MembershipStatus, OrganisationMembership
from app.models.user import User, UserRole
from app.repositories.invitation_repository import OrganisationInvitationRepository
from app.repositories.membership_repository import OrganisationMembershipRepository
from app.repositories.organisation_repository import OrganisationRepository
from app.schemas.governance import InvitationAccept, InvitationCreate
from app.services.audit_service import record_audit_event


class InvitationService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._invitations = OrganisationInvitationRepository(session)
        self._memberships = OrganisationMembershipRepository(session)
        self._organisations = OrganisationRepository(session)

    # -- read --

    def list_for_organisation(self, actor: User, organisation_id: UUID):
        if actor.organisation_id != organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only list invitations for your own organisation.",
            )
        return self._invitations.list_for_organisation(organisation_id)

    def list_pending_for_organisation(self, actor: User, organisation_id: UUID):
        if actor.organisation_id != organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only list invitations for your own organisation.",
            )
        return self._invitations.list_pending_for_organisation(organisation_id)

    # -- create --

    def create_invitation(
        self, actor: User, payload: InvitationCreate
    ) -> tuple[OrganisationInvitation, str]:
        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only organisation administrators can create invitations.",
            )

        organisation = self._organisations.get_by_id(actor.organisation_id)
        if organisation is None:
            raise NotFoundError("organisation_not_found", "Organisation not found.")

        existing = self._invitations.list_pending_for_organisation(
            actor.organisation_id
        )
        if any(inv.email.lower() == payload.email.lower() for inv in existing):
            raise ConflictError(
                "invitation_already_exists",
                "A pending invitation already exists for this email address.",
            )

        raw_token = secrets.token_urlsafe(32)
        token_hash = hash_refresh_token(raw_token)
        expires_at = datetime.now(UTC) + timedelta(days=payload.expires_in_days)

        invitation = OrganisationInvitation(
            organisation_id=actor.organisation_id,
            email=payload.email.lower(),
            role=payload.role,
            invited_by_user_id=actor.id,
            token=token_hash,
            expires_at=expires_at,
        )
        self._invitations.add(invitation)
        record_audit_event(
            self._session,
            organisation_id=actor.organisation_id,
            actor_user_id=actor.id,
            action="invitation.created",
            entity_type="invitation",
            entity_id=invitation.id,
            metadata={"email": payload.email, "role": payload.role},
        )
        self._session.commit()
        self._session.refresh(invitation)
        return invitation, raw_token

    # -- accept --

    def accept_invitation(
        self, actor: User, payload: InvitationAccept
    ) -> OrganisationMembership:
        # Look up by token hash (presented token is hashed before comparison).
        token_hash = hash_refresh_token(payload.token)
        lookup = self._session.execute(
            text(
                "SELECT id, organisation_id FROM circuit_lookup_invitation_by_token_hash(:token_hash)"
            ),
            {"token_hash": token_hash},
        ).first()
        if lookup is None:
            raise NotFoundError("invitation_not_found", "Invitation not found.")
        set_tenant_context(self._session, lookup.organisation_id)
        invitation = self._invitations.get_by_token_hash(token_hash)
        if invitation is None:
            raise NotFoundError("invitation_not_found", "Invitation not found.")

        if invitation.is_accepted:
            raise ConflictError(
                "invitation_already_accepted",
                "This invitation has already been accepted.",
            )
        if invitation.is_expired:
            raise UnauthorizedError(
                "invitation_expired",
                "This invitation has expired.",
            )

        membership = OrganisationMembership(
            user_id=actor.id,
            organisation_id=invitation.organisation_id,
            status=MembershipStatus.ACTIVE,
            role=invitation.role,
            invited_by_user_id=invitation.invited_by_user_id,
            accepted_at=datetime.now(UTC),
        )
        self._memberships.add(membership)

        invitation.accepted_at = datetime.now(UTC)
        invitation.accepted_by_user_id = actor.id

        record_audit_event(
            self._session,
            organisation_id=invitation.organisation_id,
            actor_user_id=actor.id,
            action="invitation.accepted",
            entity_type="invitation",
            entity_id=invitation.id,
            metadata={"user_id": str(actor.id), "role": invitation.role},
        )
        self._session.commit()
        self._session.refresh(membership)
        return membership

    # -- revocation --

    def revoke_invitation(self, actor: User, invitation_id: UUID) -> None:
        invitation = self._invitations.get_by_id(invitation_id)
        if invitation is None:
            raise NotFoundError("invitation_not_found", "Invitation not found.")

        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only organisation administrators can revoke invitations.",
            )
        if actor.organisation_id != invitation.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only revoke invitations in your own organisation.",
            )

        self._session.delete(invitation)
        record_audit_event(
            self._session,
            organisation_id=invitation.organisation_id,
            actor_user_id=actor.id,
            action="invitation.revoked",
            entity_type="invitation",
            entity_id=invitation.id,
            metadata={"email": invitation.email},
        )
        self._session.commit()
