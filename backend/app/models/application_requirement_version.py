"""Application requirement version model.

Preserves historical versions of application requirements so that
assessments remain reproducible when requirements change.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    ForeignKey,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.industrial_application import ApplicationRequirement


class ApplicationRequirementVersion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A point-in-time snapshot of an application requirement.

    When a requirement is updated, a new version record is created capturing
    the full state of the requirement at that point. This allows historical
    assessments to remain reproducible by referencing the exact requirement
    version that was used.
    """

    __tablename__ = "application_requirement_versions"

    requirement_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "application_requirements.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(
        nullable=False, server_default=text("1")
    )
    # Full snapshot of the requirement fields at this version.
    snapshot_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    changed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    requirement: Mapped[ApplicationRequirement] = relationship(
        back_populates="versions",
    )
