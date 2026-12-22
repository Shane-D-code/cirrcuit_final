from __future__ import annotations

import logging
from dataclasses import dataclass

from app.modules.ingestion.models.extraction import EvidenceType

logger = logging.getLogger("circuit.ingestion.extraction.evidence_validator")


@dataclass
class EvidenceValidationResult:
    is_verified: bool
    reason: str
    evidence_type: EvidenceType | None
    quality_score: float


class EvidenceValidator:
    """Validates that an extracted property has traceable provenance.

    An extraction is considered verified only when it links to a specific
    source location (page, table cell, spreadsheet cell, or text span).
    """

    def validate(
        self,
        *,
        evidence_type: EvidenceType | None,
        page_number: int | None,
        cell_reference: str | None,
        source_text: str | None,
        table_identifier: str | None,
    ) -> EvidenceValidationResult:
        if evidence_type is None:
            return EvidenceValidationResult(
                is_verified=False,
                reason="No evidence type recorded",
                evidence_type=None,
                quality_score=0.0,
            )

        if source_text is None or not source_text.strip():
            return EvidenceValidationResult(
                is_verified=False,
                reason="No source text captured",
                evidence_type=evidence_type,
                quality_score=0.1,
            )

        has_location = (
            page_number is not None
            or cell_reference is not None
            or table_identifier is not None
        )
        if not has_location:
            return EvidenceValidationResult(
                is_verified=False,
                reason="Source text captured but no page/table/cell location",
                evidence_type=evidence_type,
                quality_score=0.3,
            )

        return EvidenceValidationResult(
            is_verified=True,
            reason="Provenance established",
            evidence_type=evidence_type,
            quality_score=0.8,
        )

    def evidence_type_for(self, source: str) -> EvidenceType:
        mapping = {
            "native": EvidenceType.TEXT,
            "ocr": EvidenceType.OCR_TEXT,
            "table": EvidenceType.TABLE_CELL,
            "spreadsheet": EvidenceType.SPREADSHEET_CELL,
            "csv": EvidenceType.CSV_FIELD,
        }
        return mapping.get(source, EvidenceType.TEXT)
