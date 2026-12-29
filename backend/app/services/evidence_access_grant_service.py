"""Phase 2: Evidence access grant service.

Handles grants of access to specific documents for defined parties,
scoped to a specific transaction, with expiration, revocation and
access history through audit events.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ForbiddenError,
    NotFoundError,
)
from app.models.evidence_access_grant import EvidenceAccessGrant
from app.models.user import User, UserRole
from app.modules.ingestion.models import IndustrialDocument
from app.repositories.evidence_access_grant_repository import (
    EvidenceAccessGrantRepository,
)
from app.repositories.organisation_repository import OrganisationRepository
from app.schemas.governance import EvidenceAccessGrantCreate
from app.services.audit_service import record_audit_event


class EvidenceAccessGrantService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._grants = EvidenceAccessGrantRepository(session)
        self._organisations = OrganisationRepository(session)

    # -- read --

    def list_for_document(
        self, actor: User, document_id: UUID
    ) -> list[EvidenceAccessGrant]:
        # Verify document exists and belongs to actor's organisation.
        document = self._session.get(IndustrialDocument, document_id)
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")
        if actor.organisation_id != document.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only view access grants for your own documents.",
            )
        return self._grants.list_for_document(document_id)

    def list_for_grantee_organisation(
        self, actor: User, organisation_id: UUID
    ) -> list[EvidenceAccessGrant]:
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != organisation_id
        ):
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only view grants for your own organisation.",
            )
        return self._grants.list_for_grantee_organisation(organisation_id)

    def list_active_for_document(
        self, actor: User, document_id: UUID
    ) -> list[EvidenceAccessGrant]:
        document = self._session.get(IndustrialDocument, document_id)
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")
        if actor.organisation_id != document.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only view access grants for your own documents.",
            )
        return self._grants.list_active_for_document(document_id)

    # -- create --

    def create_grant(
        self, actor: User, payload: EvidenceAccessGrantCreate
    ) -> EvidenceAccessGrant:
        document = self._session.get(IndustrialDocument, payload.document_id)
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")

        # Grantor must own the document.
        if actor.organisation_id != document.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only grant access to your own documents.",
            )

        # Verify grantee organisation exists via SECURITY DEFINER helper so
        # cross-tenant organisation metadata is never exposed.
        grantee_exists = self._session.execute(
            text("SELECT circuit_org_exists(:org_id)"),
            {"org_id": payload.grantee_organisation_id},
        ).scalar_one()
        if not grantee_exists:
            raise NotFoundError(
                "organisation_not_found", "Grantee organisation not found."
            )

        expires_at = datetime.now(UTC) + timedelta(days=payload.expires_in_days)

        grant = EvidenceAccessGrant(
            document_id=payload.document_id,
            grantee_organisation_id=payload.grantee_organisation_id,
            grantee_user_id=payload.grantee_user_id,
            transaction_id=payload.transaction_id,
            granted_by_user_id=actor.id,
            expires_at=expires_at,
        )
        self._grants.add(grant)
        record_audit_event(
            self._session,
            organisation_id=actor.organisation_id,
            actor_user_id=actor.id,
            action="evidence_access_grant.created",
            entity_type="evidence_access_grant",
            entity_id=grant.id,
            metadata={
                "document_id": str(payload.document_id),
                "grantee_organisation_id": str(payload.grantee_organisation_id),
                "grantee_user_id": (
                    str(payload.grantee_user_id) if payload.grantee_user_id else None
                ),
                "transaction_id": (
                    str(payload.transaction_id) if payload.transaction_id else None
                ),
                "expires_at": expires_at.isoformat(),
            },
        )
        self._session.commit()
        self._session.refresh(grant)
        return grant

    # -- revoke --

    def revoke_grant(self, actor: User, grant_id: UUID) -> EvidenceAccessGrant:
        grant = self._grants.get_by_id(grant_id)
        if grant is None:
            raise NotFoundError("grant_not_found", "Grant not found.")

        document = self._session.get(IndustrialDocument, grant.document_id)
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")

        # Only the granting organisation can revoke.
        if actor.organisation_id != document.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only revoke grants you created.",
            )

        grant.revoked_at = datetime.now(UTC)
        record_audit_event(
            self._session,
            organisation_id=actor.organisation_id,
            actor_user_id=actor.id,
            action="evidence_access_grant.revoked",
            entity_type="evidence_access_grant",
            entity_id=grant_id,
            metadata={"document_id": str(grant.document_id)},
        )
        self._session.commit()
        self._session.refresh(grant)
        return grant

    # -- access check --

    def has_access(self, user_organisation_id: UUID, document_id: UUID) -> bool:
        """Check if an organisation has active access to a document via a grant."""
        grants = self._grants.list_active_for_document(document_id)
        return any(g.grantee_organisation_id == user_organisation_id for g in grants)
