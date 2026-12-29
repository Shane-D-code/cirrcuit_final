"""Data quarantine model.

Values rejected during open-dataset mapping (negative, over-range for
percentage fields, unparseable, physically impossible) are recorded here with
the reason. They never become observations and are never silently dropped or
coerced to zero.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class DataQuarantine(Base, UUIDPrimaryKeyMixin):
    """A value rejected during open-dataset mapping, with the reason."""

    __tablename__ = "data_quarantine"
    __table_args__ = (
        Index("ix_data_quarantine_dataset", "dataset_name", "version", "source_file"),
        Index(
            "ix_data_quarantine_row_field",
            "dataset_name",
            "version",
            "source_file",
            "row_number",
            "field_name",
            unique=True,
        ),
    )

    dataset_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_file: Mapped[str] = mapped_column(String(512), nullable=False)
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    field_name: Mapped[str] = mapped_column(String(128), nullable=False)
    original_value: Mapped[str] = mapped_column(Text, nullable=False)
    original_unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    def __repr__(self):  # pragma: no cover - debug convenience
        return (
            f"<DataQuarantine {self.dataset_name} row={self.row_number} "
            f"field={self.field_name}>"
        )
