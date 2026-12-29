"""Repository for organisation compliance profiles.

Organisation-scoped: profiles are visible only to their owning organisation.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.modules.policy.models.organisation_compliance_profile import (
    OrganisationComplianceProfile,
)


class OrganisationComplianceProfileRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        profile_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> OrganisationComplianceProfile | None:
        profile = self._session.get(OrganisationComplianceProfile, profile_id)
        if profile is None:
            return None
        if profile.organisation_id != organisation_id:
            return None
        return profile

    def get_by_profile_id(
        self,
        profile_id: str,
        organisation_id: uuid.UUID,
    ) -> OrganisationComplianceProfile | None:
        stmt = select(OrganisationComplianceProfile).where(
            OrganisationComplianceProfile.profile_id == profile_id,
            OrganisationComplianceProfile.organisation_id == organisation_id,
        )
        return self._session.scalars(stmt).first()

    def list_by_organisation(
        self,
        organisation_id: uuid.UUID,
        jurisdiction_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[OrganisationComplianceProfile]:
        stmt = (
            select(OrganisationComplianceProfile)
            .options(
                joinedload(OrganisationComplianceProfile.geographic_jurisdiction),
            )
            .where(OrganisationComplianceProfile.organisation_id == organisation_id)
        )
        if jurisdiction_id is not None:
            stmt = stmt.where(
                OrganisationComplianceProfile.geographic_jurisdiction_id
                == jurisdiction_id
            )
        stmt = (
            stmt.order_by(OrganisationComplianceProfile.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count_by_organisation(
        self,
        organisation_id: uuid.UUID,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(OrganisationComplianceProfile.id)).where(
            OrganisationComplianceProfile.organisation_id == organisation_id
        )
        for column, value in filters.items():
            if hasattr(OrganisationComplianceProfile, column) and value is not None:
                stmt = stmt.where(
                    getattr(OrganisationComplianceProfile, column) == value
                )
        return self._session.scalar(stmt) or 0

    def add(
        self, profile: OrganisationComplianceProfile
    ) -> OrganisationComplianceProfile:
        self._session.add(profile)
        self._session.flush()
        return profile

    def delete(self, profile: OrganisationComplianceProfile) -> None:
        self._session.delete(profile)
        self._session.flush()
