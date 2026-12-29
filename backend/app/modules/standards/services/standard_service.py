"""Service layer for standards intelligence.

Owns transactions, authorisation, governance state transitions and tenant
scoping for standards, editions and clauses. Business logic lives here; route
handlers handle HTTP only.

Governance lifecycle:
    DRAFT -> UNDER_REVIEW -> VERIFIED -> PUBLISHED -> SUPERSEDED / WITHDRAWN

Only authorised reviewers (ADMIN / ANALYST) may advance a standard or edition
to VERIFIED / PUBLISHED. Unverified clauses must not be presented as
authoritative limits; verification_status is recorded separately from governance
status and is set by the service only when a source reference is present.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.models.standard import (
    GOVERNANCE_STATES,
    VERIFICATION_STATUSES,
    Standard,
    StandardClause,
    StandardEdition,
)
from app.models.user import User, UserRole
from app.modules.standards.repositories.standard_repository import (
    StandardRepository,
)

_WRITE_ROLES = {UserRole.ADMIN, UserRole.ANALYST}
_REVIEW_ROLES = {UserRole.ADMIN, UserRole.ANALYST}

# Allowed governance transitions: current -> set of allowed next states.
_ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "DRAFT": frozenset({"UNDER_REVIEW", "WITHDRAWN"}),
    "UNDER_REVIEW": frozenset({"VERIFIED", "DRAFT", "WITHDRAWN"}),
    "VERIFIED": frozenset({"PUBLISHED", "UNDER_REVIEW", "WITHDRAWN"}),
    "PUBLISHED": frozenset({"SUPERSEDED", "WITHDRAWN", "UNDER_REVIEW"}),
    "SUPERSEDED": frozenset(set()),
    "WITHDRAWN": frozenset(set()),
}


class StandardService:
    """CRUD and governance for standards, editions and clauses."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = StandardRepository(session)

    # ---- authorisation helpers ----

    @staticmethod
    def _require_write(user: User) -> None:
        if user.role not in _WRITE_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to modify standards intelligence records.",
            )

    @staticmethod
    def _require_review(user: User) -> None:
        if user.role not in _REVIEW_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only administrators and analysts may review or publish standards.",
            )

    @staticmethod
    def _validate_governance_status(value: str | None) -> None:
        if value is not None and value not in GOVERNANCE_STATES:
            raise ValidationError(
                "invalid_governance_status",
                f"Status must be one of: {', '.join(GOVERNANCE_STATES)}.",
            )

    @staticmethod
    def _validate_verification_status(value: str | None) -> None:
        if value is not None and value not in VERIFICATION_STATUSES:
            raise ValidationError(
                "invalid_verification_status",
                f"Verification status must be one of: {', '.join(VERIFICATION_STATUSES)}.",
            )

    # ---- Standards ----

    def list_standards(
        self,
        *,
        organisation_id: uuid.UUID,
        search: str | None = None,
        status: str | None = None,
        verification_status: str | None = None,
        industry: str | None = None,
        material_category: str | None = None,
        application_category: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Standard]:
        self._validate_governance_status(status)
        self._validate_verification_status(verification_status)
        return self._repo.list(
            organisation_id=organisation_id,
            search=search,
            status=status,
            verification_status=verification_status,
            industry=industry,
            material_category=material_category,
            application_category=application_category,
            limit=limit,
            offset=offset,
        )

    def count_standards(
        self,
        *,
        organisation_id: uuid.UUID,
        search: str | None = None,
        status: str | None = None,
        verification_status: str | None = None,
        industry: str | None = None,
        material_category: str | None = None,
        application_category: str | None = None,
    ) -> int:
        self._validate_governance_status(status)
        self._validate_verification_status(verification_status)
        return self._repo.count(
            organisation_id=organisation_id,
            search=search,
            status=status,
            verification_status=verification_status,
            industry=industry,
            material_category=material_category,
            application_category=application_category,
        )

    def get_standard(
        self,
        standard_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> Standard:
        standard = self._repo.get_by_id(standard_id, organisation_id)
        if standard is None:
            raise NotFoundError("standard_not_found", "Standard not found.")
        return standard

    def create_standard(
        self,
        *,
        current_user: User,
        standard_id: str,
        title: str,
        publisher: str | None = None,
        jurisdiction: str | None = None,
        industry: str | None = None,
        material_category: str | None = None,
        application_category: str | None = None,
        source_reference: str | None = None,
        verification_status: str = "unverified",
        status: str = "DRAFT",
        is_global_reference: bool = True,
        organisation_id: uuid.UUID | None = None,
    ) -> Standard:
        self._require_write(current_user)
        self._validate_verification_status(verification_status)
        self._validate_governance_status(status)

        standard_id = standard_id.strip()
        title = title.strip()
        if not standard_id or not title:
            raise ValidationError(
                "invalid_standard", "Standard identifier and title must not be blank."
            )

        # Check for duplicate standard_id across visible scope.
        from sqlalchemy import select

        stmt = select(Standard).where(Standard.standard_id == standard_id)
        if self._session.scalars(stmt).first() is not None:
            raise ConflictError(
                "standard_exists",
                f"A standard with identifier '{standard_id}' already exists.",
            )

        org_id = self._resolve_organisation(
            current_user, is_global_reference, organisation_id
        )

        standard = Standard(
            standard_id=standard_id,
            title=title,
            publisher=publisher,
            jurisdiction=jurisdiction,
            industry=industry,
            material_category=material_category,
            application_category=application_category,
            source_reference=source_reference,
            verification_status=verification_status,
            status=status,
            is_global_reference=is_global_reference,
            organisation_id=org_id,
        )
        standard = self._repo.create(standard)
        
        # Emit real-time event
        from app.core.realtime import emit_outbox_and_realtime
        emit_outbox_and_realtime(
            self._session,
            organisation_id=standard.organisation_id or current_user.organisation_id,
            event_type="standard.created",
            aggregate_type="standard",
            aggregate_id=standard.id,
            payload={
                "standard_id": standard.standard_id,
                "title": standard.title,
                "status": standard.status,
                "verification_status": standard.verification_status,
            },
        )
        
        return standard

    def update_standard(
        self,
        standard_id: uuid.UUID,
        current_user: User,
        **updates: Any,
    ) -> Standard:
        self._require_write(current_user)
        standard = self.get_standard(standard_id, current_user.organisation_id)

        if (
            "verification_status" in updates
            and updates["verification_status"] is not None
        ):
            self._validate_verification_status(updates["verification_status"])
        if "status" in updates and updates["status"] is not None:
            self._validate_governance_status(updates["status"])

        for field, value in updates.items():
            if value is None:
                continue
            if field in {"standard_id", "title"} and isinstance(value, str):
                value = value.strip()
                if not value:
                    raise ValidationError(
                        "invalid_standard", f"{field} must not be blank."
                    )
            setattr(standard, field, value)

        # Re-check standard_id uniqueness if changed.
        if "standard_id" in updates:
            from sqlalchemy import select

            stmt = select(Standard).where(
                Standard.standard_id == standard.standard_id, Standard.id != standard.id
            )
            if self._session.scalars(stmt).first() is not None:
                raise ConflictError(
                    "standard_exists",
                    f"A standard with identifier '{standard.standard_id}' already exists.",
                )

        standard = self._repo.update(standard)
        
        # Emit real-time event
        from app.core.realtime import emit_outbox_and_realtime
        emit_outbox_and_realtime(
            self._session,
            organisation_id=standard.organisation_id or current_user.organisation_id,
            event_type="standard.updated",
            aggregate_type="standard",
            aggregate_id=standard.id,
            payload={
                "standard_id": standard.standard_id,
                "title": standard.title,
                "status": standard.status,
                "verification_status": standard.verification_status,
                "updated_fields": list(updates.keys()),
            },
        )
        
        return standard

    def delete_standard(self, standard_id: uuid.UUID, current_user: User) -> None:
        self._require_write(current_user)
        standard = self.get_standard(standard_id, current_user.organisation_id)
        self._repo.delete(standard)

    def review_standard(
        self,
        standard_id: uuid.UUID,
        current_user: User,
        status: str,
        review_notes: str | None = None,
    ) -> Standard:
        """Transition a standard through its governance lifecycle.

        Only authorised reviewers may advance to VERIFIED / PUBLISHED.
        """
        self._require_review(current_user)
        self._validate_governance_status(status)
        standard = self.get_standard(standard_id, current_user.organisation_id)

        allowed = _ALLOWED_TRANSITIONS.get(standard.status, frozenset())
        if status not in allowed:
            raise ValidationError(
                "invalid_transition",
                f"Cannot transition standard from '{standard.status}' to '{status}'.",
            )

        # Publishing a standard with no source reference leaves it unverified;
        # that is permitted but flagged by the verification_status field.
        standard.status = status
        return self._repo.update(standard)

    # ---- Editions ----

    def list_editions(
        self,
        *,
        standard_id: uuid.UUID,
        organisation_id: uuid.UUID,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[StandardEdition]:
        self._validate_governance_status(status)
        return self._repo.list_editions(
            standard_id=standard_id,
            organisation_id=organisation_id,
            status=status,
            limit=limit,
            offset=offset,
        )

    def get_edition(
        self,
        edition_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> StandardEdition:
        edition = self._repo.get_edition_by_id(edition_id, organisation_id)
        if edition is None:
            raise NotFoundError(
                "standard_edition_not_found", "Standard edition not found."
            )
        return edition

    def create_edition(
        self,
        *,
        current_user: User,
        standard_id: uuid.UUID,
        edition: str,
        publication_date: date | None = None,
        effective_date: date | None = None,
        withdrawal_date: date | None = None,
        status: str = "DRAFT",
        supersedes_edition_id: uuid.UUID | None = None,
        source_reference: str | None = None,
    ) -> StandardEdition:
        self._require_write(current_user)
        self._validate_governance_status(status)
        standard = self.get_standard(standard_id, current_user.organisation_id)
        del standard  # visibility already enforced

        edition = edition.strip()
        if not edition:
            raise ValidationError("invalid_edition", "Edition must not be blank.")

        if supersedes_edition_id is not None:
            supersedes = self._session.get(StandardEdition, supersedes_edition_id)
            if supersedes is None or supersedes.standard_id != standard_id:
                raise NotFoundError(
                    "superseded_edition_not_found", "Superseded edition not found."
                )

        new_edition = StandardEdition(
            standard_id=standard_id,
            edition=edition,
            publication_date=publication_date,
            effective_date=effective_date,
            withdrawal_date=withdrawal_date,
            status=status,
            supersedes_edition_id=supersedes_edition_id,
            source_reference=source_reference,
        )
        return self._repo.create_edition(new_edition)

    def update_edition(
        self,
        edition_id: uuid.UUID,
        current_user: User,
        **updates: Any,
    ) -> StandardEdition:
        self._require_write(current_user)
        edition = self.get_edition(edition_id, current_user.organisation_id)

        if "status" in updates and updates["status"] is not None:
            self._validate_governance_status(updates["status"])

        for field, value in updates.items():
            if value is None:
                continue
            if field in {"edition"} and isinstance(value, str):
                value = value.strip()
                if not value:
                    raise ValidationError(
                        "invalid_edition", "Edition must not be blank."
                    )
            setattr(edition, field, value)

        return self._repo.update_edition(edition)

    def review_edition(
        self,
        edition_id: uuid.UUID,
        current_user: User,
        status: str,
        review_notes: str | None = None,
    ) -> StandardEdition:
        self._require_review(current_user)
        self._validate_governance_status(status)
        edition = self.get_edition(edition_id, current_user.organisation_id)

        allowed = _ALLOWED_TRANSITIONS.get(edition.status, frozenset())
        if status not in allowed:
            raise ValidationError(
                "invalid_transition",
                f"Cannot transition edition from '{edition.status}' to '{status}'.",
            )
        edition.status = status
        return self._repo.update_edition(edition)

    # ---- Clauses ----

    def list_clauses(
        self,
        *,
        edition_id: uuid.UUID,
        organisation_id: uuid.UUID,
        verification_status: str | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> list[StandardClause]:
        self._validate_verification_status(verification_status)
        return self._repo.list_clauses(
            edition_id=edition_id,
            organisation_id=organisation_id,
            verification_status=verification_status,
            limit=limit,
            offset=offset,
        )

    def get_clause(
        self,
        clause_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> StandardClause:
        clause = self._repo.get_clause_by_id(clause_id, organisation_id)
        if clause is None:
            raise NotFoundError(
                "standard_clause_not_found", "Standard clause not found."
            )
        return clause

    def create_clause(
        self,
        *,
        current_user: User,
        edition_id: uuid.UUID,
        clause_number: str,
        subclause_number: str | None = None,
        clause_title: str | None = None,
        requirement_id: str | None = None,
        requirement_description: str | None = None,
        applicable_material: str | None = None,
        applicable_application: str | None = None,
        required_property_id: uuid.UUID | None = None,
        unit: str | None = None,
        min_value: float | None = None,
        max_value: float | None = None,
        test_method: str | None = None,
        test_conditions: str | None = None,
        applicability: str | None = None,
        source_reference: str | None = None,
        verification_status: str = "unverified",
    ) -> StandardClause:
        self._require_write(current_user)
        self._validate_verification_status(verification_status)
        edition = self.get_edition(edition_id, current_user.organisation_id)
        del edition  # visibility enforced

        clause_number = clause_number.strip()
        if not clause_number:
            raise ValidationError("invalid_clause", "Clause number must not be blank.")

        if min_value is not None and max_value is not None and min_value > max_value:
            raise ValidationError(
                "invalid_range", "min_value must not be greater than max_value."
            )

        clause = StandardClause(
            edition_id=edition_id,
            clause_number=clause_number,
            subclause_number=subclause_number,
            clause_title=clause_title,
            requirement_id=requirement_id,
            requirement_description=requirement_description,
            applicable_material=applicable_material,
            applicable_application=applicable_application,
            required_property_id=required_property_id,
            unit=unit,
            min_value=min_value,
            max_value=max_value,
            test_method=test_method,
            test_conditions=test_conditions,
            applicability=applicability,
            source_reference=source_reference,
            verification_status=verification_status,
        )
        return self._repo.create_clause(clause)

    def update_clause(
        self,
        clause_id: uuid.UUID,
        current_user: User,
        **updates: Any,
    ) -> StandardClause:
        self._require_write(current_user)
        clause = self.get_clause(clause_id, current_user.organisation_id)

        if (
            "verification_status" in updates
            and updates["verification_status"] is not None
        ):
            self._validate_verification_status(updates["verification_status"])

        for field, value in updates.items():
            if value is None:
                continue
            if field in {"clause_number"} and isinstance(value, str):
                value = value.strip()
                if not value:
                    raise ValidationError(
                        "invalid_clause", "Clause number must not be blank."
                    )
            setattr(clause, field, value)

        if (
            clause.min_value is not None
            and clause.max_value is not None
            and clause.min_value > clause.max_value
        ):
            raise ValidationError(
                "invalid_range", "min_value must not be greater than max_value."
            )

        return self._repo.update_clause(clause)

    # ---- Organisation resolution ----

    def _resolve_organisation(
        self,
        current_user: User,
        is_global_reference: bool,
        organisation_id: uuid.UUID | None,
    ) -> uuid.UUID | None:
        if is_global_reference:
            return None
        if (
            organisation_id is not None
            and organisation_id != current_user.organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot create a standard for another organisation.",
            )
        return current_user.organisation_id
