"""Batch 04: GraphNode model.

A GraphNode is a lightweight registry entry that points at an underlying
domain entity (organisation, facility, process, material concept, profile,
application, evidence record, pathway, ...).  It never duplicates the domain
record's attributes; it only stabilises node identity so the graph can relate
heterogeneous entities through typed relationships.

Identity rules:
- One graph node per (entity_type, entity_id) pair.
- organisation_id scopes organisation-owned nodes.  NULL marks a global
  reference entity (e.g. a canonical MaterialConcept) that is shared across
  organisations.
- source_type records how the node was introduced (user-entered,
  document-extracted, system-derived, global reference, ...).
"""

from __future__ import annotations

from datetime import datetime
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
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

from app.models.organisation import Organisation


class GraphNode(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Reusable knowledge-graph node registry referencing a domain entity."""

    __tablename__ = "graph_nodes"
    __table_args__ = (
        CheckConstraint(
            "length(trim(display_name)) > 0",
            name="ck_graph_nodes_display_name_not_blank",
        ),
        CheckConstraint(
            "entity_type IN ('ORGANISATION','FACILITY','INDUSTRIAL_SECTOR',"
            "'INDUSTRIAL_PROCESS','MATERIAL_CONCEPT','MATERIAL_CATEGORY',"
            "'RAW_MATERIAL','INTERMEDIATE_MATERIAL','FINISHED_PRODUCT',"
            "'WASTE_STREAM','BYPRODUCT','RECOVERED_RESOURCE',"
            "'INDUSTRIAL_APPLICATION','APPLICATION_CATEGORY','MATERIAL_PROFILE',"
            "'MATERIAL_PROPERTY_OBSERVATION','EVIDENCE_RECORD',"
            "'APPLICATION_ASSESSMENT','PATHWAY','PATHWAY_STAGE','RESOURCE_FLOW',"
            "'USER','GLOBAL_REFERENCE')",
            name="ck_graph_nodes_entity_type",
        ),
        CheckConstraint(
            "node_status IN ('ACTIVE','INACTIVE','PROPOSED','UNDER_REVIEW','RETIRED')",
            name="ck_graph_nodes_node_status",
        ),
        CheckConstraint(
            "source_type IN ('USER_ENTERED','DOCUMENT_EXTRACTED','SYSTEM_DERIVED',"
            "'GLOBAL_REFERENCE','INDEPENDENTLY_VERIFIED','INFERRED')",
            name="ck_graph_nodes_source_type",
        ),
        Index("ix_graph_nodes_entity", "entity_type", "entity_id", unique=True),
        Index("ix_graph_nodes_org_status", "organisation_id", "node_status"),
        Index("ix_graph_nodes_type_status", "entity_type", "node_status"),
        Index("ix_graph_nodes_canonical_id", "canonical_identifier"),
    )

    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entity_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False, index=True
    )
    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    canonical_identifier: Mapped[str | None] = mapped_column(
        String(255), nullable=True, index=True
    )
    node_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'ACTIVE'")
    )
    source_type: Mapped[str | None] = mapped_column(
        String(64), nullable=True, index=True
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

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

    organisation: Mapped[Organisation | None] = relationship()

    @property
    def is_global_reference(self) -> bool:
        return self.organisation_id is None

    @property
    def is_active(self) -> bool:
        return self.node_status == "ACTIVE"

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<GraphNode {self.entity_type}:{self.entity_id} ({self.display_name})>"


__all__ = ["GraphNode"]
