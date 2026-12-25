"""Batch 04: GraphReviewEvent model.

Append-only audit record for relationship and pathway review actions
(verify, reject, update, retire).  Keeps a tamper-evident history of who
changed which graph record and why.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class GraphReviewEvent(Base, UUIDPrimaryKeyMixin):
    """A review event for a graph relationship or pathway."""

    __tablename__ = "graph_review_events"
    __table_args__ = (
        CheckConstraint(
            "action IN ('CREATED','UPDATED','VERIFIED','REJECTED','RETIRED')",
            name="ck_graph_review_events_action",
        ),
        Index("ix_graph_review_events_entity", "entity_type", "entity_id"),
        Index("ix_graph_review_events_org", "organisation_id"),
        Index("ix_graph_review_events_created_at", "created_at"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    actor_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False, index=True
    )
    # "metadata" is reserved by SQLAlchemy's declarative base, so it is mapped to event_metadata.
    event_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )


__all__ = ["GraphReviewEvent"]
