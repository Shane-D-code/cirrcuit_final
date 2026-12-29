"""Service layer for the policy source registry.

Owns transactions, authorisation, tenant scoping and audit events for
regulatory authorities, sources and policy documents.  Business logic lives
here; route handlers handle HTTP only.

Design principles:
- The organisation is always derived from ``current_user.organisation_id``,
  never from client input.
- Global reference records (organisation_id is NULL) are visible to every
  organisation.
- AI-extracted content is never authoritative until a reviewer approves it.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.user import User, UserRole
from app.modules.policy.models.policy_amendment import PolicyAmendment
from app.modules.policy.models.policy_document import PolicyDocument
from app.modules.policy.models.policy_document_version import PolicyDocumentVersion
from app.modules.policy.models.regulatory_authority import RegulatoryAuthority
from app.modules.policy.models.regulatory_source import RegulatorySource
from app.modules.policy.repositories import (
    PolicyDocumentRepository,
    RegulatoryAuthorityRepository,
    RegulatorySourceRepository,
)
from app.services.audit_service import record_audit_event

_WRITE_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR})
_REVIEW_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST})


class PolicyDocumentService:
    """CRUD and governance for authorities, sources and policy documents."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._authorities = RegulatoryAuthorityRepository(session)
        self._sources = RegulatorySourceRepository(session)
        self._documents = PolicyDocumentRepository(session)

    # ---- authorisation helpers ----

    @staticmethod
    def _require_write(user: User) -> None:
        if user.role not in _WRITE_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to modify policy registry records.",
            )

    @staticmethod
    def _require_review(user: User) -> None:
        if user.role not in _REVIEW_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only administrators and analysts may review or publish policy records.",
            )

    # ---- Regulatory authorities ----

    def list_authorities(
        self,
        *,
        organisation_id: uuid.UUID,
        search: str | None = None,
        jurisdiction: str | None = None,
        verification_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[RegulatoryAuthority]:
        return self._authorities.list(
            organisation_id=organisation_id,
            search=search,
            jurisdiction=jurisdiction,
            verification_status=verification_status,
            limit=limit,
            offset=offset,
        )

    def count_authorities(
        self,
        *,
        organisation_id: uuid.UUID,
        search: str | None = None,
        jurisdiction: str | None = None,
        verification_status: str | None = None,
    ) -> int:
        return self._authorities.count(
            organisation_id=organisation_id,
            search=search,
            jurisdiction=jurisdiction,
            verification_status=verification_status,
        )

    def get_authority(
        self,
        *,
        organisation_id: uuid.UUID,
        authority_id: uuid.UUID,
    ) -> RegulatoryAuthority | None:
        return self._authorities.get_by_id(
            authority_id=authority_id, organisation_id=organisation_id
        )

    def create_authority(
        self,
        *,
        current_user: User,
        name: str,
        jurisdiction: str | None = None,
        authority_type: str | None = None,
        source_tier: str | None = None,
        verification_status: str = "unverified",
        contact_metadata: dict[str, Any] | None = None,
        organisation_id: uuid.UUID | None = None,
    ) -> RegulatoryAuthority:
        self._require_write(current_user)
        org_id = (
            current_user.organisation_id if organisation_id is None else organisation_id
        )
        authority = RegulatoryAuthority(
            organisation_id=org_id,
            name=name.strip(),
            jurisdiction=jurisdiction,
            authority_type=authority_type,
            source_tier=source_tier,
            verification_status=verification_status,
            contact_metadata=contact_metadata or {},
        )
        self._authorities.add(authority)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.authority_created",
            entity_type="regulatory_authority",
            entity_id=authority.id,
            metadata={"name": authority.name},
        )
        self._session.commit()
        self._session.refresh(authority)
        
        # Emit real-time event
        from app.core.realtime import emit_outbox_and_realtime
        emit_outbox_and_realtime(
            self._session,
            organisation_id=current_user.organisation_id,
            event_type="authority.created",
            aggregate_type="authority",
            aggregate_id=authority.id,
            payload={
                "name": authority.name,
                "jurisdiction": authority.jurisdiction,
                "authority_type": authority.authority_type,
                "verification_status": authority.verification_status,
            },
        )
        
        return authority

    # ---- Regulatory sources ----

    def list_sources(
        self,
        *,
        organisation_id: uuid.UUID,
        authority_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[RegulatorySource]:
        return self._sources.list(
            organisation_id=organisation_id,
            authority_id=authority_id,
            limit=limit,
            offset=offset,
        )

    def get_source(
        self,
        *,
        organisation_id: uuid.UUID,
        source_id: uuid.UUID,
    ) -> RegulatorySource | None:
        return self._sources.get_by_id(
            source_id=source_id, organisation_id=organisation_id
        )

    def create_source(
        self,
        *,
        current_user: User,
        authority_id: uuid.UUID,
        name: str,
        url: str,
        access_terms: str | None = None,
        rate_limit_guidance: str | None = None,
        reliability_score: float | None = None,
    ) -> RegulatorySource:
        self._require_write(current_user)
        # Verify the authority is visible to the caller's organisation.
        authority = self._authorities.get_by_id(
            authority_id=authority_id, organisation_id=current_user.organisation_id
        )
        if authority is None:
            raise NotFoundError(
                "authority_not_found", "Regulatory authority not found."
            )
        source = RegulatorySource(
            authority_id=authority_id,
            name=name.strip(),
            url=url.strip(),
            access_terms=access_terms,
            rate_limit_guidance=rate_limit_guidance,
            reliability_score=reliability_score,
        )
        self._sources.add(source)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.source_created",
            entity_type="regulatory_source",
            entity_id=source.id,
            metadata={"authority_id": str(authority_id), "name": source.name},
        )
        self._session.commit()
        self._session.refresh(source)
        
        # Emit real-time event
        from app.core.realtime import emit_outbox_and_realtime
        emit_outbox_and_realtime(
            self._session,
            organisation_id=current_user.organisation_id,
            event_type="source.created",
            aggregate_type="source",
            aggregate_id=source.id,
            payload={
                "authority_id": str(authority_id),
                "name": source.name,
                "url": source.url,
            },
        )
        
        return source

    def update_authority(
        self,
        *,
        current_user: User,
        authority_id: uuid.UUID,
        updates: dict[str, Any],
    ) -> RegulatoryAuthority:
        self._require_write(current_user)
        authority = self._authorities.get_by_id(
            authority_id=authority_id, organisation_id=current_user.organisation_id
        )
        if authority is None:
            raise NotFoundError(
                "authority_not_found", "Regulatory authority not found."
            )
        changed_fields: list[str] = []
        for field, value in updates.items():
            if hasattr(authority, field) and getattr(authority, field) != value:
                setattr(authority, field, value)
                changed_fields.append(field)
        if changed_fields:
            record_audit_event(
                self._session,
                organisation_id=current_user.organisation_id,
                actor_user_id=current_user.id,
                action="policy.authority_metadata_updated",
                entity_type="regulatory_authority",
                entity_id=authority.id,
                metadata={"changed_fields": changed_fields},
            )
            self._session.commit()
            self._session.refresh(authority)
        return authority

    def update_source(
        self,
        *,
        current_user: User,
        source_id: uuid.UUID,
        updates: dict[str, Any],
    ) -> RegulatorySource:
        self._require_write(current_user)
        source = self._sources.get_by_id(
            source_id=source_id, organisation_id=current_user.organisation_id
        )
        if source is None:
            raise NotFoundError("source_not_found", "Regulatory source not found.")
        changed_fields: list[str] = []
        for field, value in updates.items():
            if hasattr(source, field) and getattr(source, field) != value:
                setattr(source, field, value)
                changed_fields.append(field)
        if changed_fields:
            record_audit_event(
                self._session,
                organisation_id=current_user.organisation_id,
                actor_user_id=current_user.id,
                action="policy.source_metadata_updated",
                entity_type="regulatory_source",
                entity_id=source.id,
                metadata={"changed_fields": changed_fields},
            )
            self._session.commit()
            self._session.refresh(source)
        return source

    # ---- Policy documents ----

    def list_documents(
        self,
        *,
        organisation_id: uuid.UUID,
        search: str | None = None,
        document_type: str | None = None,
        jurisdiction: str | None = None,
        verification_status: str | None = None,
        review_status: str | None = None,
        issuing_authority_id: uuid.UUID | None = None,
        effective_from: date | None = None,
        effective_to: date | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyDocument]:
        return self._documents.list(
            organisation_id=organisation_id,
            search=search,
            document_type=document_type,
            jurisdiction=jurisdiction,
            verification_status=verification_status,
            review_status=review_status,
            issuing_authority_id=issuing_authority_id,
            effective_from=effective_from,
            effective_to=effective_to,
            limit=limit,
            offset=offset,
        )

    def count_documents(
        self,
        *,
        organisation_id: uuid.UUID,
        search: str | None = None,
        document_type: str | None = None,
        jurisdiction: str | None = None,
        verification_status: str | None = None,
        review_status: str | None = None,
        issuing_authority_id: uuid.UUID | None = None,
        effective_from: date | None = None,
        effective_to: date | None = None,
    ) -> int:
        return self._documents.count(
            organisation_id=organisation_id,
            search=search,
            document_type=document_type,
            jurisdiction=jurisdiction,
            verification_status=verification_status,
            review_status=review_status,
            issuing_authority_id=issuing_authority_id,
            effective_from=effective_from,
            effective_to=effective_to,
        )

    def get_document(
        self,
        *,
        organisation_id: uuid.UUID,
        document_id: uuid.UUID,
    ) -> PolicyDocument | None:
        return self._documents.get_by_id(
            document_id=document_id, organisation_id=organisation_id
        )

    def get_document_by_document_id(
        self,
        *,
        organisation_id: uuid.UUID,
        document_id: str,
    ) -> PolicyDocument | None:
        return self._documents.get_by_document_id(
            document_id=document_id, organisation_id=organisation_id
        )

    def create_document(
        self,
        *,
        current_user: User,
        document_id: str,
        title: str,
        issuing_authority_id: uuid.UUID | None = None,
        document_type: str,
        jurisdiction: str | None = None,
        publication_date: date | None = None,
        effective_date: date | None = None,
        source_url: str | None = None,
        sha256_checksum: str | None = None,
        storage_key: str | None = None,
        verification_status: str = "unverified",
        review_status: str = "pending",
        supersedes_document_id: uuid.UUID | None = None,
    ) -> PolicyDocument:
        self._require_write(current_user)
        # Duplicate detection scoped to the caller's organisation.
        existing = self._documents.get_by_document_id(
            document_id=document_id, organisation_id=current_user.organisation_id
        )
        if existing is not None:
            raise ConflictError(
                "duplicate_document",
                "A policy document with this identifier already exists.",
                details={"document_id": str(existing.id)},
            )
        document = PolicyDocument(
            organisation_id=current_user.organisation_id,
            document_id=document_id.strip(),
            title=title.strip(),
            issuing_authority_id=issuing_authority_id,
            document_type=document_type,
            jurisdiction=jurisdiction,
            publication_date=publication_date,
            effective_date=effective_date,
            source_url=source_url,
            sha256_checksum=sha256_checksum,
            storage_key=storage_key,
            verification_status=verification_status,
            review_status=review_status,
            supersedes_document_id=supersedes_document_id,
        )
        self._documents.add(document)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.document_created",
            entity_type="policy_document",
            entity_id=document.id,
            metadata={
                "document_id": document.document_id,
                "document_type": document.document_type,
                "sha256_checksum": document.sha256_checksum,
            },
        )
        self._session.commit()
        self._session.refresh(document)
        return document

    def update_document(
        self,
        *,
        current_user: User,
        document_id: uuid.UUID,
        updates: dict[str, Any],
    ) -> PolicyDocument:
        self._require_write(current_user)
        document = self._documents.get_by_id(
            document_id=document_id, organisation_id=current_user.organisation_id
        )
        if document is None:
            raise NotFoundError("document_not_found", "Policy document not found.")
        changed_fields: list[str] = []
        for field, value in updates.items():
            if hasattr(document, field) and getattr(document, field) != value:
                setattr(document, field, value)
                changed_fields.append(field)
        if changed_fields:
            record_audit_event(
                self._session,
                organisation_id=current_user.organisation_id,
                actor_user_id=current_user.id,
                action="policy.document_metadata_updated",
                entity_type="policy_document",
                entity_id=document.id,
                metadata={"changed_fields": changed_fields},
            )
            self._session.commit()
            self._session.refresh(document)
        return document

    def link_amendment(
        self,
        *,
        current_user: User,
        amends_document_id: uuid.UUID,
        amended_document_id: uuid.UUID,
        amendment_type: str,
        changed_clauses_summary: str | None = None,
        legal_significance: str | None = None,
    ) -> PolicyAmendment:
        self._require_review(current_user)
        # Both documents must be visible to the caller's organisation.
        amends = self._documents.get_by_id(
            document_id=amends_document_id,
            organisation_id=current_user.organisation_id,
        )
        amended = self._documents.get_by_id(
            document_id=amended_document_id,
            organisation_id=current_user.organisation_id,
        )
        if amends is None or amended is None:
            raise NotFoundError(
                "document_not_found", "One or both policy documents not found."
            )
        amendment = PolicyAmendment(
            amends_document_id=amends_document_id,
            amended_document_id=amended_document_id,
            amendment_type=amendment_type.strip(),
            changed_clauses_summary=changed_clauses_summary,
            legal_significance=legal_significance,
            reviewer_user_id=current_user.id,
        )
        self._session.add(amendment)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.amendment_linked",
            entity_type="policy_amendment",
            entity_id=amendment.id,
            metadata={
                "amends_document_id": str(amends_document_id),
                "amended_document_id": str(amended_document_id),
                "amendment_type": amendment_type,
            },
        )
        self._session.commit()
        self._session.refresh(amendment)
        return amendment

    def record_document_version(
        self,
        *,
        current_user: User,
        document_id: uuid.UUID,
        snapshot_data: dict[str, Any],
        version_number: int | None = None,
        effective_period_start: date | None = None,
        effective_period_end: date | None = None,
        change_summary: str | None = None,
    ) -> PolicyDocumentVersion:
        self._require_write(current_user)
        document = self._documents.get_by_id(
            document_id=document_id, organisation_id=current_user.organisation_id
        )
        if document is None:
            raise NotFoundError("document_not_found", "Policy document not found.")
        if version_number is None:
            # Determine the next version number.
            existing = self._session.scalars(
                select(PolicyDocumentVersion).where(
                    PolicyDocumentVersion.document_id == document_id
                )
            ).all()
            version_number = max([v.version_number for v in existing], default=0) + 1
        version = PolicyDocumentVersion(
            document_id=document_id,
            version_number=version_number,
            snapshot_data=snapshot_data,
            effective_period_start=effective_period_start,
            effective_period_end=effective_period_end,
            change_summary=change_summary,
        )
        self._session.add(version)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.document_version_recorded",
            entity_type="policy_document_version",
            entity_id=version.id,
            metadata={
                "document_id": str(document_id),
                "version_number": version_number,
            },
        )
        self._session.commit()
        self._session.refresh(version)
        return version
