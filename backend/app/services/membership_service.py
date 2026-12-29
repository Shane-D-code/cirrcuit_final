"""Phase 2: Organisation membership service.

Handles multi-organisation membership, role assignment, membership
revocation, and organisation switching (active tenant context).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TypeAlias
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.models.membership import MembershipStatus, OrganisationMembership
from app.models.user import User, UserRole
from app.repositories.membership_repository import OrganisationMembershipRepository
from app.repositories.organisation_repository import OrganisationRepository
from app.repositories.user_repository import UserRepository
from app.schemas.governance import MembershipCreate, MembershipUpdate
from app.services.audit_service import record_audit_event

MembershipStatusFilter: TypeAlias = str


class MembershipService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._memberships = OrganisationMembershipRepository(session)
        self._organisations = OrganisationRepository(session)
        self._users = UserRepository(session)

    # -- read --

    def list_for_user(self, user_id: UUID) -> list[OrganisationMembership]:
        return self._memberships.list_for_user(user_id)

    def list_active_for_user(self, user_id: UUID) -> list[OrganisationMembership]:
        return self._memberships.list_active_for_user(user_id)

    def list_for_organisation(
        self, actor: User, organisation_id: UUID
    ) -> list[OrganisationMembership]:
        # Tenant boundary: actor can only list memberships for organisations they
        # belong to (unless platform admin - handled by caller).
        if actor.role is not UserRole.ADMIN:
            membership = self._memberships.get_for_user_org(actor.id, organisation_id)
            if membership is None or membership.status != MembershipStatus.ACTIVE:
                raise ForbiddenError(
                    "insufficient_permissions",
                    "You are not a member of this organisation.",
                )
        return self._memberships.list_for_organisation(organisation_id)

    def get_for_user_org(
        self, user_id: UUID, organisation_id: UUID
    ) -> OrganisationMembership | None:
        return self._memberships.get_for_user_org(user_id, organisation_id)

    # -- create --

    def create_membership(
        self, actor: User, payload: MembershipCreate
    ) -> OrganisationMembership:
        """Create a membership. Requires ADMIN on the target organisation."""
        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only organisation administrators can create memberships.",
            )

        # Target organisation must exist and be the actor's org (tenant boundary).
        organisation = self._organisations.get_by_id(payload.organisation_id)
        if organisation is None:
            raise NotFoundError("organisation_not_found", "Organisation not found.")
        if actor.organisation_id != payload.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only create memberships in your own organisation.",
            )

        user = self._users.get_by_id(payload.user_id)
        if user is None:
            raise NotFoundError("user_not_found", "User not found.")

        existing = self._memberships.get_for_user_org(
            payload.user_id, payload.organisation_id
        )
        if existing is not None:
            raise ConflictError(
                "membership_already_exists",
                "A membership already exists for this user and organisation.",
            )

        membership = OrganisationMembership(
            user_id=payload.user_id,
            organisation_id=payload.organisation_id,
            status=payload.status,
            role=payload.role,
            invited_by_user_id=actor.id,
            invited_at=datetime.now(UTC),
            accepted_at=(
                datetime.now(UTC) if payload.status == MembershipStatus.ACTIVE else None
            ),
            expires_at=payload.expires_at,
        )
        self._memberships.add(membership)
        record_audit_event(
            self._session,
            organisation_id=payload.organisation_id,
            actor_user_id=actor.id,
            action="membership.created",
            entity_type="membership",
            entity_id=membership.id,
            metadata={
                "user_id": str(payload.user_id),
                "role": payload.role,
                "status": payload.status.value,
            },
        )
        self._session.commit()
        self._session.refresh(membership)
        return membership

    # -- update --

    def update_membership(
        self, actor: User, membership_id: UUID, payload: MembershipUpdate
    ) -> OrganisationMembership:
        membership = self._memberships.get_by_id(membership_id)
        if membership is None:
            raise NotFoundError("membership_not_found", "Membership not found.")

        # Authorisation: actor must be ADMIN of the membership's organisation.
        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only organisation administrators can update memberships.",
            )
        if actor.organisation_id != membership.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only update memberships in your own organisation.",
            )

        changes: dict[str, object] = {}
        if payload.status is not None:
            membership.status = payload.status
            changes["status"] = payload.status.value
            if (
                payload.status == MembershipStatus.ACTIVE
                and membership.accepted_at is None
            ):
                membership.accepted_at = datetime.now(UTC)
        if payload.role is not None:
            membership.role = payload.role
            changes["role"] = payload.role
        if payload.expires_at is not None:
            membership.expires_at = payload.expires_at
            changes["expires_at"] = payload.expires_at.isoformat()

        if not changes:
            return membership

        record_audit_event(
            self._session,
            organisation_id=membership.organisation_id,
            actor_user_id=actor.id,
            action="membership.updated",
            entity_type="membership",
            entity_id=membership.id,
            metadata=changes,
        )
        self._session.commit()
        self._session.refresh(membership)
        return membership

    # -- revocation --

    def revoke_membership(
        self, actor: User, membership_id: UUID
    ) -> OrganisationMembership:
        """Revoke a membership (status -> REVOKED)."""
        membership = self._memberships.get_by_id(membership_id)
        if membership is None:
            raise NotFoundError("membership_not_found", "Membership not found.")

        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only organisation administrators can revoke memberships.",
            )
        if actor.organisation_id != membership.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only revoke memberships in your own organisation.",
            )

        # Cannot revoke your own membership (prevent self-lockout).
        if actor.id == membership.user_id:
            raise ValidationError(
                "cannot_revoke_own_membership",
                "You cannot revoke your own membership.",
            )

        membership.status = MembershipStatus.REVOKED
        record_audit_event(
            self._session,
            organisation_id=membership.organisation_id,
            actor_user_id=actor.id,
            action="membership.revoked",
            entity_type="membership",
            entity_id=membership.id,
            metadata={"user_id": str(membership.user_id)},
        )
        self._session.commit()
        self._session.refresh(membership)
        return membership

    # -- expiry --

    def expire_memberships_for_organisation(self, organisation_id: UUID) -> int:
        """Expire memberships whose expires_at has passed."""
        return self._memberships.expire_memberships(organisation_id)
