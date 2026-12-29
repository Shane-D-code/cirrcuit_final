"""Phase 2: Facility permit service.

Handles permit registration, review, expiry checks and renewal reminders.
Permit requirements are configurable by material, activity and applicable
regulation via requirement_metadata; no legal assumptions are hardcoded.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import TypeAlias
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import (
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.models.permit import Permit, PermitReviewStatus
from app.models.user import User, UserRole
from app.modules.knowledge_graph.repositories.facility_repository import (
    FacilityRepository,
)
from app.repositories.organisation_repository import OrganisationRepository
from app.repositories.permit_repository import PermitRepository
from app.schemas.governance import PermitCreate, PermitReview, PermitUpdate
from app.services.audit_service import record_audit_event

PermitReviewStatusFilter: TypeAlias = str


class PermitService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._permits = PermitRepository(session)
        self._facilities = FacilityRepository(session)
        self._organisations = OrganisationRepository(session)

    # -- read --

    def list_for_organisation(self, actor: User, organisation_id: UUID) -> list[Permit]:
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != organisation_id
        ):
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only view permits for your own organisation.",
            )
        return self._permits.list_for_organisation(organisation_id)

    def get(self, actor: User, permit_id: UUID) -> Permit:
        permit = self._permits.get_by_id(permit_id)
        if permit is None:
            raise NotFoundError("permit_not_found", "Permit not found.")
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != permit.organisation_id
        ):
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only view permits for your own organisation.",
            )
        return permit

    def list_expiring(self, actor: User, days: int = 30) -> list[Permit]:
        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only platform operators can list expiring permits.",
            )
        before = date.today() + timedelta(days=days)
        return self._permits.list_expiring_before(before)

    def list_expired(self, actor: User) -> list[Permit]:
        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only platform operators can list expired permits.",
            )
        return self._permits.list_expired()

    # -- create --

    def create_permit(self, actor: User, payload: PermitCreate) -> Permit:
        facility = self._facilities.get_by_id(payload.facility_id)
        if facility is None:
            raise NotFoundError("facility_not_found", "Facility not found.")

        if actor.organisation_id != facility.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only create permits for facilities in your own organisation.",
            )

        if payload.expiry_date <= payload.issue_date:
            raise ValidationError(
                "invalid_permit_dates",
                "Expiry date must be after issue date.",
            )

        permit = Permit(
            facility_id=payload.facility_id,
            organisation_id=facility.organisation_id,
            permit_type=payload.permit_type,
            permit_reference=payload.permit_reference,
            issuing_authority=payload.issuing_authority,
            issue_date=payload.issue_date,
            expiry_date=payload.expiry_date,
            supporting_document_id=payload.supporting_document_id,
            review_status=payload.review_status,
            requirement_metadata=payload.requirement_metadata,
        )
        self._permits.add(permit)
        record_audit_event(
            self._session,
            organisation_id=facility.organisation_id,
            actor_user_id=actor.id,
            action="permit.created",
            entity_type="permit",
            entity_id=permit.id,
            metadata={
                "facility_id": str(payload.facility_id),
                "permit_type": payload.permit_type.value,
                "permit_reference": payload.permit_reference,
                "expiry_date": payload.expiry_date.isoformat(),
            },
        )
        self._session.commit()
        self._session.refresh(permit)
        return permit

    # -- update --

    def update_permit(
        self, actor: User, permit_id: UUID, payload: PermitUpdate
    ) -> Permit:
        permit = self.get(actor, permit_id)

        changes: dict[str, object] = {}
        if payload.permit_type is not None:
            permit.permit_type = payload.permit_type
            changes["permit_type"] = payload.permit_type.value
        if payload.permit_reference is not None:
            permit.permit_reference = payload.permit_reference
            changes["permit_reference"] = payload.permit_reference
        if payload.issuing_authority is not None:
            permit.issuing_authority = payload.issuing_authority
            changes["issuing_authority"] = payload.issuing_authority
        if payload.issue_date is not None:
            permit.issue_date = payload.issue_date
            changes["issue_date"] = payload.issue_date.isoformat()
        if payload.expiry_date is not None:
            permit.expiry_date = payload.expiry_date
            changes["expiry_date"] = payload.expiry_date.isoformat()
        if payload.supporting_document_id is not None:
            permit.supporting_document_id = payload.supporting_document_id
            changes["supporting_document_id"] = str(payload.supporting_document_id)
        if payload.review_status is not None:
            permit.review_status = payload.review_status
            changes["review_status"] = payload.review_status.value
        if payload.requirement_metadata is not None:
            permit.requirement_metadata = payload.requirement_metadata
            changes["requirement_metadata"] = "updated"

        if not changes:
            return permit

        if permit.expiry_date <= permit.issue_date:
            raise ValidationError(
                "invalid_permit_dates",
                "Expiry date must be after issue date.",
            )

        record_audit_event(
            self._session,
            organisation_id=permit.organisation_id,
            actor_user_id=actor.id,
            action="permit.updated",
            entity_type="permit",
            entity_id=permit_id,
            metadata=changes,
        )
        self._session.commit()
        self._session.refresh(permit)
        return permit

    # -- review --

    def review_permit(
        self, actor: User, permit_id: UUID, payload: PermitReview
    ) -> Permit:
        permit = self.get(actor, permit_id)

        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only platform operators can review permits.",
            )

        new_status = payload.review_status
        if new_status not in (PermitReviewStatus.APPROVED, PermitReviewStatus.REJECTED):
            raise ValidationError(
                "invalid_permit_review_status",
                "Permit review must result in APPROVED or REJECTED.",
            )

        permit.review_status = new_status
        record_audit_event(
            self._session,
            organisation_id=permit.organisation_id,
            actor_user_id=actor.id,
            action=f"permit.reviewed_{new_status.value.lower()}",
            entity_type="permit",
            entity_id=permit_id,
            metadata={"rejection_reason": payload.rejection_reason},
        )
        self._session.commit()
        self._session.refresh(permit)
        return permit

    # -- expiry check --

    def check_permit_validity(self, facility_id: UUID) -> list[Permit]:
        """Return permits for a facility that are expired or expiring soon."""
        permits = self._permits.list_for_facility(facility_id)
        today = date.today()
        soon = today + timedelta(days=30)
        return [
            p
            for p in permits
            if p.review_status == PermitReviewStatus.APPROVED
            and (p.expiry_date < today or p.expiry_date <= soon)
        ]
