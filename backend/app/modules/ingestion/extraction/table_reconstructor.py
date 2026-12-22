from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from app.modules.ingestion.extractors.base import ExtractedTable

logger = logging.getLogger("circuit.ingestion.extraction.table_reconstructor")


@dataclass
class ReconstructedTable:
    table_id: str
    page_number: int | None
    headers: list[str]
    rows: list[dict[str, str]]
    raw_rows: list[list[str]] = field(default_factory=list)
    caption: str | None = None
    source: str = "native"
    merged_cells: list[dict[str, Any]] = field(default_factory=list)
    footnotes: list[str] = field(default_factory=list)
    bounding_box: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "table_id": self.table_id,
            "page_number": self.page_number,
            "headers": self.headers,
            "rows": self.rows,
            "caption": self.caption,
            "source": self.source,
            "merged_cells": self.merged_cells,
            "footnotes": self.footnotes,
            "bounding_box": self.bounding_box,
        }


class TableReconstructor:
    """Reconstructs raw extractor tables into a consistent, provenance-aware structure."""

    def reconstruct(self, table: ExtractedTable) -> ReconstructedTable:
        headers = list(table.headers or [])
        rows = list(table.rows or [])

        # Normalise row dictionaries so every row carries all headers.
        normalised_rows: list[dict[str, str]] = []
        for row in rows:
            normalised_row: dict[str, str] = {}
            for header in headers:
                normalised_row[header] = row.get(header, "")
            # keep any extra columns the row has beyond headers
            for key, value in row.items():
                if key not in normalised_row:
                    normalised_row[key] = value
            normalised_rows.append(normalised_row)

        return ReconstructedTable(
            table_id=table.table_id,
            page_number=table.page_number,
            headers=headers,
            rows=normalised_rows,
            caption=table.caption,
            source=table.source,
            bounding_box=table.bounding_box,
        )

    def reconstruct_many(
        self, tables: list[ExtractedTable]
    ) -> list[ReconstructedTable]:
        return [self.reconstruct(table) for table in tables]

    def find_measurement_rows(self, table: ReconstructedTable) -> list[dict[str, str]]:
        """Return rows that look like label + numeric measurement pairs."""
        measurement_rows: list[dict[str, str]] = []
        numeric_pattern = re_numeric()
        for row in table.rows:
            values = [str(v).strip() for v in row.values()]
            numeric_count = sum(1 for v in values if numeric_pattern.match(v))
            if len(values) >= 2 and numeric_count >= 1:
                measurement_rows.append(row)
        return measurement_rows


def re_numeric():
    import re

    return re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")


def table_to_markdown(table: ReconstructedTable) -> str:
    lines: list[str] = []
    if table.caption:
        lines.append(f"Table: {table.caption}")
    if table.headers:
        lines.append("| " + " | ".join(table.headers) + " |")
        lines.append("| " + " | ".join("---" for _ in table.headers) + " |")
    for row in table.rows:
        lines.append(
            "| " + " | ".join(row.get(header, "") for header in table.headers) + " |"
        )
    return "\n".join(lines)
