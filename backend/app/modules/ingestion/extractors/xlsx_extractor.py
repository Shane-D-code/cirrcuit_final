from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from openpyxl import load_workbook  # type: ignore[import-not-found]
from openpyxl.workbook.workbook import Workbook  # type: ignore[import-not-found]
from openpyxl.worksheet.worksheet import Worksheet  # type: ignore[import-not-found]

from app.modules.ingestion.extractors.base import (
    DocumentExtractor,
    ExtractedDocument,
    ExtractedPage,
    ExtractedTable,
    ExtractionError,
)
from app.modules.ingestion.models.document import DocumentFormat

logger = logging.getLogger("circuit.ingestion.extractors.xlsx")


class XlsxExtractor(DocumentExtractor):
    """Extracts sheets, cells, formulas and structure from XLSX workbooks without evaluating formulas."""

    supported_format = DocumentFormat.XLSX

    def extract(
        self,
        document_id: UUID,
        storage_key: str,
        storage,
    ) -> ExtractedDocument:
        try:
            with storage.open(storage_key) as stream:
                xlsx_bytes = stream.read()
        except Exception as exc:
            raise ExtractionError(
                f"Could not read stored XLSX document {document_id}: {exc}"
            ) from exc

        import io

        try:
            workbook: Workbook = load_workbook(
                io.BytesIO(xlsx_bytes), data_only=False, keep_links=False
            )
        except Exception as exc:
            raise ExtractionError(
                f"XLSX document {document_id} is not a valid XLSX: {exc}"
            ) from exc

        try:
            pages: list[ExtractedPage] = []
            tables: list[ExtractedTable] = []
            sheet_summaries: list[dict[str, Any]] = []

            page_number = 1
            for sheet_name in workbook.sheetnames:
                worksheet: Worksheet = workbook[sheet_name]
                sheet_text_parts: list[str] = []
                rows: list[dict[str, str]] = []
                headers: list[str] = []
                max_row = worksheet.max_row or 0
                max_col = worksheet.max_column or 0

                # First non-empty row treated as header when it looks like labels.
                header_row_index = None
                for row in worksheet.iter_rows(min_row=1, max_row=min(5, max_row)):
                    values = [
                        "" if cell.value is None else str(cell.value) for cell in row
                    ]
                    if any(v.strip() for v in values):
                        header_row_index = row[0].row
                        headers = values
                        break

                data_start = (header_row_index or 1) + 1
                for row in worksheet.iter_rows(
                    min_row=data_start, max_row=max_row, max_col=max_col
                ):
                    row_dict: dict[str, str] = {}
                    text_parts: list[str] = []
                    for i, cell in enumerate(row):
                        column_letter = cell.column_letter
                        cell_reference = f"{sheet_name}!{column_letter}{cell.row}"
                        header_name = headers[i] if i < len(headers) else column_letter
                        value = cell.value
                        raw_value = "" if value is None else str(value)
                        row_dict[header_name] = raw_value
                        text_parts.append(f"{cell_reference}={raw_value}")
                        # record formula separately is handled via raw_value (data_only=False gives formula)
                    rows.append(row_dict)
                    sheet_text_parts.append(" | ".join(text_parts))

                table = ExtractedTable(
                    table_id=f"xlsx_{sheet_name.replace(' ', '_')}_table_1",
                    page_number=page_number,
                    headers=headers,
                    rows=rows,
                    caption=None,
                    source="native",
                )
                tables.append(table)

                sheet_text = "\n".join(sheet_text_parts)
                pages.append(
                    ExtractedPage(
                        page_number=page_number,
                        text=sheet_text.strip(),
                        blocks=[
                            {
                                "block_no": index,
                                "type": "sheet_row",
                                "sheet": sheet_name,
                                "text": row_text,
                            }
                            for index, row_text in enumerate(sheet_text_parts)
                        ],
                        source="native",
                    )
                )

                sheet_summaries.append(
                    {
                        "sheet_name": sheet_name,
                        "max_row": max_row,
                        "max_column": max_col,
                        "headers": headers,
                        "row_count": len(rows),
                    }
                )
                page_number += 1

            workbook_metadata = {
                "sheet_count": len(workbook.sheetnames),
                "sheet_names": list(workbook.sheetnames),
                "sheets": sheet_summaries,
            }
            if workbook.properties.title:
                workbook_metadata["title"] = workbook.properties.title
            if workbook.properties.creator:
                workbook_metadata["creator"] = workbook.properties.creator

            return ExtractedDocument(
                document_id=document_id,
                document_format=DocumentFormat.XLSX,
                pages=pages,
                tables=tables,
                metadata=workbook_metadata,
                total_pages=len(workbook.sheetnames),
                has_scanned_pages=False,
            )
        finally:
            workbook.close()

    @staticmethod
    def _cell_reference(worksheet: Worksheet, cell) -> str:
        return f"{worksheet.title}!{cell.column_letter}{cell.row}"
