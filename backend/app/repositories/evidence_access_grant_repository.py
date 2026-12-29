"""Phase 2: Evidence access grant repository."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.evidence_access_grant import EvidenceAccessGrant


class EvidenceAccessGrantRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, grant_id: UUID) -> EvidenceAccessGrant | None:
        return self._session.get(EvidenceAccessGrant, grant_id)

    def list_for_document(self, document_id: UUID) -> list[EvidenceAccessGrant]:
        return list(
            self._session.scalars(
                select(EvidenceAccessGrant).where(
                    EvidenceAccessGrant.document_id == document_id
                )
            )
        )

    def list_for_grantee_organisation(
        self, organisation_id: UUID
    ) -> list[EvidenceAccessGrant]:
        return list(
            self._session.scalars(
                select(EvidenceAccessGrant).where(
                    EvidenceAccessGrant.grantee_organisation_id == organisation_id
                )
            )
        )

    def list_active_for_document(self, document_id: UUID) -> list[EvidenceAccessGrant]:
        """Non-revoked, non-expired grants for a document."""
        now = datetime.now(UTC)
        return list(
            self._session.scalars(
                select(EvidenceAccessGrant).where(
                    EvidenceAccessGrant.document_id == document_id,
                    EvidenceAccessGrant.revoked_at.is_(None),
                    EvidenceAccessGrant.expires_at > now,
                )
            )
        )

    def add(self, grant: EvidenceAccessGrant) -> EvidenceAccessGrant:
        self._session.add(grant)
        self._session.flush()
        return grant
