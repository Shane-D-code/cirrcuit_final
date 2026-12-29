"""Phase 2: Organisation verification service.

Handles organisation verification workflows:
DRAFT -> SUBMITTED -> UNDER_REVIEW -> VERIFIED / REJECTED -> SUSPENDED

Verification must be performed by authorised platform operators.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.models.organisation import Organisation
from app.models.user import User, UserRole
from app.repositories.organisation_repository import OrganisationRepository
from app.repositories.user_repository import UserRepository
from app.schemas.governance import (
    OrganisationVerificationRead,
    OrganisationVerificationReview,
    OrganisationVerificationSubmit,
)
from app.services.audit_service import record_audit_event

VERIFICATION_STATES = (
    "DRAFT",
    "SUBMITTED",
    "UNDER_REVIEW",
    "VERIFIED",
    "REJECTED",
    "SUSPENDED",
)


class VerificationService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._organisations = OrganisationRepository(session)
        self._users = UserRepository(session)

    # -- read --

    def get_verification(
        self, actor: User, organisation_id: UUID
    ) -> OrganisationVerificationRead:
        organisation = self._organisations.get_by_id(organisation_id)
        if organisation is None:
            raise NotFoundError("organisation_not_found", "Organisation not found.")
        # Tenant boundary: non-admin actors can only view their own org's verification.
        if (
            actor.role is not UserRole.ADMIN
            and actor.organisation_id != organisation_id
        ):
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only view verification for your own organisation.",
            )
        return self._to_read(organisation)

    def list_for_review(
        self, actor: User, status: str | None = "SUBMITTED"
    ) -> list[OrganisationVerificationRead]:
        # Platform operators (ADMIN) can review verification across organisations.
        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only platform operators can list verification for review.",
            )
        orgs = self._organisations.list_all()
        result = []
        for org in orgs:
            if status is None or org.verification_status == status:
                result.append(self._to_read(org))
        return result

    # -- submit --

    def submit_for_verification(
        self,
        actor: User,
        organisation_id: UUID,
        payload: OrganisationVerificationSubmit,
    ) -> OrganisationVerificationRead:
        organisation = self._organisations.get_by_id(organisation_id)
        if organisation is None:
            raise NotFoundError("organisation_not_found", "Organisation not found.")

        # Tenant boundary: only members can submit their org for verification.
        if actor.organisation_id != organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only submit your own organisation for verification.",
            )

        if organisation.verification_status not in ("DRAFT", "REJECTED"):
            raise ConflictError(
                "verification_invalid_state",
                f"Cannot submit from state '{organisation.verification_status}'.",
            )

        history = list(organisation.verification_history or [])
        history.append(
            {
                "action": "submitted",
                "actor_user_id": str(actor.id),
                "actor_email": actor.email,
                "from": organisation.verification_status,
                "to": "SUBMITTED",
                "at": datetime.now(UTC).isoformat(),
            }
        )

        organisation.legal_name = payload.legal_name
        organisation.registration_number = payload.registration_number
        organisation.organisation_type = payload.organisation_type
        organisation.registered_address = payload.registered_address
        organisation.contact_email = (
            str(payload.contact_email) if payload.contact_email else None
        )
        organisation.contact_phone = payload.contact_phone
        organisation.verification_documents = payload.verification_documents
        organisation.verification_status = "SUBMITTED"
        organisation.submitted_by_user_id = actor.id
        organisation.reviewer_user_id = None
        organisation.reviewed_at = None
        organisation.rejection_reason = None
        organisation.verification_history = history

        record_audit_event(
            self._session,
            organisation_id=organisation_id,
            actor_user_id=actor.id,
            action="organisation.verification_submitted",
            entity_type="organisation",
            entity_id=organisation_id,
            metadata={"from": "DRAFT", "to": "SUBMITTED"},
        )
        self._session.commit()
        self._session.refresh(organisation)
        return self._to_read(organisation)

    # -- review (approve/reject) --

    def review_verification(
        self,
        actor: User,
        organisation_id: UUID,
        payload: OrganisationVerificationReview,
    ) -> OrganisationVerificationRead:
        # Only platform operators (ADMIN) can review.
        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only platform operators can review organisation verification.",
            )

        organisation = self._organisations.get_by_id(organisation_id)
        if organisation is None:
            raise NotFoundError("organisation_not_found", "Organisation not found.")

        if organisation.verification_status != "UNDER_REVIEW":
            raise ConflictError(
                "verification_not_under_review",
                f"Organisation is not under review (current state: {organisation.verification_status}).",
            )

        new_status = payload.verification_status
        if new_status not in ("VERIFIED", "REJECTED", "SUSPENDED"):
            raise ValidationError(
                "invalid_verification_status",
                "Review must result in VERIFIED, REJECTED or SUSPENDED.",
            )

        history = list(organisation.verification_history or [])
        history.append(
            {
                "action": "reviewed",
                "actor_user_id": str(actor.id),
                "actor_email": actor.email,
                "from": organisation.verification_status,
                "to": new_status,
                "at": datetime.now(UTC).isoformat(),
                "rejection_reason": payload.rejection_reason,
            }
        )

        organisation.reviewer_user_id = actor.id
        organisation.reviewed_at = datetime.now(UTC)
        organisation.verification_status = new_status
        organisation.rejection_reason = (
            payload.rejection_reason if new_status == "REJECTED" else None
        )
        organisation.verification_history = history

        record_audit_event(
            self._session,
            organisation_id=organisation_id,
            actor_user_id=actor.id,
            action=f"organisation.verification_{new_status.lower()}",
            entity_type="organisation",
            entity_id=organisation_id,
            metadata={
                "from": "UNDER_REVIEW",
                "to": new_status,
                "rejection_reason": payload.rejection_reason,
            },
        )
        self._session.commit()
        self._session.refresh(organisation)
        return self._to_read(organisation)

    # -- start review (set to UNDER_REVIEW) --

    def start_review(
        self, actor: User, organisation_id: UUID
    ) -> OrganisationVerificationRead:
        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only platform operators can start verification reviews.",
            )

        organisation = self._organisations.get_by_id(organisation_id)
        if organisation is None:
            raise NotFoundError("organisation_not_found", "Organisation not found.")

        if organisation.verification_status != "SUBMITTED":
            raise ConflictError(
                "verification_not_submitted",
                f"Organisation is not submitted for review (current state: {organisation.verification_status}).",
            )

        history = list(organisation.verification_history or [])
        history.append(
            {
                "action": "started_review",
                "actor_user_id": str(actor.id),
                "actor_email": actor.email,
                "from": organisation.verification_status,
                "to": "UNDER_REVIEW",
                "at": datetime.now(UTC).isoformat(),
            }
        )

        organisation.verification_status = "UNDER_REVIEW"
        organisation.verification_history = history

        record_audit_event(
            self._session,
            organisation_id=organisation_id,
            actor_user_id=actor.id,
            action="organisation.verification_review_started",
            entity_type="organisation",
            entity_id=organisation_id,
            metadata={"from": "SUBMITTED", "to": "UNDER_REVIEW"},
        )
        self._session.commit()
        self._session.refresh(organisation)
        return self._to_read(organisation)

    # -- helpers --

    def _to_read(self, organisation: Organisation) -> OrganisationVerificationRead:
        return OrganisationVerificationRead(
            id=organisation.id,
            legal_name=organisation.legal_name,
            registration_number=organisation.registration_number,
            organisation_type=organisation.organisation_type,
            registered_address=organisation.registered_address,
            contact_email=organisation.contact_email,
            contact_phone=organisation.contact_phone,
            verification_status=organisation.verification_status,
            verification_documents=organisation.verification_documents,
            submitted_by_user_id=organisation.submitted_by_user_id,
            reviewer_user_id=organisation.reviewer_user_id,
            reviewed_at=organisation.reviewed_at,
            rejection_reason=organisation.rejection_reason,
            verification_history=organisation.verification_history,
            created_at=organisation.created_at,
            updated_at=organisation.updated_at,
        )
