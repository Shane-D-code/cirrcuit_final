"""Phase 2: Facility permit model.

Permits are regulatory authorisations held by an organisation for a
facility. Permit requirements are configurable by material, activity and
applicable regulation (stored as JSONB metadata), not hardcoded legal
assumptions.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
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
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.organisation import Organisation
    from app.modules.ingestion.models import IndustrialDocument
    from app.modules.knowledge_graph.models.facility import Facility


class PermitType(StrEnum):
    WASTE_CARRIER = "WASTE_CARRIER"
    WASTE_BROKER = "WASTE_BROKER"
    ENVIRONMENTAL_PERMIT = "ENVIRONMENTAL_PERMIT"
    DISCHARGE_CONSENT = "DISCHARGE_CONSENT"
    AIR_QUALITY_PERMIT = "AIR_QUALITY_PERMIT"
    HAZARDOUS_MATERIALS = "HAZARDOUS_MATERIALS"
    TRANSPORT_LICENCE = "TRANSPORT_LICENCE"
    PLANNING_PERMISSION = "PLANNING_PERMISSION"
    OTHER = "OTHER"


class PermitReviewStatus(StrEnum):
    PENDING = "PENDING"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class Permit(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A regulatory permit held by an organisation for a facility.

    Expiry checks and renewal reminders are enforced at the service layer.
    Permit requirements (which materials, activities and regulations
    trigger a permit obligation) are configurable via requirement_metadata
    and are not hardcoded legal assumptions.
    """

    __tablename__ = "permits"
    __table_args__ = (
        CheckConstraint(
            "expiry_date > issue_date",
            name="ck_permits_expiry_after_issue",
        ),
        Index("ix_permits_facility_id", "facility_id"),
        Index("ix_permits_organisation_id", "organisation_id"),
        Index("ix_permits_expiry_date", "expiry_date"),
        Index("ix_permits_review_status", "review_status"),
    )

    facility_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    permit_type: Mapped[str] = mapped_column(
        Enum(
            PermitType,
            name="permit_type",
            native_enum=True,
            values_callable=lambda enum_class: [member.value for member in enum_class],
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
            name="permit_review_status",
            native_enum=True,
            values_callable=lambda enum_class: [member.value for member in enum_class],
        ),
        nullable=False,
        default=PermitReviewStatus.PENDING,
        server_default=text("'PENDING'::permit_review_status"),
        index=True,
    )
    requirement_metadata: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Configurable permit requirements by material, activity and regulation.",
    )

    facility: Mapped[Facility] = relationship()
    organisation: Mapped[Organisation] = relationship()
    supporting_document: Mapped[IndustrialDocument | None] = relationship()

    @property
    def is_expired(self) -> bool:

        return self.expiry_date < date.today()

    @property
    def is_expiring_soon(self) -> bool:
        """Whether the permit expires within the next 30 days."""
        from datetime import timedelta

        return self.expiry_date < date.today() + timedelta(days=30)

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<Permit {self.permit_reference} type={self.permit_type} status={self.review_status}>"


__all__ = ["Permit", "PermitReviewStatus", "PermitType"]
