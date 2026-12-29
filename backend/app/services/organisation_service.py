import uuid

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.security import slugify
from app.db.tenant import set_tenant_context
from app.models.organisation import Organisation
from app.models.user import User, UserRole
from app.repositories.organisation_repository import OrganisationRepository
from app.schemas.organisation import OrganisationCreate, OrganisationUpdate
from app.services.audit_service import record_audit_event


class OrganisationService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._organisations = OrganisationRepository(session)

    def create_organisation(
        self, actor: User, payload: OrganisationCreate
    ) -> Organisation:
        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only organisation administrators can create organisations.",
            )

        if payload.slug is not None:
            if self._session.execute(
                text("SELECT circuit_auth_slug_exists(:slug)"),
                {"slug": payload.slug},
            ).scalar_one():
                raise ConflictError(
                    "organisation_slug_taken",
                    "An organisation with this slug already exists.",
                )
            slug = payload.slug
        else:
            base_slug = slugify(payload.name)
            slug = base_slug
            suffix = 1
            while self._session.execute(
                text("SELECT circuit_auth_slug_exists(:slug)"),
                {"slug": slug},
            ).scalar_one():
                suffix += 1
                slug = f"{base_slug}-{suffix}"

        try:
            organisation = self._organisations.add(
                Organisation(
                    name=payload.name,
                    slug=slug,
                    description=payload.description,
                    industry_type=payload.industry_type,
                    country=payload.country,
                )
            )
            record_audit_event(
                self._session,
                organisation_id=actor.organisation_id,
                actor_user_id=actor.id,
                action="organisation.created",
                entity_type="organisation",
                entity_id=organisation.id,
                metadata={"slug": organisation.slug},
            )
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise ConflictError(
                "organisation_slug_taken",
                "An organisation with this slug already exists.",
            ) from exc

        set_tenant_context(self._session, organisation.id)
        try:
            self._session.refresh(organisation)
        finally:
            set_tenant_context(self._session, actor.organisation_id)
        return organisation

    def get_me(self, actor: User) -> Organisation:
        organisation = self._organisations.get_by_id(actor.organisation_id)
        if organisation is None:
            raise NotFoundError("organisation_not_found", "Organisation not found.")
        return organisation

    def get_by_id(self, actor: User, organisation_id: uuid.UUID) -> Organisation:
        # Never leak whether another organisation exists. Lookups are constrained to the
        # caller's organisation before any record is fetched.
        if actor.organisation_id != organisation_id:
            raise NotFoundError("organisation_not_found", "Organisation not found.")
        return self.get_me(actor)

    def update_me(self, actor: User, payload: OrganisationUpdate) -> Organisation:
        if actor.role is not UserRole.ADMIN:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only organisation administrators can update organisation details.",
            )

        organisation = self.get_me(actor)
        changes = payload.model_dump(exclude_unset=True)
        changed_fields: list[str] = []
        for field, value in changes.items():
            setattr(organisation, field, value)
            changed_fields.append(field)

        if not changed_fields:
            return organisation

        record_audit_event(
            self._session,
            organisation_id=organisation.id,
            actor_user_id=actor.id,
            action="organisation.updated",
            entity_type="organisation",
            entity_id=organisation.id,
            metadata={"fields": changed_fields},
        )
        self._session.commit()
        self._session.refresh(organisation)
        return organisation
