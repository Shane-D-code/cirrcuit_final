import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.material_profile import MaterialProfile


class MaterialProfileRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, profile_id: uuid.UUID) -> MaterialProfile | None:
        return self._session.get(MaterialProfile, profile_id)

    def get_by_organisation(
        self, organisation_id: uuid.UUID, limit: int | None = None
    ) -> list[MaterialProfile]:
        stmt = select(MaterialProfile).where(
            MaterialProfile.organisation_id == organisation_id
        )
        if limit:
            stmt = stmt.limit(limit)
        return list(self._session.scalars(stmt).all())

    def get_global_references(
        self, organisation_id: uuid.UUID | None = None
    ) -> list[MaterialProfile]:
        stmt = select(MaterialProfile).where(
            MaterialProfile.profile_type == "GLOBAL_REFERENCE"
        )
        if organisation_id:
            stmt = stmt.where(MaterialProfile.organisation_id == organisation_id)
        return list(self._session.scalars(stmt).all())

    def create(self, profile: MaterialProfile) -> MaterialProfile:
        self._session.add(profile)
        self._session.flush()
        return profile

    def update(self, profile: MaterialProfile) -> MaterialProfile:
        self._session.flush()
        return profile

    def delete(self, profile: MaterialProfile) -> None:
        self._session.delete(profile)
        self._session.flush()
