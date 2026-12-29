"""Tenant opt-in to an immutable approved global model version."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class ReferenceModelSubscription(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "reference_model_subscriptions"
    __table_args__ = (
        UniqueConstraint("organisation_id", "model_id", name="uq_reference_model_org"),
        Index("ix_reference_model_subscriptions_organisation", "organisation_id"),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False
    )
    model_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("model_registry.id", ondelete="RESTRICT"), nullable=False
    )
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    enabled_by_user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    enabled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
