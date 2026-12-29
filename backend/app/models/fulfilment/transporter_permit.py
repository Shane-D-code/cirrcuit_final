"""Phase 6: Transporter permit records (Module A).

Permits are regulatory authorisations held by a transporter for its vehicles /
operations. Reuses :class:`app.models.permit.PermitType` and
:class:`app.models.permit.PermitReviewStatus` from Phase 2.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    Enum,
    ForeignKey,
    Index,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.permit import PermitReviewStatus, PermitType

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.fulfilment.transporter import Transporter


class TransporterPermit(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A regulatory permit held by a transporter."""

    __tablename__ = "transporter_permits"
    __table_args__ = (
        CheckConstraint(
            "expiry_date > issue_date",
            name="ck_transporter_permits_expiry_after_issue",
        ),
        Index("ix_transporter_permits_transporter_id", "transporter_id"),
        Index("ix_transporter_permits_permit_type", "permit_type"),
        Index("ix_transporter_permits_expiry_date", "expiry_date"),
        Index("ix_transporter_permits_review_status", "review_status"),
    )

    transporter_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("transporters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Owning organisation (denormalised for tenant row-level security).",
    )
    permit_type: Mapped[str] = mapped_column(
        Enum(
            PermitType,
            name="transporter_permit_type",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        index=True,
    )
    permit_reference: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True
    )
    issuing_authority: Mapped[str] = mapped_column(String(255), nullable=False)
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    supporting_document_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_documents.id", ondelete="SET NULL"),
        nullable=True,
    )
    review_status: Mapped[str] = mapped_column(
        Enum(
            PermitReviewStatus,
            name="transporter_permit_review_status",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        default=PermitReviewStatus.PENDING,
        server_default=text("'PENDING'::transporter_permit_review_status"),
        index=True,
    )

    transporter: Mapped[Transporter] = relationship(back_populates="permits")

    @property
    def is_expired(self) -> bool:
        return self.expiry_date < date.today()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<TransporterPermit {self.permit_reference} type={self.permit_type} status={self.review_status}>"


__all__ = ["TransporterPermit"]
