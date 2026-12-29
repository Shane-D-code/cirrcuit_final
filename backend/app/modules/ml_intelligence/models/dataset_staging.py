"""Dataset staging row model.

Raw rows loaded unchanged from each registered open dataset file. Staging is
not tenant-scoped: it is a landing area ahead of mapping into public reference
data (material_concepts / material_profiles / material_property_observations).
One row per source row, keyed by (dataset, version, source file, source row
number) so re-ingestion is idempotent.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Index, Integer, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class DatasetStagingRow(Base, UUIDPrimaryKeyMixin):
    """One raw row from a registered open dataset file."""

    __tablename__ = "dataset_staging_rows"
    __table_args__ = (
        Index(
            "ix_dataset_staging_rows_dataset_file",
            "dataset_name",
            "version",
            "source_file",
        ),
        Index(
            "ix_dataset_staging_rows_row",
            "dataset_name",
            "version",
            "source_file",
            "row_number",
            unique=True,
        ),
        Index("ix_dataset_staging_rows_hash", "raw_row_hash"),
    )

    dataset_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_file: Mapped[str] = mapped_column(String(512), nullable=False)
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    raw_row: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    raw_row_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    def __repr__(self):  # pragma: no cover - debug convenience
        return (
            f"<DatasetStagingRow {self.dataset_name} v={self.version} "
            f"file={self.source_file} row={self.row_number}>"
        )
