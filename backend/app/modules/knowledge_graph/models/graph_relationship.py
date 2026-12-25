"""Batch 04: GraphRelationship model.

A typed, directed relationship between two graph nodes.  Every relationship
carries provenance, verification status, confidence metadata and an optional
validity period so consumers can distinguish verified industrial facts from
proposed hypotheses.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

from app.modules.knowledge_graph.models.graph_node import GraphNode
from app.models.organisation import Organisation

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.modules.knowledge_graph.models.graph_relationship_evidence import (
        GraphRelationshipEvidence,
    )


class GraphRelationship(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A typed, directed relationship between two graph nodes."""

    __tablename__ = "graph_relationships"
    __table_args__ = (
        CheckConstraint(
            "length(trim(relationship_type)) > 0",
            name="ck_graph_relationships_relationship_type_not_blank",
        ),
        CheckConstraint(
            "relationship_status IN ('PROPOSED','UNDER_REVIEW','VERIFIED',"
            "'REJECTED','EXPIRED','RETIRED')",
            name="ck_graph_relationships_relationship_status",
        ),
        CheckConstraint(
            "verification_status IN ('UNVERIFIED','PENDING','VERIFIED',"
            "'REJECTED','EXTERNALLY_VERIFIED')",
            name="ck_graph_relationships_verification_status",
        ),
        CheckConstraint(
            "(valid_until IS NULL) OR (valid_from IS NULL) OR (valid_until >= valid_from)",
            name="ck_graph_relationships_valid_period",
        ),
        Index("ix_graph_relationships_source", "source_node_id"),
        Index("ix_graph_relationships_target", "target_node_id"),
        Index("ix_graph_relationships_type", "relationship_type"),
        Index("ix_graph_relationships_status", "relationship_status"),
        Index("ix_graph_relationships_org", "organisation_id"),
        Index(
            "ix_graph_relationships_source_type",
            "source_node_id",
            "relationship_type",
        ),
        Index(
            "ix_graph_relationships_org_status",
            "organisation_id",
            "relationship_status",
        ),
    )

    source_node_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("graph_nodes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    target_node_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("graph_nodes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    relationship_type: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    relationship_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    relationship_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'PROPOSED'")
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    source_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    evidence_reference: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True, index=True
    )
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'UNVERIFIED'")
    )
    confidence_metadata: Mapped[dict[str, Any]] = mapped_column(
        "confidence_metadata",
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    valid_from: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    valid_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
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

    source_node: Mapped[GraphNode] = relationship(
        foreign_keys=[source_node_id],
        post_update=True,
    )
    target_node: Mapped[GraphNode] = relationship(
        foreign_keys=[target_node_id],
        post_update=True,
    )
    organisation: Mapped[Organisation] = relationship()
    evidence_links: Mapped[list[GraphRelationshipEvidence]] = relationship(
        back_populates="graph_relationship",
        foreign_keys="GraphRelationshipEvidence.graph_relationship_id",
        cascade="all, delete-orphan",
    )

    @property
    def is_verified(self) -> bool:
        return self.relationship_status == "VERIFIED"

    @property
    def is_proposed(self) -> bool:
        return self.relationship_status == "PROPOSED"

    @property
    def is_expired(self) -> bool:
        return self.relationship_status == "EXPIRED"

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<GraphRelationship {self.source_node_id} -[{self.relationship_type}]-> "
            f"{self.target_node_id} ({self.relationship_status})>"
        )


__all__ = ["GraphRelationship"]
