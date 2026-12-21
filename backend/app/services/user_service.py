from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.user import UserUpdate
from app.services.audit_service import record_audit_event


class UserService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def update_me(self, current_user: User, payload: UserUpdate) -> User:
        changes = payload.model_dump(exclude_unset=True, exclude_none=True)
        if not changes:
            return current_user

        changed_fields: list[str] = []
        if "full_name" in changes:
            current_user.full_name = changes["full_name"]
            changed_fields.append("full_name")

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="user.profile_updated",
            entity_type="user",
            entity_id=current_user.id,
            metadata={"fields": changed_fields},
        )
        self._session.commit()
        self._session.refresh(current_user)
        return current_user
