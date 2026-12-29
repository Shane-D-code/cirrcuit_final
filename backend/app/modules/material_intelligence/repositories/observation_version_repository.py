import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.observation_version import ObservationVersion


class ObservationVersionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_observation(self, observation_id: uuid.UUID) -> list[ObservationVersion]:
        stmt = (
            select(ObservationVersion)
            .where(ObservationVersion.observation_id == observation_id)
            .order_by(ObservationVersion.version_number.desc())
        )
        return list(self._session.scalars(stmt).all())

    def get_latest(self, observation_id: uuid.UUID) -> ObservationVersion | None:
        stmt = (
            select(ObservationVersion)
            .where(ObservationVersion.observation_id == observation_id)
            .order_by(ObservationVersion.version_number.desc())
        )
        return self._session.scalar(stmt)

    def create(self, version: ObservationVersion) -> ObservationVersion:
        self._session.add(version)
        self._session.flush()
        return version

    def get_count_by_observation(self, observation_id: uuid.UUID) -> int:
        stmt = select(func.count(ObservationVersion.id)).where(
            ObservationVersion.observation_id == observation_id
        )
        return self._session.scalar(stmt) or 0
