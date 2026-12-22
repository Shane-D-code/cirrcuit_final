from __future__ import annotations

from typing import Protocol

from app.modules.ingestion.extractors.base import (
    DocumentExtractor,
    ExtractionError,
)
from app.modules.ingestion.extractors.csv_extractor import CsvExtractor
from app.modules.ingestion.extractors.docx_extractor import DocxExtractor
from app.modules.ingestion.extractors.ocr_extractor import OcrExtractor
from app.modules.ingestion.extractors.pdf_extractor import (
    PdfExtractor,
)
from app.modules.ingestion.extractors.xlsx_extractor import XlsxExtractor
from app.modules.ingestion.models.document import DocumentFormat


class StorageLike(Protocol):
    def open(self, storage_key: str):
        """Return a readable binary stream for the stored object."""


class ExtractorRouter:
    """Maps document formats to their extractor and routes extraction requests."""

    def __init__(self) -> None:
        self._extractors: dict[DocumentFormat, DocumentExtractor] = {
            DocumentFormat.PDF: PdfExtractor(),
            DocumentFormat.DOCX: DocxExtractor(),
            DocumentFormat.XLSX: XlsxExtractor(),
            DocumentFormat.CSV: CsvExtractor(),
        }
        self._ocr = OcrExtractor()

    def get_extractor(self, document_format: DocumentFormat) -> DocumentExtractor:
        extractor = self._extractors.get(document_format)
        if extractor is None:
            raise ExtractionError(
                f"No extractor registered for format {document_format}"
            )
        return extractor

    def get_ocr(self) -> OcrExtractor:
        return self._ocr

    def is_ocr_available(self) -> bool:
        return self._ocr.is_available()
