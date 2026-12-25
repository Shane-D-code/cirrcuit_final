import uuid

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.material_property_observation import MaterialPropertyObservation
from app.models.measurement_condition import MeasurementCondition


class MaterialPropertyObservationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, observation_id: uuid.UUID) -> MaterialPropertyObservation | None:
        return self._session.get(
            MaterialPropertyObservation, observation_id
        )

    def get_by_profile(
        self, profile_id: uuid.UUID
    ) -> list[MaterialPropertyObservation]:
        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.material_profile_id == profile_id
        )
        return list(self._session.scalars(stmt).all())

    def get_by_profile_and_status(
        self, profile_id: uuid.UUID, status: str
    ) -> list[MaterialPropertyObservation]:
        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.material_profile_id == profile_id,
            MaterialPropertyObservation.observation_status == status,
        )
        return list(self._session.scalars(stmt).all())

    def get_recent_by_profile(
        self, profile_id: uuid.UUID, limit: int = 50
    ) -> list[MaterialPropertyObservation]:
        stmt = (
            select(MaterialPropertyObservation)
            .where(MaterialPropertyObservation.material_profile_id == profile_id)
            .order_by(MaterialPropertyObservation.observed_at.desc())
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def create(self, observation: MaterialPropertyObservation) -> MaterialPropertyObservation:
        self._session.add(observation)
        self._session.flush()
        return observation

    def update(self, observation: MaterialPropertyObservation) -> MaterialPropertyObservation:
        self._session.flush()
        return observation

    def soft_delete(self, observation: MaterialPropertyObservation) -> None:
        observation.is_superseded = True
        self._session.flush()

    def get_with_measurement_conditions(
        self, profile_id: uuid.UUID
    ) -> list[tuple[MaterialPropertyObservation, MeasurementCondition | None]]:
        """Get observations with their measurement conditions (left join)."""
        from sqlalchemy import outerjoin

        stmt = (
            select(MaterialPropertyObservation, MeasurementCondition)
            .outerjoin(
                MeasurementCondition,
                MeasurementCondition.material_property_observation_id
                == MaterialPropertyObservation.id,
            )
            .where(MaterialPropertyObservation.material_profile_id == profile_id)
            .order_by(MaterialPropertyObservation.observed_at.desc())
        )
        results = self._session.execute(stmt).all()
        return [
            (obs, cond) for obs, cond in results
        ]