"""Batch 04: IndustrialProcess and IndustrialProcessVersion models.

A manufacturing (or treatment / recovery) process operated at a facility.
Processes are versioned: when a facility changes a process, a new version is
created and historical material-generation relationships are preserved rather
than silently rewritten.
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
from app.modules.knowledge_graph.models.facility import Facility


class IndustrialProcess(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An industrial process operated at a facility."""

    __tablename__ = "industrial_processes"
    __table_args__ = (
        CheckConstraint(
            "length(trim(process_code)) > 0", name="ck_processes_process_code_not_blank"
        ),
        CheckConstraint(
            "length(trim(process_name)) > 0", name="ck_processes_process_name_not_blank"
        ),
        CheckConstraint(
            "status IN ('ACTIVE','INACTIVE','PROPOSED','UNDER_REVIEW','RETIRED')",
            name="ck_processes_status",
        ),
        Index("ix_processes_organisation", "organisation_id"),
        Index("ix_processes_facility", "facility_id"),
        Index("ix_processes_category", "process_category"),
        Index("ix_processes_status", "status"),
        Index("ix_processes_process_code", "process_code"),
    )

    process_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    process_name: Mapped[str] = mapped_column(String(255), nullable=False)
    process_category: Mapped[str | None] = mapped_column(
        String(64), nullable=True, index=True
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    industrial_sector: Mapped[str | None] = mapped_column(
        String(100), nullable=True, index=True
    )
    facility_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'ACTIVE'")
    )
    process_version: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'1.0'")
    )
    evidence_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)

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

    facility: Mapped[Facility] = relationship()
    organisation: Mapped[Organisation] = relationship()
    versions: Mapped[list[IndustrialProcessVersion]] = relationship(
        back_populates="process",
        cascade="all, delete-orphan",
    )

    @property
    def is_active(self) -> bool:
        return self.status == "ACTIVE"

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<IndustrialProcess {self.process_code} ({self.process_name}) v{self.process_version}>"


class IndustrialProcessVersion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A frozen historical version of an industrial process."""

    __tablename__ = "industrial_process_versions"
    __table_args__ = (
        Index("ix_process_versions_process", "industrial_process_id"),
        Index("ix_process_versions_version_number", "version_number"),
    )

    industrial_process_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_processes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(nullable=False, index=True)
    process_code: Mapped[str] = mapped_column(String(64), nullable=False)
    process_name: Mapped[str] = mapped_column(String(255), nullable=False)
    process_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    industrial_sector: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    process_version: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    superseded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    superseded_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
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

    process: Mapped[IndustrialProcess] = relationship(back_populates="versions")


__all__ = ["IndustrialProcess", "IndustrialProcessVersion"]
