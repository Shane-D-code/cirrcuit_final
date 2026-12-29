"""Service layer for compliance profiles.

Manages organisation-level and facility-level compliance profiles.  Profiles
reference applicable obligations, evidence and previous assessments.
Organisation-level and facility-level information is kept in separate tables.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.user import User, UserRole
from app.modules.policy.models.facility_compliance_profile import (
    FacilityComplianceProfile,
)
from app.modules.policy.models.organisation_compliance_profile import (
    OrganisationComplianceProfile,
)
from app.modules.policy.repositories import (
    FacilityComplianceProfileRepository,
    OrganisationComplianceProfileRepository,
    PolicyObligationRepository,
)
from app.services.audit_service import record_audit_event

_PROFILE_WRITE_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR})


class ComplianceProfileService:
    """Organisation and facility compliance profile management."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._org_profiles = OrganisationComplianceProfileRepository(session)
        self._facility_profiles = FacilityComplianceProfileRepository(session)
        self._obligations = PolicyObligationRepository(session)

    @staticmethod
    def _require_write(user: User) -> None:
        if user.role not in _PROFILE_WRITE_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to modify compliance profiles.",
            )

    _UUID_LIST_FIELDS = frozenset(
        {
            "industrial_activity_ids",
            "material_category_ids",
            "intended_application_ids",
            "applicable_obligation_ids",
        }
    )

    @classmethod
    def _json_value(cls, field: str, value: Any) -> Any:
        """JSONB columns store UUID lists as strings, not raw UUID objects."""
        if field in cls._UUID_LIST_FIELDS and value is not None:
            return [str(item) for item in value]
        return value

    # ---- Organisation profiles ----

    def create_org_profile(
        self,
        *,
        current_user: User,
        profile_id: str,
        name: str,
        description: str | None = None,
        geographic_jurisdiction_id: UUID | None = None,
        industrial_activity_ids: list[UUID] | None = None,
        material_category_ids: list[UUID] | None = None,
        intended_application_ids: list[UUID] | None = None,
        applicable_obligation_ids: list[UUID] | None = None,
    ) -> OrganisationComplianceProfile:
        self._require_write(current_user)
        existing = self._org_profiles.get_by_profile_id(
            profile_id=profile_id,
            organisation_id=current_user.organisation_id,
        )
        if existing is not None:
            raise ConflictError(
                "duplicate_profile",
                "A profile with this identifier already exists.",
                details={"profile_id": profile_id},
            )
        profile = OrganisationComplianceProfile(
            organisation_id=current_user.organisation_id,
            profile_id=profile_id.strip(),
            name=name.strip(),
            description=description,
            geographic_jurisdiction_id=geographic_jurisdiction_id,
            industrial_activity_ids=[
                str(item) for item in (industrial_activity_ids or [])
            ],
            material_category_ids=[
                str(item) for item in (material_category_ids or [])
            ],
            intended_application_ids=[
                str(item) for item in (intended_application_ids or [])
            ],
            applicable_obligation_ids=[
                str(item) for item in (applicable_obligation_ids or [])
            ],
        )
        self._org_profiles.add(profile)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.compliance_profile_created",
            entity_type="organisation_compliance_profile",
            entity_id=profile.id,
            metadata={"profile_id": profile.profile_id},
        )
        self._session.commit()
        self._session.refresh(profile)
        return profile

    def get_org_profile(
        self,
        *,
        organisation_id: UUID,
        profile_id: UUID,
    ) -> OrganisationComplianceProfile | None:
        return self._org_profiles.get_by_id(
            profile_id=profile_id,
            organisation_id=organisation_id,
        )

    def list_org_profiles(
        self,
        *,
        organisation_id: UUID,
        jurisdiction_id: UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[OrganisationComplianceProfile]:
        return self._org_profiles.list_by_organisation(
            organisation_id=organisation_id,
            jurisdiction_id=jurisdiction_id,
            limit=limit,
            offset=offset,
        )

    def update_org_profile(
        self,
        *,
        current_user: User,
        profile_id: UUID,
        updates: dict[str, Any],
    ) -> OrganisationComplianceProfile:
        self._require_write(current_user)
        profile = self._org_profiles.get_by_id(
            profile_id=profile_id,
            organisation_id=current_user.organisation_id,
        )
        if profile is None:
            raise NotFoundError("profile_not_found", "Compliance profile not found.")
        changed_fields: list[str] = []
        for field, value in updates.items():
            value = self._json_value(field, value)
            if hasattr(profile, field) and getattr(profile, field) != value:
                setattr(profile, field, value)
                changed_fields.append(field)
        if changed_fields:
            record_audit_event(
                self._session,
                organisation_id=current_user.organisation_id,
                actor_user_id=current_user.id,
                action="policy.compliance_profile_updated",
                entity_type="organisation_compliance_profile",
                entity_id=profile.id,
                metadata={"changed_fields": changed_fields},
            )
            self._session.commit()
            self._session.refresh(profile)
        return profile

    def delete_org_profile(
        self,
        *,
        current_user: User,
        profile_id: UUID,
    ) -> None:
        self._require_write(current_user)
        profile = self._org_profiles.get_by_id(
            profile_id=profile_id,
            organisation_id=current_user.organisation_id,
        )
        if profile is None:
            raise NotFoundError("profile_not_found", "Compliance profile not found.")
        self._org_profiles.delete(profile)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.compliance_profile_deleted",
            entity_type="organisation_compliance_profile",
            entity_id=profile.id,
        )
        self._session.commit()

    # ---- Facility profiles ----

    def create_facility_profile(
        self,
        *,
        current_user: User,
        profile_id: str,
        name: str,
        facility_id: UUID,
        description: str | None = None,
        geographic_jurisdiction_id: UUID | None = None,
        industrial_activity_ids: list[UUID] | None = None,
        material_category_ids: list[UUID] | None = None,
        intended_application_ids: list[UUID] | None = None,
        applicable_obligation_ids: list[UUID] | None = None,
        permits: list[dict[str, Any]] | None = None,
        capacity_quantity_attributes: dict[str, Any] | None = None,
    ) -> FacilityComplianceProfile:
        self._require_write(current_user)
        # Verify the facility belongs to the caller's organisation.
        from app.modules.knowledge_graph.models.facility import Facility

        facility = self._session.get(Facility, facility_id)
        if facility is None or facility.organisation_id != current_user.organisation_id:
            raise NotFoundError("facility_not_found", "Facility not found.")
        existing = self._facility_profiles.get_by_facility(
            facility_id=facility_id,
            organisation_id=current_user.organisation_id,
        )
        if existing is not None:
            raise ConflictError(
                "duplicate_profile",
                "A compliance profile already exists for this facility.",
                details={"facility_id": str(facility_id)},
            )
        profile = FacilityComplianceProfile(
            organisation_id=current_user.organisation_id,
            facility_id=facility_id,
            profile_id=profile_id.strip(),
            name=name.strip(),
            description=description,
            geographic_jurisdiction_id=geographic_jurisdiction_id,
            industrial_activity_ids=[
                str(item) for item in (industrial_activity_ids or [])
            ],
            material_category_ids=[
                str(item) for item in (material_category_ids or [])
            ],
            intended_application_ids=[
                str(item) for item in (intended_application_ids or [])
            ],
            applicable_obligation_ids=[
                str(item) for item in (applicable_obligation_ids or [])
            ],
            permits=permits or [],
            capacity_quantity_attributes=capacity_quantity_attributes or {},
        )
        self._facility_profiles.add(profile)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.facility_compliance_profile_created",
            entity_type="facility_compliance_profile",
            entity_id=profile.id,
            metadata={
                "profile_id": profile.profile_id,
                "facility_id": str(facility_id),
            },
        )
        self._session.commit()
        self._session.refresh(profile)
        return profile

    def get_facility_profile(
        self,
        *,
        organisation_id: UUID,
        profile_id: UUID,
    ) -> FacilityComplianceProfile | None:
        return self._facility_profiles.get_by_id(
            profile_id=profile_id,
            organisation_id=organisation_id,
        )

    def get_facility_profile_by_facility(
        self,
        *,
        organisation_id: UUID,
        facility_id: UUID,
    ) -> FacilityComplianceProfile | None:
        return self._facility_profiles.get_by_facility(
            facility_id=facility_id,
            organisation_id=organisation_id,
        )

    def list_facility_profiles(
        self,
        *,
        organisation_id: UUID,
        facility_id: UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[FacilityComplianceProfile]:
        return self._facility_profiles.list_by_organisation(
            organisation_id=organisation_id,
            facility_id=facility_id,
            limit=limit,
            offset=offset,
        )

    def update_facility_profile(
        self,
        *,
        current_user: User,
        profile_id: UUID,
        updates: dict[str, Any],
    ) -> FacilityComplianceProfile:
        self._require_write(current_user)
        profile = self._facility_profiles.get_by_id(
            profile_id=profile_id,
            organisation_id=current_user.organisation_id,
        )
        if profile is None:
            raise NotFoundError("profile_not_found", "Compliance profile not found.")
        changed_fields: list[str] = []
        for field, value in updates.items():
            value = self._json_value(field, value)
            if hasattr(profile, field) and getattr(profile, field) != value:
                setattr(profile, field, value)
                changed_fields.append(field)
        if changed_fields:
            record_audit_event(
                self._session,
                organisation_id=current_user.organisation_id,
                actor_user_id=current_user.id,
                action="policy.facility_compliance_profile_updated",
                entity_type="facility_compliance_profile",
                entity_id=profile.id,
                metadata={"changed_fields": changed_fields},
            )
            self._session.commit()
            self._session.refresh(profile)
        return profile

    def delete_facility_profile(
        self,
        *,
        current_user: User,
        profile_id: UUID,
    ) -> None:
        self._require_write(current_user)
        profile = self._facility_profiles.get_by_id(
            profile_id=profile_id,
            organisation_id=current_user.organisation_id,
        )
        if profile is None:
            raise NotFoundError("profile_not_found", "Compliance profile not found.")
        self._facility_profiles.delete(profile)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.facility_compliance_profile_deleted",
            entity_type="facility_compliance_profile",
            entity_id=profile.id,
        )
        self._session.commit()

    # ---- Link obligations to profiles ----

    def link_obligations_to_org_profile(
        self,
        *,
        current_user: User,
        profile_id: UUID,
        obligation_ids: list[UUID],
    ) -> OrganisationComplianceProfile:
        self._require_write(current_user)
        profile = self._org_profiles.get_by_id(
            profile_id=profile_id,
            organisation_id=current_user.organisation_id,
        )
        if profile is None:
            raise NotFoundError("profile_not_found", "Compliance profile not found.")
        # Verify all obligations are visible.
        for oid in obligation_ids:
            obligation = self._obligations.get_by_id(
                obligation_id=oid,
                organisation_id=current_user.organisation_id,
            )
            if obligation is None:
                raise NotFoundError(
                    "obligation_not_found", f"Obligation {oid} not found."
                )
        profile.applicable_obligation_ids = list(
            dict.fromkeys(
                [str(o) for o in (profile.applicable_obligation_ids or [])]
                + [str(o) for o in obligation_ids]
            )
        )
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.compliance_profile_obligations_linked",
            entity_type="organisation_compliance_profile",
            entity_id=profile.id,
            metadata={"obligation_ids": [str(o) for o in obligation_ids]},
        )
        self._session.commit()
        self._session.refresh(profile)
        return profile

    def link_obligations_to_facility_profile(
        self,
        *,
        current_user: User,
        profile_id: UUID,
        obligation_ids: list[UUID],
    ) -> FacilityComplianceProfile:
        self._require_write(current_user)
        profile = self._facility_profiles.get_by_id(
            profile_id=profile_id,
            organisation_id=current_user.organisation_id,
        )
        if profile is None:
            raise NotFoundError("profile_not_found", "Compliance profile not found.")
        for oid in obligation_ids:
            obligation = self._obligations.get_by_id(
                obligation_id=oid,
                organisation_id=current_user.organisation_id,
            )
            if obligation is None:
                raise NotFoundError(
                    "obligation_not_found", f"Obligation {oid} not found."
                )
        profile.applicable_obligation_ids = list(
            dict.fromkeys(
                [str(o) for o in (profile.applicable_obligation_ids or [])]
                + [str(o) for o in obligation_ids]
            )
        )
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.facility_compliance_profile_obligations_linked",
            entity_type="facility_compliance_profile",
            entity_id=profile.id,
            metadata={"obligation_ids": [str(o) for o in obligation_ids]},
        )
        self._session.commit()
        self._session.refresh(profile)
        return profile
