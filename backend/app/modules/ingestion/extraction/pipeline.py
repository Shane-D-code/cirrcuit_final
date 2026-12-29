from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from app.modules.ingestion.extraction.evidence_validator import EvidenceValidator
from app.modules.ingestion.extraction.semantic_extractor import (
    ExtractedMeasurement,
    MaterialCandidate,
    SemanticExtractor,
)
from app.modules.ingestion.extraction.table_reconstructor import (
    TableReconstructor,
)
from app.modules.ingestion.extraction.text_normalizer import normalise_text
from app.modules.ingestion.extractors.base import (
    ExtractionDependencyError,
    ExtractionError,
)
from app.modules.ingestion.extractors.router import ExtractorRouter
from app.modules.ingestion.models.document import DocumentFormat

logger = logging.getLogger("circuit.ingestion.extraction.pipeline")

_EXTRACTION_VERSION = "0.1.0"
_EXTRACTOR_VERSION = "0.1.0"


@dataclass
class PageExtraction:
    page_number: int
    text: str
    is_scanned: bool
    source: str
    ocr_confidence: float | None = None


@dataclass
class PipelineTable:
    table_id: str
    page_number: int | None
    headers: list[str]
    rows: list[dict[str, str]]
    source: str = "native"


@dataclass
class ExtractionPackage:
    """The fully processed extraction result, ready for persistence."""

    document_id: UUID
    document_format: DocumentFormat
    pages: list[PageExtraction] = field(default_factory=list)
    tables: list[PipelineTable] = field(default_factory=list)
    materials: list[MaterialCandidate] = field(default_factory=list)
    measurements: list[ExtractedMeasurement] = field(default_factory=list)
    full_text: str = ""
    extractor_version: str = _EXTRACTOR_VERSION
    extraction_version: str = _EXTRACTION_VERSION
    has_scanned_pages: bool = False
    ocr_available: bool = False
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        if self.errors:
            return "FAILED"
        if self.warnings:
            return "PARTIAL"
        return "COMPLETED"


