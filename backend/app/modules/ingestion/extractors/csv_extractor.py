from __future__ import annotations

import csv
import io
import logging
from uuid import UUID

from app.modules.ingestion.extractors.base import (
    DocumentExtractor,
    ExtractedDocument,
    ExtractedPage,
    ExtractedTable,
    ExtractionError,
)
from app.modules.ingestion.models.document import DocumentFormat

logger = logging.getLogger("circuit.ingestion.extractors.csv")

_MAX_CSV_ROWS = 100_000
_MAX_CSV_COLUMNS = 256
_MAX_CSV_FIELD_CHARS = 1_000_000


class CsvExtractor(DocumentExtractor):
    """Extracts rows, headers, delimiter and encoding from CSV datasets."""

    supported_format = DocumentFormat.CSV

    def extract(
        self,
        document_id: UUID,
        storage_key: str,
        storage,
    ) -> ExtractedDocument:
        try:
            with storage.open(storage_key) as stream:
                raw_bytes = stream.read()
        except Exception as exc:
            raise ExtractionError(
                f"Could not read stored CSV document {document_id}: {exc}"
            ) from exc

        encoding = self._detect_encoding(raw_bytes)
        text = raw_bytes.decode(encoding)

        try:
            dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|")
            delimiter = dialect.delimiter
        except csv.Error:
            delimiter = ","
            logger.debug(
                "CSV delimiter sniff failed for %s; defaulting to comma", document_id
            )

        try:
            reader = csv.reader(io.StringIO(text), delimiter=delimiter)
            rows: list[list[str]] = []
            for row_index, row in enumerate(reader):
                if row_index >= _MAX_CSV_ROWS:
                    logger.warning(
                        "CSV %s truncated at %s rows", document_id, _MAX_CSV_ROWS
                    )
                    break
                if len(row) > _MAX_CSV_COLUMNS:
                    row = row[:_MAX_CSV_COLUMNS]
                rows.append(row)
        except csv.Error as exc:
            raise ExtractionError(
                f"CSV document {document_id} is malformed: {exc}"
            ) from exc

        if not rows:
            raise ExtractionError(f"CSV document {document_id} contains no data.")

        headers = rows[0]
        data_rows = rows[1:]

        page_text_parts: list[str] = []
        table_rows: list[dict[str, str]] = []
        for row_index, row in enumerate(data_rows, start=2):
            row_dict: dict[str, str] = {}
            text_parts: list[str] = []
            for i, cell in enumerate(row):
                header = headers[i] if i < len(headers) else f"col_{i}"
                row_dict[header] = cell
                text_parts.append(f"{header}={cell}")
            table_rows.append(row_dict)
            page_text_parts.append(" | ".join(text_parts))

        table = ExtractedTable(
            table_id="csv_table_1",
            page_number=1,
            headers=headers,
            rows=table_rows,
            source="native",
        )

        page = ExtractedPage(
            page_number=1,
            text="\n".join(page_text_parts),
            blocks=[
                {
                    "block_no": index,
                    "type": "csv_row",
                    "row": row_number,
                    "text": row_text,
                }
                for index, (row_number, row_text) in enumerate(
                    zip(range(2, len(data_rows) + 2), page_text_parts), start=1
                )
            ],
            source="native",
        )

        metadata = {
            "encoding": encoding,
            "delimiter": delimiter,
            "header_count": len(headers),
            "headers": headers,
            "data_row_count": len(data_rows),
            "total_row_count": len(rows),
        }

        return ExtractedDocument(
            document_id=document_id,
            document_format=DocumentFormat.CSV,
            pages=[page],
            tables=[table],
            metadata=metadata,
            total_pages=1,
            has_scanned_pages=False,
        )

    @staticmethod
    def _detect_encoding(raw_bytes: bytes) -> str:
        if raw_bytes.startswith(b"\xef\xbb\xbf"):
            return "utf-8-sig"
        if raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")):
            return "utf-16"
        try:
            raw_bytes.decode("utf-8")
            return "utf-8"
        except UnicodeDecodeError:
            return "latin-1"
