from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

try:
    import pymupdf as fitz  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - fallback for older PyMuPDF
    import fitz  # type: ignore[import-not-found]

from app.modules.ingestion.extractors.base import (
    DocumentExtractor,
    ExtractedDocument,
    ExtractedPage,
    ExtractedTable,
    ExtractionError,
)
from app.modules.ingestion.models.document import DocumentFormat

logger = logging.getLogger("circuit.ingestion.extractors.pdf")


class PdfExtractor(DocumentExtractor):
    """Extracts text, blocks, tables and page metadata from PDF documents using PyMuPDF."""

    supported_format = DocumentFormat.PDF

    def extract(
        self,
        document_id: UUID,
        storage_key: str,
        storage,
    ) -> ExtractedDocument:
        try:
            with storage.open(storage_key) as stream:
                pdf_bytes = stream.read()
        except Exception as exc:
            raise ExtractionError(
                f"Could not read stored PDF document {document_id}: {exc}"
            ) from exc

        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        except Exception as exc:
            raise ExtractionError(
                f"PDF document {document_id} is not a valid PDF: {exc}"
            ) from exc

        try:
            pages: list[ExtractedPage] = []
            tables: list[ExtractedTable] = []

            metadata = doc.metadata or {}
            page_count = doc.page_count

            for page_index in range(page_count):
                page_number = page_index + 1
                page = doc[page_index]

                text = page.get_text("text") or ""
                blocks = self._extract_blocks(page)
                page_tables = self._extract_tables(page, page_number)
                tables.extend(page_tables)

                is_scanned = not text.strip() and len(blocks) == 0

                pages.append(
                    ExtractedPage(
                        page_number=page_number,
                        text=text.strip(),
                        blocks=blocks,
                        tables=[t for t in page_tables],
                        is_scanned=is_scanned,
                        source="native",
                    )
                )

            return ExtractedDocument(
                document_id=document_id,
                document_format=DocumentFormat.PDF,
                pages=pages,
                tables=tables,
                metadata={
                    "page_count": page_count,
                    "title": metadata.get("title"),
                    "author": metadata.get("author"),
                    "subject": metadata.get("subject"),
                    "creator": metadata.get("creator"),
                    "producer": metadata.get("producer"),
                    "creation_date": metadata.get("creationDate"),
                    "modification_date": metadata.get("modDate"),
                    "format": metadata.get("format"),
                },
                total_pages=page_count,
                has_scanned_pages=any(page.is_scanned for page in pages),
            )
        finally:
            doc.close()

    @staticmethod
    def _extract_blocks(page: fitz.Page) -> list[dict[str, Any]]:
        blocks: list[dict[str, Any]] = []
        try:
            for block in page.get_text("blocks") or []:
                x0, y0, x1, y1, block_text, block_no, block_type = block
                blocks.append(
                    {
                        "block_no": block_no,
                        "type": block_type,
                        "bounding_box": {
                            "x0": round(x0, 2),
                            "y0": round(y0, 2),
                            "x1": round(x1, 2),
                            "y1": round(y1, 2),
                        },
                        "text": block_text.strip(),
                    }
                )
        except Exception as exc:  # noqa: BLE001 - block extraction is best-effort
            logger.debug("Failed to extract blocks from page: %s", exc)
        return blocks

    @staticmethod
    def _extract_tables(page: fitz.Page, page_number: int) -> list[ExtractedTable]:
        tables: list[ExtractedTable] = []
        try:
            found_tables = page.find_tables()
        except Exception as exc:  # noqa: BLE001 - table extraction is best-effort
            logger.debug("Failed to find tables on page %s: %s", page_number, exc)
            return tables

        for table_index, table in enumerate(found_tables.tables or []):
            try:
                header_row = table.header.names if table.header else []
                rows: list[dict[str, str]] = []
                for row in table.extract():
                    row_dict = {
                        str(header_row[i]) if i < len(header_row) else f"col_{i}": (
                            cell if cell is not None else ""
                        )
                        for i, cell in enumerate(row)
                    }
                    rows.append(row_dict)

            except Exception as exc:  # noqa: BLE001 - individual table is best-effort
                logger.debug(
                    "Failed to extract table %s on page %s: %s",
                    table_index,
                    page_number,
                    exc,
                )
                rows = []
                header_row = []

            tables.append(
                ExtractedTable(
                    table_id=f"page_{page_number}_table_{table_index}",
                    page_number=page_number,
                    headers=list(header_row),
                    rows=rows,
                    source="native",
                )
            )
        return tables


class PdfOcrFallbackExtractor(PdfExtractor):
    """PDF extractor that flags scanned pages for OCR fallback without performing OCR itself."""

    supported_format = DocumentFormat.PDF

    def extract(
        self,
        document_id: UUID,
        storage_key: str,
        storage,
    ) -> ExtractedDocument:
        document = super().extract(document_id, storage_key, storage)
        for page in document.pages:
            if page.is_scanned:
                page.source = "needs_ocr"
        document.has_scanned_pages = any(
            page.source == "needs_ocr" for page in document.pages
        )
        return document
