"""Repository for facility compliance profiles.

Organisation-scoped: profiles are visible only to their owning organisation.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.modules.policy.models.facility_compliance_profile import (
    FacilityComplianceProfile,
)


class FacilityComplianceProfileRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        profile_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> FacilityComplianceProfile | None:
        profile = self._session.get(FacilityComplianceProfile, profile_id)
        if profile is None:
            return None
        if profile.organisation_id != organisation_id:
            return None
        return profile

    def get_by_profile_id(
        self,
        profile_id: str,
        organisation_id: uuid.UUID,
    ) -> FacilityComplianceProfile | None:
        stmt = select(FacilityComplianceProfile).where(
            FacilityComplianceProfile.profile_id == profile_id,
            FacilityComplianceProfile.organisation_id == organisation_id,
        )
        return self._session.scalars(stmt).first()

    def get_by_facility(
        self,
        facility_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> FacilityComplianceProfile | None:
        stmt = select(FacilityComplianceProfile).where(
            FacilityComplianceProfile.facility_id == facility_id,
            FacilityComplianceProfile.organisation_id == organisation_id,
        )
        return self._session.scalars(stmt).first()

    def list_by_organisation(
        self,
        organisation_id: uuid.UUID,
        facility_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[FacilityComplianceProfile]:
        stmt = (
            select(FacilityComplianceProfile)
            .options(
                joinedload(FacilityComplianceProfile.facility),
                joinedload(FacilityComplianceProfile.geographic_jurisdiction),
            )
            .where(FacilityComplianceProfile.organisation_id == organisation_id)
        )
        if facility_id is not None:
            stmt = stmt.where(FacilityComplianceProfile.facility_id == facility_id)
        stmt = (
            stmt.order_by(FacilityComplianceProfile.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count_by_organisation(
        self,
        organisation_id: uuid.UUID,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(FacilityComplianceProfile.id)).where(
            FacilityComplianceProfile.organisation_id == organisation_id
        )
        for column, value in filters.items():
            if hasattr(FacilityComplianceProfile, column) and value is not None:
                stmt = stmt.where(getattr(FacilityComplianceProfile, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, profile: FacilityComplianceProfile) -> FacilityComplianceProfile:
        self._session.add(profile)
        self._session.flush()
        return profile

    def delete(self, profile: FacilityComplianceProfile) -> None:
        self._session.delete(profile)
        self._session.flush()
