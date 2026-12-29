import secrets
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.organisation import Organisation


class OrganisationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, organisation_id: uuid.UUID) -> Organisation | None:
        return self._session.get(Organisation, organisation_id)

    def get_by_slug(self, slug: str) -> Organisation | None:
        return self._session.scalar(
            select(Organisation).where(Organisation.slug == slug)
        )

    def slug_exists(self, slug: str) -> bool:
        return (
            self._session.scalar(
                select(Organisation.id).where(Organisation.slug == slug)
            )
            is not None
        )

    def generate_unique_slug(self, base_slug: str) -> str:
        if not self.slug_exists(base_slug):
            return base_slug
        for _ in range(8):
            candidate = f"{base_slug[:73]}-{secrets.token_hex(3)}"
            if not self.slug_exists(candidate):
                return candidate
        raise RuntimeError("Unable to generate a unique organisation slug.")

    def add(self, organisation: Organisation) -> Organisation:
        self._session.add(organisation)
        self._session.flush()
        return organisation

    def list_all(self) -> list[Organisation]:
        return list(self._session.scalars(select(Organisation)))
