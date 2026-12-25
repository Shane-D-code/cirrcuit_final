"""Batch 04: IndustrialSymbiosisPathway and PathwayStage models.

A pathway is a structured, ordered sequence of industrial relationships that
describes how a resource could travel from generation to a potential receiving
application.  Pathways are structural hypotheses, not confirmed suitability
claims; each relationship and technical dependency must be independently
evaluated before a pathway can be marked VERIFIED.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

from app.models.organisation import Organisation
from app.models.user import User


class IndustrialSymbiosisPathway(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A proposed or verified industrial symbiosis pathway."""

    __tablename__ = "industrial_symbiosis_pathways"
    __table_args__ = (
        CheckConstraint(
            "length(trim(pathway_name)) > 0", name="ck_pathways_pathway_name_not_blank"
        ),
        CheckConstraint(
            "pathway_status IN ('PROPOSED','UNDER_REVIEW','PARTIALLY_VERIFIED',"
            "'VERIFIED','REJECTED','RETIRED')",
            name="ck_pathways_pathway_status",
        ),
        Index("ix_pathways_organisation", "organisation_id"),
        Index("ix_pathways_status", "pathway_status"),
        Index("ix_pathways_starting_node", "starting_node_id"),
        Index("ix_pathways_ending_node", "ending_node_id"),
    )

    pathway_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    starting_node_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False, index=True
    )
    ending_node_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False, index=True
    )
    pathway_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'PROPOSED'")
    )
    pathway_version: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'1.0'")
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    evidence_references: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    organisation: Mapped[Organisation] = relationship()
    reviewed_by: Mapped[User | None] = relationship()
    stages: Mapped[list[PathwayStage]] = relationship(
        back_populates="pathway",
        cascade="all, delete-orphan",
        order_by="PathwayStage.stage_order",
    )

    @property
    def is_verified(self) -> bool:
        return self.pathway_status == "VERIFIED"

    @property
    def is_proposed(self) -> bool:
        return self.pathway_status == "PROPOSED"

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<IndustrialSymbiosisPathway {self.pathway_name} ({self.pathway_status})>"
        )


class PathwayStage(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A single stage within an industrial symbiosis pathway."""

    __tablename__ = "pathway_stages"
    __table_args__ = (
        CheckConstraint(
            "stage_type IN ('MATERIAL_GENERATION','COLLECTION','STORAGE',"
            "'TREATMENT','PROCESSING','RECOVERY','TRANSFORMATION',"
            "'QUALITY_ASSESSMENT','POTENTIAL_RECEIVING_APPLICATION')",
            name="ck_pathway_stages_stage_type",
        ),
        Index("ix_pathway_stages_pathway", "pathway_id"),
        Index(
            "ix_pathway_stages_pathway_order", "pathway_id", "stage_order", unique=True
        ),
    )

    pathway_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_symbiosis_pathways.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    stage_order: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    stage_type: Mapped[str] = mapped_column(String(64), nullable=False)
    node_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True, index=True
    )
    relationship_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True, index=True
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'PROPOSED'")
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    pathway: Mapped[IndustrialSymbiosisPathway] = relationship(back_populates="stages")


__all__ = ["IndustrialSymbiosisPathway", "PathwayStage"]