class ExtractionPipeline:
    """Runs the deterministic extraction pipeline over a stored document."""

    def __init__(self, router: ExtractorRouter | None = None) -> None:
        self._router = router or ExtractorRouter()
        self._table_reconstructor = TableReconstructor()
        self._semantic_extractor = SemanticExtractor()
        self._evidence_validator = EvidenceValidator()

    def run(
        self,
        document_id: UUID,
        document_format: DocumentFormat,
        storage_key: str,
        storage,
        force_ocr: bool = False,
    ) -> ExtractionPackage:
        """Run the full pipeline. Each stage is also available individually for
        stage-by-stage orchestration."""

        package = ExtractionPackage(
            document_id=document_id,
            document_format=document_format,
            ocr_available=self._router.is_ocr_available(),
        )

        # Stage 1: Format extraction.
        try:
            document = self.extract_format(
                document_id, document_format, storage_key, storage
            )
        except ExtractionError as exc:
            package.errors.append(str(exc))
            return package
        if document is None:
            package.errors.append("format_extraction_failed")
            return package
        package.full_text = document.full_text
        package.has_scanned_pages = document.has_scanned_pages
        package.warnings.extend(document.metadata.get("warnings", []) or [])

        # Stage 2: Page-level representation.
        for page in document.pages:
            package.pages.append(
                PageExtraction(
                    page_number=page.page_number,
                    text=page.text,
                    is_scanned=page.is_scanned,
                    source=page.source,
                    ocr_confidence=page.ocr_confidence,
                )
            )

        # Stage 3: Table reconstruction.
        package.tables = self.reconstruct_tables(document.tables)

        # Stage 4: OCR fallback for scanned pages.
        self.apply_ocr_fallback(package, document_id, storage_key, storage, force_ocr)

        # Stage 5: Semantic extraction.
        self.extract_semantic(package)

        # 6. Evidence validation is already applied inside the semantic extractor
        #    and unit normalisation inside parse_measurement.

        logger.info(
            "Extraction pipeline complete for %s: %d pages, %d tables, %d materials, %d measurements",
            document_id,
            len(package.pages),
            len(package.tables),
            len(package.materials),
            len(package.measurements),
        )
        return package

    def extract_format(
        self,
        document_id: UUID,
        document_format: DocumentFormat,
        storage_key: str,
        storage,
    ):
        """Stage 1: Extract raw document content using the format-specific extractor."""
        extractor = self._router.get_extractor(document_format)
        return extractor.extract(document_id, storage_key, storage)

    def reconstruct_tables(self, tables) -> list[PipelineTable]:
        """Stage 3: Reconstruct raw extractor tables into a consistent structure."""
        reconstructed: list[PipelineTable] = []
        for table in tables:
            rec = self._table_reconstructor.reconstruct(table)
            reconstructed.append(
                PipelineTable(
                    table_id=rec.table_id,
                    page_number=rec.page_number,
                    headers=rec.headers,
                    rows=rec.rows,
                    source=rec.source,
                )
            )
        return reconstructed

    def apply_ocr_fallback(
        self,
        package: ExtractionPackage,
        document_id: UUID,
        storage_key: str,
        storage,
        force_ocr: bool = False,
    ) -> None:
        """Stage 4: OCR fallback for scanned pages."""
        scanned_pages = [p.page_number for p in package.pages if p.is_scanned]
        if not scanned_pages:
            return
        if not self._router.is_ocr_available():
            package.warnings.append(
                f"Scanned pages detected ({scanned_pages}) but OCR is unavailable."
            )
            return
        if not force_ocr and not package.has_scanned_pages:
            return
        try:
            ocr_document = self._router.get_ocr().extract(
                document_id, storage_key, storage, pages_to_ocr=scanned_pages
            )
            for ocr_page in ocr_document.pages:
                existing = next(
                    (p for p in package.pages if p.page_number == ocr_page.page_number),
                    None,
                )
                if existing is not None:
                    existing.text = ocr_page.text or existing.text
                    existing.source = "ocr"
                    existing.ocr_confidence = ocr_page.ocr_confidence
        except ExtractionDependencyError as exc:
            package.warnings.append(str(exc))
        except ExtractionError as exc:
            package.warnings.append(f"OCR fallback failed: {exc}")

    def extract_semantic(self, package: ExtractionPackage) -> None:
        """Stage 5: Semantic extraction over normalised text."""
        # OCR fallback updates the page representations after format extraction.
        # Rebuild the semantic input from those pages so scanned PDFs are not
        # silently treated as empty documents (the native extractor's
        # ``full_text`` is empty for image-only PDFs).
        package.full_text = "\n\n".join(
            page.text for page in package.pages if page.text.strip()
        )
        normalised = normalise_text(package.full_text)
        semantic_result = self._semantic_extractor.extract(
            normalised.normalised,
            [{"page_number": p.page_number, "text": p.text} for p in package.pages],
            [
                {"table_id": t.table_id, "page_number": t.page_number, "rows": t.rows}
                for t in package.tables
            ],
        )
        package.materials = semantic_result.materials
        package.measurements = semantic_result.measurements

        # 7. Evidence validation: mark measurements lacking provenance.
        for measurement in package.measurements:
            validation = self._evidence_validator.validate(
                evidence_type=self._evidence_validator.evidence_type_for(
                    measurement.table_identifier and "table" or "text"
                ),
                page_number=measurement.page_number,
                cell_reference=measurement.table_identifier,
                source_text=measurement.source_text,
                table_identifier=measurement.table_identifier,
            )
            if not validation.is_verified:
                measurement.confidence = min(
                    measurement.confidence or 0.0, validation.quality_score
                )

    def package_to_dict(self, package: ExtractionPackage) -> dict[str, Any]:
        return {
            "document_id": str(package.document_id),
            "document_format": package.document_format.value,
            "status": package.status,
            "extractor_version": package.extractor_version,
            "extraction_version": package.extraction_version,
            "pages": [
                {
                    "page_number": p.page_number,
                    "text": p.text,
                    "is_scanned": p.is_scanned,
                    "source": p.source,
                    "ocr_confidence": p.ocr_confidence,
                }
                for p in package.pages
            ],
            "tables": [
                {
                    "table_id": t.table_id,
                    "page_number": t.page_number,
                    "headers": t.headers,
                    "rows": t.rows,
                    "source": t.source,
                }
                for t in package.tables
            ],
            "materials": [
                {
                    "name": m.name,
                    "canonical_name": m.canonical_name,
                    "category_candidate": m.category_candidate,
                    "source_text": m.source_text,
                    "page_number": m.page_number,
                    "confidence": m.confidence,
                }
                for m in package.materials
            ],
            "measurements": [
                {
                    "property_name": m.property_name,
                    "canonical_property": m.canonical_property,
                    "raw_value": m.raw_value,
                    "numeric_value": m.numeric_value,
                    "raw_unit": m.raw_unit,
                    "canonical_unit": m.canonical_unit,
                    "normalised_value": m.normalised_value,
                    "measurement_basis": m.measurement_basis,
                    "source_text": m.source_text,
                    "page_number": m.page_number,
                    "table_identifier": m.table_identifier,
                    "confidence": m.confidence,
                }
                for m in package.measurements
            ],
            "full_text": package.full_text,
            "has_scanned_pages": package.has_scanned_pages,
            "ocr_available": package.ocr_available,
            "warnings": package.warnings,
            "errors": package.errors,
        }
