"""Service for material alias management.

Provides CRUD and access control for material aliases, which are alternative
names or identifiers for canonical material concepts.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.models.material_alias import MaterialAlias
from app.models.material_concept import MaterialConcept
from app.models.user import User, UserRole
from app.modules.material_intelligence.repositories.material_alias_repository import (
    MaterialAliasRepository,
)

_WRITE_ROLES = {UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR}


class MaterialAliasService:
    """CRUD and access control for material aliases."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._aliases = MaterialAliasRepository(session)

    # ---- Alias operations ----

    def create_alias(
        self,
        *,
        material_concept_id: uuid.UUID,
        alias_name: str,
        alias_type: str = "SYNONYM",
        description: str | None = None,
        source_reference: str | None = None,
        organisation_id: uuid.UUID | None = None,
        current_user: User,
    ) -> MaterialAlias:
        """Create a new material alias.

        An alias must be unique per (concept, alias_name, organisation) tuple.
        Global aliases (organisation_id NULL) can only be created by ADMIN.
        """
        concept = self._session.get(MaterialConcept, material_concept_id)
        if concept is None:
            raise NotFoundError(
                "material_concept_not_found", "Material concept not found."
            )

        # Organisation scope: org-scoped aliases must belong to caller's org.
        if organisation_id is not None:
            if organisation_id != current_user.organisation_id:
                raise ForbiddenError(
                    "cross_tenant_access",
                    "You cannot create an alias for another organisation.",
                )
        elif current_user.role != UserRole.ADMIN:
            # Non-ADMIN users cannot create global aliases.
            organisation_id = current_user.organisation_id

        alias_name = alias_name.strip()
        if not alias_name:
            raise ValidationError("invalid_alias_name", "Alias name must not be blank.")

        existing = self._aliases.find_by_name(
            concept_id=material_concept_id,
            alias_name=alias_name,
            organisation_id=organisation_id,
        )
        if existing is not None:
            raise ValidationError(
                "alias_exists",
                "An alias with this name already exists for this material concept.",
            )

        alias = MaterialAlias(
            material_concept_id=material_concept_id,
            alias_name=alias_name,
            alias_type=alias_type,
            description=description,
            source_reference=source_reference,
            organisation_id=organisation_id,
            is_verified=False,
        )
        alias = self._aliases.create(alias)
        self._session.commit()
        self._session.refresh(alias)
        return alias

    def get_alias(
        self,
        alias_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> MaterialAlias:
        alias = self._aliases.get_by_id(alias_id)
        if alias is None:
            raise NotFoundError("material_alias_not_found", "Alias not found.")
        if (
            alias.organisation_id is not None
            and alias.organisation_id != organisation_id
        ):
            raise NotFoundError("material_alias_not_found", "Alias not found.")
        return alias

    def list_aliases(
        self,
        *,
        organisation_id: uuid.UUID,
        search: str | None = None,
        concept_id: uuid.UUID | None = None,
        verified_only: bool = False,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[MaterialAlias], int]:
        return self._aliases.list_aliases(
            organisation_id=organisation_id,
            search=search,
            concept_id=concept_id,
            verified_only=verified_only,
            page=page,
            page_size=page_size,
        )

    def list_aliases_for_concept(
        self,
        *,
        concept_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> list[MaterialAlias]:
        concept = self._session.get(MaterialConcept, concept_id)
        if concept is None:
            raise NotFoundError(
                "material_concept_not_found", "Material concept not found."
            )
        return self._aliases.get_by_concept(
            concept_id=concept_id,
            organisation_id=organisation_id,
        )

    def update_alias(
        self,
        alias: MaterialAlias,
        *,
        current_user: User,
        alias_name: str | None = None,
        alias_type: str | None = None,
        description: str | None = None,
        source_reference: str | None = None,
        is_verified: bool | None = None,
    ) -> MaterialAlias:
        """Update an alias with access control."""
        if (
            alias.organisation_id is not None
            and alias.organisation_id != current_user.organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot update an alias from another organisation.",
            )
        if alias.organisation_id is None and current_user.role != UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only ADMIN users can update global aliases.",
            )

        if alias_name is not None:
            alias_name = alias_name.strip()
            if not alias_name:
                raise ValidationError(
                    "invalid_alias_name", "Alias name must not be blank."
                )
            # Check for duplicate (excluding self).
            existing = self._aliases.find_by_name(
                concept_id=alias.material_concept_id,
                alias_name=alias_name,
                organisation_id=alias.organisation_id,
            )
            if existing is not None and existing.id != alias.id:
                raise ValidationError(
                    "alias_exists",
                    "An alias with this name already exists for this material concept.",
                )
            alias.alias_name = alias_name

        if alias_type is not None:
            alias.alias_type = alias_type
        if description is not None:
            alias.description = description
        if source_reference is not None:
            alias.source_reference = source_reference
        if is_verified is not None:
            alias.is_verified = is_verified
            if is_verified:
                alias.verified_by_user_id = current_user.id
                alias.verified_at = datetime.now(UTC)
            else:
                alias.verified_by_user_id = None
                alias.verified_at = None

        alias = self._aliases.update(alias)
        self._session.commit()
        self._session.refresh(alias)
        return alias

    def delete_alias(
        self,
        alias: MaterialAlias,
        *,
        current_user: User,
    ) -> None:
        """Delete an alias with access control."""
        if (
            alias.organisation_id is not None
            and alias.organisation_id != current_user.organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot delete an alias from another organisation.",
            )
        if alias.organisation_id is None and current_user.role != UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only ADMIN users can delete global aliases.",
            )
        self._aliases.delete(alias)
        self._session.commit()
