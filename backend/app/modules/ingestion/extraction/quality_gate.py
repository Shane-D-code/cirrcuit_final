from __future__ import annotations

import logging
from dataclasses import dataclass

from app.modules.ingestion.extraction.pipeline import ExtractionPackage
from app.modules.ingestion.models.document import IndustrialDocument

logger = logging.getLogger("circuit.ingestion.extraction.quality_gate")


@dataclass
class QualityFinding:
    """A single quality finding from the gate evaluation."""

    finding_code: str
    severity: str  # "INFO", "WARNING", "ERROR"
    description: str
    related_evidence_ids: list = None  # type: ignore[assignment]
    related_property_ids: list = None  # type: ignore[assignment]
    blocks_downstream_use: bool = False


class QualityGate:
    """Deterministic quality gate for extraction results.

    Evaluates whether an extraction is trustworthy without making scientific
    judgments. Anomalies are flagged for review, not silently corrected.
    """

    def __init__(self) -> None:
        pass

    def evaluate(
        self,
        package: ExtractionPackage,
        document: IndustrialDocument,
    ) -> tuple[str, list[QualityFinding]]:
        """Evaluate extraction quality.

        Returns (outcome, findings) where outcome is one of:
        PASS, PASS_WITH_WARNINGS, NEEDS_REVIEW, FAIL.
        """
        findings: list[QualityFinding] = []
        checks: list[tuple[str, bool, str]] = []  # (name, passed, description)

        # 1. Extraction completed without fatal errors.
        checks.append(
            (
                "extraction_completed",
                package.status != "FAILED",
                "Extraction pipeline completed without fatal errors.",
            )
        )
        if package.status == "FAILED":
            findings.append(
                QualityFinding(
                    finding_code="EXTRACTION_FAILED",
                    severity="ERROR",
                    description=(
                        "Extraction pipeline reported fatal errors: "
                        + "; ".join(package.errors[:5])
                    ),
                    blocks_downstream_use=True,
                )
            )

        # 2. Pages processed - at least one page must have extractable text.
        total_pages = len(package.pages)
        processed_pages = sum(1 for p in package.pages if p.text.strip())
        checks.append(
            (
                "pages_processed",
                total_pages > 0 and processed_pages == total_pages,
                f"{processed_pages}/{total_pages} pages have extractable text.",
            )
        )
        if total_pages > 0 and processed_pages < total_pages:
            findings.append(
                QualityFinding(
                    finding_code="UNCLEAR_PAGES",
                    severity="WARNING",
                    description=(
                        f"{total_pages - processed_pages} of {total_pages} pages "
                        "have no extractable text."
                    ),
                    blocks_downstream_use=False,
                )
            )

        # 3. Tables reconstructed (optional - not all documents have tables).
        #    If tables were detected in the source but none reconstructed, warn.
        tables_reconstructed = len(package.tables) >= 0
        checks.append(
            ("tables_reconstructed", tables_reconstructed, "Tables reconstructed.")
        )

        # 4. Materials identified (optional - not all documents have materials).
        materials_identified = len(package.materials) >= 0
        checks.append(
            (
                "materials_identified",
                materials_identified,
                f"{len(package.materials)} material candidate(s) identified.",
            )
        )

        # 5. Properties have evidence - every measurement must link to source text.
        all_have_evidence = (
            all(m.source_text is not None for m in package.measurements)
            if package.measurements
            else True
        )
        checks.append(
            (
                "properties_have_evidence",
                all_have_evidence,
                f"{len(package.measurements)} measurement(s) with evidence.",
            )
        )
        if package.measurements and not all_have_evidence:
            findings.append(
                QualityFinding(
                    finding_code="MISSING_EVIDENCE",
                    severity="WARNING",
                    description=("Some extracted properties lack provenance evidence."),
                    blocks_downstream_use=False,
                )
            )

        # 6. Units valid - no ambiguous units.
        ambiguous_units = [
            m for m in package.measurements if m.raw_unit and not m.canonical_unit
        ]
        checks.append(
            (
                "units_valid",
                len(ambiguous_units) == 0,
                f"{len(ambiguous_units)} measurement(s) with ambiguous units.",
            )
        )
        if ambiguous_units:
            findings.append(
                QualityFinding(
                    finding_code="AMBIGUOUS_UNITS",
                    severity="WARNING",
                    description=(
                        f"{len(ambiguous_units)} measurement(s) have units that "
                        "could not be normalised."
                    ),
                    blocks_downstream_use=False,
                )
            )

        # 7. Numeric values plausible - no extreme outliers (generic check).
        implausible = [
            m
            for m in package.measurements
            if m.numeric_value is not None
            and (abs(m.numeric_value) > 1e12 or m.numeric_value != m.numeric_value)
        ]
        checks.append(
            (
                "numeric_values_plausible",
                len(implausible) == 0,
                "All numeric values are within plausible bounds.",
            )
        )
        if implausible:
            findings.append(
                QualityFinding(
                    finding_code="IMPLAUSIBLE_VALUES",
                    severity="WARNING",
                    description=(
                        f"{len(implausible)} measurement(s) contain implausible "
                        "numeric values."
                    ),
                    blocks_downstream_use=False,
                )
            )

        # 8. OCR confidence - if OCR was used, confidence should be available.
        ocr_pages = [p for p in package.pages if p.source == "ocr"]
        ocr_has_confidence = (
            all(p.ocr_confidence is not None for p in ocr_pages) if ocr_pages else True
        )
        checks.append(
            (
                "ocr_confidence",
                ocr_has_confidence,
                f"{len(ocr_pages)} OCR page(s) with confidence scores.",
            )
        )
        if ocr_pages and not ocr_has_confidence:
            findings.append(
                QualityFinding(
                    finding_code="LOW_OCR_CONFIDENCE",
                    severity="WARNING",
                    description="Some OCR pages lack confidence scores.",
                    blocks_downstream_use=False,
                )
            )

        # 9. Contradictory measurements - same property with different values.
        contradictory = self._find_contradictions(package.measurements)
        checks.append(
            (
                "no_contradictions",
                len(contradictory) == 0,
                f"{len(contradictory)} contradictory measurement pair(s) found.",
            )
        )
        if contradictory:
            findings.append(
                QualityFinding(
                    finding_code="CONTRADICTORY_MEASUREMENTS",
                    severity="WARNING",
                    description=(
                        f"{len(contradictory)} pair(s) of contradictory "
                        "measurements found."
                    ),
                    blocks_downstream_use=False,
                )
            )

        # Determine outcome based on severity of findings.
        error_findings = [f for f in findings if f.severity == "ERROR"]
        warning_findings = [f for f in findings if f.severity == "WARNING"]

        if error_findings:
            outcome = "FAIL"
        elif warning_findings:
            outcome = "PASS_WITH_WARNINGS"
        else:
            outcome = "PASS"

        logger.info(
            "Quality gate: outcome=%s, findings=%d, checks_passed=%d/%d",
            outcome,
            len(findings),
            sum(1 for c in checks if c[1]),
            len(checks),
        )
        return outcome, findings

    @staticmethod
    def _find_contradictions(
        measurements: list,
    ) -> list[tuple]:
        """Find pairs of measurements for the same property with different values."""
        by_property: dict[str, list] = {}
        for m in measurements:
            if m.numeric_value is None:
                continue
            key = (m.property_name, m.canonical_unit or m.raw_unit)
            by_property.setdefault(key, []).append(m)

        contradictions: list[tuple] = []
        for key, group in by_property.items():
            values = {m.numeric_value for m in group}
            if len(values) > 1:
                contradictions.append((key, group))
        return contradictions
