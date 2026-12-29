"""Service for industrial applications and their technical requirements.

Manages the application catalogue (possible industrial uses of a material)
and the per-application technical requirements (properties, tests, conditions,
thresholds) that define what is relevant to each application.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.models.application_requirement_version import ApplicationRequirementVersion
from app.models.industrial_application import (
    ApplicationRequirement,
    IndustrialApplication,
)
from app.models.material_profile import MaterialProfile
from app.models.property_definition import PropertyDefinition
from app.models.standard import StandardClause
from app.models.user import User, UserRole

_WRITE_ROLES = {UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR}


class ApplicationService:
    """CRUD and access control for industrial applications and requirements."""

    def __init__(self, session: Session) -> None:
        self._session = session

    # ---- Application operations ----

    def create_application(
        self,
        *,
        application_code: str,
        preferred_name: str,
        description: str | None = None,
        industrial_sector: str | None = None,
        scope: str = "ORGANISATION",
        organisation_id: uuid.UUID | None = None,
        ontology_version: str = "1.0",
        is_active: bool = True,
        current_user: User,
    ) -> IndustrialApplication:
        """Create a new industrial application.

        GLOBAL applications can only be created by ADMIN users.
        ORGANISATION-scoped applications are scoped to the caller's organisation.
        """
        if scope not in {"GLOBAL", "ORGANISATION"}:
            raise ValidationError(
                "invalid_scope", "Scope must be 'GLOBAL' or 'ORGANISATION'."
            )

        if scope == "GLOBAL" and current_user.role != UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only ADMIN users can create global applications.",
            )

        if scope == "ORGANISATION":
            organisation_id = current_user.organisation_id

        existing = self._session.scalar(
            select(IndustrialApplication).where(
                IndustrialApplication.application_code == application_code.strip()
            )
        )
        if existing is not None:
            raise ValidationError(
                "application_exists",
                "An application with this code already exists.",
            )

        application = IndustrialApplication(
            application_code=application_code.strip(),
            preferred_name=preferred_name.strip(),
            description=description,
            industrial_sector=industrial_sector,
            scope=scope,
            organisation_id=organisation_id,
            ontology_version=ontology_version,
            is_active=is_active,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        self._session.add(application)
        self._session.commit()
        self._session.refresh(application)
        return application

    def get_application(
        self, application_id: uuid.UUID
    ) -> IndustrialApplication | None:
        """Get an application by ID."""
        return self._session.get(IndustrialApplication, application_id)

    def get_application_by_code(
        self, application_code: str
    ) -> IndustrialApplication | None:
        """Get an application by code."""
        return self._session.scalar(
            select(IndustrialApplication).where(
                IndustrialApplication.application_code == application_code
            )
        )

    def list_applications(
        self,
        *,
        organisation_id: uuid.UUID,
        scope: str | None = None,
        industrial_sector: str | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        limit: int = 100,
    ) -> list[IndustrialApplication]:
        """List applications visible to an organisation.

        Returns GLOBAL applications plus ORGANISATION-scoped applications
        belonging to the caller's organisation.
        """
        stmt = select(IndustrialApplication)
        stmt = stmt.where(
            (IndustrialApplication.scope == "GLOBAL")
            | (IndustrialApplication.organisation_id == organisation_id)
        )

        if scope:
            stmt = stmt.where(IndustrialApplication.scope == scope)
        if industrial_sector:
            stmt = stmt.where(
                IndustrialApplication.industrial_sector == industrial_sector
            )
        if is_active is not None:
            stmt = stmt.where(IndustrialApplication.is_active == is_active)
        if search and search.strip():
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                IndustrialApplication.preferred_name.ilike(pattern)
                | IndustrialApplication.application_code.ilike(pattern)
                | IndustrialApplication.description.ilike(pattern)
            )
        stmt = stmt.order_by(IndustrialApplication.preferred_name.asc()).limit(
            max(1, min(limit, 500))
        )
        return list(self._session.scalars(stmt).all())

    def update_application(
        self,
        application: IndustrialApplication,
        *,
        current_user: User,
        **kwargs: Any,
    ) -> IndustrialApplication:
        """Update an application. GLOBAL apps require ADMIN; org apps require org membership."""
        if application.scope == "GLOBAL" and current_user.role != UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only ADMIN users can update global applications.",
            )
        if (
            application.scope == "ORGANISATION"
            and application.organisation_id != current_user.organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot update an application from another organisation.",
            )

        for key, value in kwargs.items():
            if hasattr(application, key):
                setattr(application, key, value)
        application.updated_at = datetime.now(UTC)
        self._session.commit()
        self._session.refresh(application)
        return application

    def delete_application(
        self,
        application: IndustrialApplication,
        *,
        current_user: User,
    ) -> None:
        """Soft-delete an application by marking it inactive."""
        if application.scope == "GLOBAL" and current_user.role != UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only ADMIN users can deactivate global applications.",
            )
        if (
            application.scope == "ORGANISATION"
            and application.organisation_id != current_user.organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot deactivate an application from another organisation.",
            )
        application.is_active = False
        application.updated_at = datetime.now(UTC)
        self._session.commit()

    # ---- Requirement operations ----

    def create_requirement(
        self,
        *,
        application_id: uuid.UUID,
        requirement_code: str,
        preferred_name: str,
        description: str | None = None,
        requirement_type: str = "OTHER",
        property_definition_id: uuid.UUID | None = None,
        required_value: str | None = None,
        required_unit: str | None = None,
        min_value: float | None = None,
        max_value: float | None = None,
        is_mandatory: bool = True,
        test_method: str | None = None,
        test_standard: str | None = None,
        measurement_basis: str | None = None,
        conditions_description: str | None = None,
        notes: str | None = None,
        standard_clause_id: uuid.UUID | None = None,
        current_user: User,
    ) -> ApplicationRequirement:
        """Create a technical requirement for an application."""
        application = self.get_application(application_id)
        if application is None:
            raise NotFoundError("application_not_found", "Application not found.")
        if (
            application.scope == "ORGANISATION"
            and application.organisation_id != current_user.organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot add requirements to an application from another organisation.",
            )
        if application.scope == "GLOBAL" and current_user.role != UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only ADMIN users can add requirements to global applications.",
            )

        # Validate property definition if supplied.
        if property_definition_id is not None:
            definition = self._session.get(PropertyDefinition, property_definition_id)
            if definition is None:
                raise NotFoundError(
                    "property_definition_not_found", "Property definition not found."
                )

        # Validate standard clause link if supplied.
        if standard_clause_id is not None:
            clause = self._session.get(StandardClause, standard_clause_id)
            if clause is None:
                raise NotFoundError(
                    "standard_clause_not_found", "Standard clause not found."
                )

        existing = self._session.scalar(
            select(ApplicationRequirement).where(
                ApplicationRequirement.application_id == application_id,
                ApplicationRequirement.requirement_code == requirement_code.strip(),
            )
        )
        if existing is not None:
            raise ValidationError(
                "requirement_exists",
                "A requirement with this code already exists for this application.",
            )

        requirement = ApplicationRequirement(
            application_id=application_id,
            requirement_code=requirement_code.strip(),
            preferred_name=preferred_name.strip(),
            description=description,
            requirement_type=requirement_type,
            property_definition_id=property_definition_id,
            required_value=required_value,
            required_unit=required_unit,
            min_value=min_value,
            max_value=max_value,
            is_mandatory=is_mandatory,
            test_method=test_method,
            test_standard=test_standard,
            measurement_basis=measurement_basis,
            conditions_description=conditions_description,
            notes=notes,
            standard_clause_id=standard_clause_id,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        self._session.add(requirement)
        self._session.commit()
        self._session.refresh(requirement)
        return requirement

    def get_requirement(
        self, requirement_id: uuid.UUID
    ) -> ApplicationRequirement | None:
        """Get a requirement by ID."""
        return self._session.get(ApplicationRequirement, requirement_id)

    def list_requirements(
        self,
        *,
        application_id: uuid.UUID,
        current_user: User,
    ) -> list[ApplicationRequirement]:
        """List requirements for an application, with access control."""
        application = self.get_application(application_id)
        if application is None:
            raise NotFoundError("application_not_found", "Application not found.")
        if application.scope == "ORGANISATION" and (
            application.organisation_id != current_user.organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot view requirements for an application from another organisation.",
            )
        stmt = (
            select(ApplicationRequirement)
            .where(ApplicationRequirement.application_id == application_id)
            .order_by(ApplicationRequirement.requirement_code.asc())
        )
        return list(self._session.scalars(stmt).all())

    def update_requirement(
        self,
        requirement: ApplicationRequirement,
        *,
        current_user: User,
        change_reason: str | None = None,
        **kwargs: Any,
    ) -> ApplicationRequirement:
        """Update a requirement with access control, creating a version snapshot."""
        application = self.get_application(requirement.application_id)
        if application is None:
            raise NotFoundError("application_not_found", "Application not found.")
        if (
            application.scope == "ORGANISATION"
            and application.organisation_id != current_user.organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot update requirements for an application from another organisation.",
            )
        if application.scope == "GLOBAL" and current_user.role != UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only ADMIN users can update requirements for global applications.",
            )

        # Create a version snapshot before applying changes.
        existing_versions = self._session.scalars(
            select(ApplicationRequirementVersion).where(
                ApplicationRequirementVersion.requirement_id == requirement.id
            )
        ).all()
        next_version = len(existing_versions) + 1

        snapshot_data = {
            "requirement_code": requirement.requirement_code,
            "preferred_name": requirement.preferred_name,
            "description": requirement.description,
            "requirement_type": requirement.requirement_type,
            "property_definition_id": (
                str(requirement.property_definition_id)
                if requirement.property_definition_id
                else None
            ),
            "standard_clause_id": (
                str(requirement.standard_clause_id)
                if requirement.standard_clause_id
                else None
            ),
            "required_value": requirement.required_value,
            "required_unit": requirement.required_unit,
            "min_value": requirement.min_value,
            "max_value": requirement.max_value,
            "is_mandatory": requirement.is_mandatory,
            "test_method": requirement.test_method,
            "test_standard": requirement.test_standard,
            "measurement_basis": requirement.measurement_basis,
            "conditions_description": requirement.conditions_description,
            "notes": requirement.notes,
        }

        version = ApplicationRequirementVersion(
            requirement_id=requirement.id,
            version_number=next_version,
            snapshot_data=snapshot_data,
            changed_by_user_id=current_user.id,
            change_reason=change_reason,
        )
        self._session.add(version)

        for key, value in kwargs.items():
            if hasattr(requirement, key):
                setattr(requirement, key, value)
        requirement.updated_at = datetime.now(UTC)
        self._session.commit()
        self._session.refresh(requirement)
        return requirement

    def list_requirement_versions(
        self,
        requirement_id: uuid.UUID,
    ) -> list[ApplicationRequirementVersion]:
        """List all versions for a requirement."""
        stmt = (
            select(ApplicationRequirementVersion)
            .where(ApplicationRequirementVersion.requirement_id == requirement_id)
            .order_by(ApplicationRequirementVersion.version_number.asc())
        )
        return list(self._session.scalars(stmt).all())

    def get_requirement_version(
        self,
        version_id: uuid.UUID,
    ) -> ApplicationRequirementVersion | None:
        """Get a specific requirement version."""
        return self._session.get(ApplicationRequirementVersion, version_id)

    def delete_requirement(
        self,
        requirement: ApplicationRequirement,
        *,
        current_user: User,
    ) -> None:
        """Delete a requirement with access control."""
        application = self.get_application(requirement.application_id)
        if application is None:
            raise NotFoundError("application_not_found", "Application not found.")
        if (
            application.scope == "ORGANISATION"
            and application.organisation_id != current_user.organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot delete requirements for an application from another organisation.",
            )
        if application.scope == "GLOBAL" and current_user.role != UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only ADMIN users can delete requirements for global applications.",
            )
        self._session.delete(requirement)
        self._session.commit()

    # ---- Access helpers ----

    def ensure_application_read_access(
        self,
        application: IndustrialApplication,
        current_user: User,
    ) -> None:
        """Raise if the user cannot read this application."""
        if application.scope == "ORGANISATION" and (
            application.organisation_id != current_user.organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot access an application from another organisation.",
            )

    def ensure_profile_read_access(
        self,
        profile: MaterialProfile,
        current_user: User,
    ) -> None:
        """Raise if the user cannot read this profile."""
        if profile.is_global_reference:
            return
        if profile.organisation_id != current_user.organisation_id:
            raise ForbiddenError(
                "cross_tenant_access",
                "You do not have access to this profile.",
            )
