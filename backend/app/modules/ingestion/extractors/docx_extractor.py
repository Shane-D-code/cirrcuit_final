from __future__ import annotations

import logging
from uuid import UUID

from docx import Document as DocxDocument  # type: ignore[import-not-found]
from docx.table import Table as DocxTable  # type: ignore[import-not-found]
from docx.text.paragraph import Paragraph  # type: ignore[import-not-found]

from app.modules.ingestion.extractors.base import (
    DocumentExtractor,
    ExtractedDocument,
    ExtractedPage,
    ExtractedTable,
    ExtractionError,
)
from app.modules.ingestion.models.document import DocumentFormat

logger = logging.getLogger("circuit.ingestion.extractors.docx")


class DocxExtractor(DocumentExtractor):
    """Extracts paragraphs, headings, tables and document properties from DOCX files."""

    supported_format = DocumentFormat.DOCX

    def extract(
        self,
        document_id: UUID,
        storage_key: str,
        storage,
    ) -> ExtractedDocument:
        try:
            with storage.open(storage_key) as stream:
                docx_bytes = stream.read()
        except Exception as exc:
            raise ExtractionError(
                f"Could not read stored DOCX document {document_id}: {exc}"
            ) from exc

        import io

        try:
            doc = DocxDocument(io.BytesIO(docx_bytes))
        except Exception as exc:
            raise ExtractionError(
                f"DOCX document {document_id} is not a valid DOCX: {exc}"
            ) from exc

        try:
            full_text_parts: list[str] = []
            pages: list[ExtractedPage] = []
            tables: list[ExtractedTable] = []

            # DOCX is flow content; we treat the whole document as one logical page.
            page_number = 1
            block_index = 0

            body = doc.element.body
            for child in body.iterchildren():
                tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag

                if tag == "p":
                    paragraph = Paragraph(child, doc)
                    text = paragraph.text
                    style_name = paragraph.style.name if paragraph.style else ""
                    full_text_parts.append(text)
                    blocks = [
                        {
                            "block_no": block_index,
                            "type": "paragraph",
                            "style": style_name,
                            "text": text,
                        }
                    ]
                    block_index += 1
                    pages.append(
                        ExtractedPage(
                            page_number=page_number,
                            text=text.strip(),
                            blocks=blocks,
                            source="native",
                        )
                    )
                    page_number += 1

                elif tag == "tbl":
                    table = DocxTable(child, doc)
                    table_obj = self._extract_docx_table(table, block_index)
                    tables.append(table_obj)
                    block_index += 1

            core_properties = doc.core_properties
            metadata = {
                "title": core_properties.title or None,
                "author": core_properties.author or None,
                "subject": core_properties.subject or None,
                "creator": core_properties.author or None,
                "created": str(core_properties.created)
                if core_properties.created
                else None,
                "modified": str(core_properties.modified)
                if core_properties.modified
                else None,
                "paragraph_count": len(doc.paragraphs),
                "table_count": len(doc.tables),
            }

            return ExtractedDocument(
                document_id=document_id,
                document_format=DocumentFormat.DOCX,
                pages=pages,
                tables=tables,
                metadata=metadata,
                total_pages=max(1, page_number - 1),
                has_scanned_pages=False,
            )
        finally:
            # python-docx holds no file handle; nothing to close explicitly.
            pass

    @staticmethod
    def _extract_docx_table(table: DocxTable, block_no: int) -> ExtractedTable:
        headers: list[str] = []
        rows: list[dict[str, str]] = []

        for row_index, row in enumerate(table.rows):
            cells = [cell.text.strip() for cell in row.cells]
            if row_index == 0:
                headers = cells
            else:
                if headers:
                    row_dict = {
                        headers[i] if i < len(headers) else f"col_{i}": cell
                        for i, cell in enumerate(cells)
                    }
                else:
                    row_dict = {f"col_{i}": cell for i, cell in enumerate(cells)}
                rows.append(row_dict)

        caption = ""
        try:
            tbl_element = table._tbl
            for desc in tbl_element.iter():
                tag = desc.tag.split("}")[-1] if "}" in desc.tag else desc.tag
                if tag == "tblCaption":
                    caption = desc.text.strip() or ""
                    break
        except Exception as exc:  # noqa: BLE001 - caption is best-effort
            logger.debug("Failed to read table caption: %s", exc)

        return ExtractedTable(
            table_id=f"docx_table_{block_no}",
            page_number=None,
            headers=headers,
            rows=rows,
            caption=caption or None,
            source="native",
        )
