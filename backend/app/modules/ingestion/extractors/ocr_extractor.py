from __future__ import annotations

import logging
import shutil
from typing import Any
from uuid import UUID

import pytesseract  # type: ignore[import-not-found]
from PIL import Image  # type: ignore[import-not-found]

try:
    import pymupdf as fitz  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    import fitz  # type: ignore[import-not-found]

from app.modules.ingestion.extractors.base import (
    DocumentExtractor,
    ExtractedDocument,
    ExtractedPage,
    ExtractionDependencyError,
    ExtractionError,
)

logger = logging.getLogger("circuit.ingestion.extractors.ocr")

_OCR_CONFIG = "--psm 6"


class OcrExtractor(DocumentExtractor):
    """OCR fallback for scanned or image-heavy PDF pages using Tesseract.

    OCR is optional: if the Tesseract binary is unavailable, :meth:`extract`
    raises :class:`ExtractionDependencyError` and the caller preserves the
    original document rather than pretending OCR succeeded.
    """

    supported_format = None  # type: ignore[assignment] - OCR is a fallback, not a format

    def supports(self, document_format) -> bool:
        return False

    def is_available(self) -> bool:
        return shutil.which("tesseract") is not None

    def extract(
        self,
        document_id: UUID,
        storage_key: str,
        storage,
        pages_to_ocr: list[int] | None = None,
        dpi: int = 200,
    ) -> ExtractedDocument:
        """OCR the supplied page numbers (1-based) and return an ExtractedDocument.

        If ``pages_to_ocr`` is None, every page is OCRed. Callers should pass only
        the pages flagged as scanned to avoid re-OCRing natively extracted text.
        """
        if not self.is_available():
            raise ExtractionDependencyError(
                "Tesseract OCR binary is not available. Install tesseract to enable OCR fallback."
            )

        try:
            with storage.open(storage_key) as stream:
                pdf_bytes = stream.read()
        except Exception as exc:
            raise ExtractionError(
                f"Could not read stored document {document_id} for OCR: {exc}"
            ) from exc

        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        except Exception as exc:
            raise ExtractionError(
                f"Document {document_id} is not a valid PDF for OCR: {exc}"
            ) from exc

        try:
            total_pages = doc.page_count
            pages_to_ocr = pages_to_ocr or list(range(1, total_pages + 1))
            pages: list[ExtractedPage] = []

            for page_number in pages_to_ocr:
                if page_number < 1 or page_number > total_pages:
                    continue
                page = doc[page_number - 1]
                ocr_page = self._ocr_page(page, page_number, dpi)
                pages.append(ocr_page)

            return ExtractedDocument(
                document_id=document_id,
                document_format=None,  # type: ignore[arg-type] - OCR output is format-agnostic
                pages=pages,
                tables=[],
                metadata={
                    "ocr_engine": "tesseract",
                    "dpi": dpi,
                    "ocr_page_count": len(pages),
                },
                total_pages=total_pages,
                has_scanned_pages=True,
            )
        finally:
            doc.close()

    def _ocr_page(self, page: fitz.Page, page_number: int, dpi: int) -> ExtractedPage:
        # Render page to an image at the requested DPI.
        zoom = dpi / 72.0
        matrix = fitz.Matrix(zoom, zoom)
        pixmap = page.get_pixmap(matrix=matrix)
        image = Image.frombytes("RGB", [pixmap.width, pixmap.height], pixmap.samples)

        # Preprocessing: grayscale.
        grayscale = image.convert("L")

        try:
            data = pytesseract.image_to_data(
                grayscale, config=_OCR_CONFIG, output_type=pytesseract.Output.DICT
            )
        except Exception as exc:  # noqa: BLE001 - OCR failure on a page
            logger.warning("OCR failed for page %s: %s", page_number, exc)
            return ExtractedPage(
                page_number=page_number,
                text="",
                blocks=[],
                is_scanned=True,
                source="ocr_failed",
            )

        text_parts: list[str] = []
        blocks: list[dict[str, Any]] = []
        confidences: list[float] = []

        n_boxes = len(data.get("text", []))
        for i in range(n_boxes):
            word = (data["text"][i] or "").strip()
            if not word:
                continue
            try:
                conf = float(data["conf"][i])
            except (TypeError, ValueError):
                conf = 0.0
            confidences.append(conf)
            text_parts.append(word)
            blocks.append(
                {
                    "word": word,
                    "confidence": round(conf, 1),
                    "bounding_box": {
                        "x0": int(data["left"][i]),
                        "y0": int(data["top"][i]),
                        "x1": int(data["left"][i]) + int(data["width"][i]),
                        "y1": int(data["top"][i]) + int(data["height"][i]),
                    },
                    "block_no": int(data["block_num"][i]),
                    "line_no": int(data["line_num"][i]),
                    "word_no": int(data["word_num"][i]),
                }
            )

        avg_confidence = (
            round(sum(confidences) / len(confidences), 1) if confidences else None
        )

        return ExtractedPage(
            page_number=page_number,
            text=" ".join(text_parts),
            blocks=blocks,
            is_scanned=True,
            ocr_confidence=avg_confidence,
            source="ocr",
        )
