"""Batch 04: GraphRelationshipEvidence model.

Provenance record for a graph relationship.  Links a relationship to the
underlying evidence record (document extraction, laboratory result, technical
review, ...) and records who contributed it and when, so every important
relationship remains traceable to its source.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

from app.models.organisation import Organisation
from app.models.user import User
from app.modules.ingestion.models.extraction import EvidenceRecord

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.modules.knowledge_graph.models.graph_relationship import GraphRelationship


class GraphRelationshipEvidence(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Evidence and provenance supporting a graph relationship."""

    __tablename__ = "graph_relationship_evidence"
    __table_args__ = (
        CheckConstraint(
            "provenance_type IN ('DOCUMENT_EXTRACTED','USER_DECLARED',"
            "'LABORATORY_CONFIRMED','TECHNICAL_REVIEWED','OFFICIALLY_PUBLISHED',"
            "'SYSTEM_DERIVED','EXTERNALLY_VERIFIED','UNKNOWN')",
            name="ck_graph_relationship_evidence_provenance_type",
        ),
        Index("ix_gr_evidence_relationship", "graph_relationship_id"),
        Index("ix_gr_evidence_evidence_record", "evidence_record_id"),
        Index("ix_gr_evidence_org", "organisation_id"),
    )

    graph_relationship_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("graph_relationships.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    evidence_record_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("evidence_records.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    contributed_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    provenance_type: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'UNKNOWN'")
    )
    source_document: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_observation: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_facility_record: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    source_process_record: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    page_or_table_location: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    verification_state: Mapped[str | None] = mapped_column(String(64), nullable=True)

    graph_relationship: Mapped[GraphRelationship] = relationship(
        back_populates="evidence_links",
        foreign_keys=[graph_relationship_id],
    )
    evidence_record: Mapped[EvidenceRecord | None] = relationship()
    organisation: Mapped[Organisation | None] = relationship()
    contributed_by: Mapped[User | None] = relationship()

    @property
    def is_verified(self) -> bool:
        return self.verification_state == "VERIFIED"

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<GraphRelationshipEvidence {self.graph_relationship_id} ({self.provenance_type})>"


__all__ = ["GraphRelationshipEvidence"]
