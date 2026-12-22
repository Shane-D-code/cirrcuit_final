from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ConfidenceDimensions:
    ocr_confidence: float | None = None
    parsing_confidence: float | None = None
    semantic_confidence: float | None = None
    evidence_quality: float | None = None

    def overall(self) -> float | None:
        """Simple average of available dimensions. Not statistically calibrated."""
        values = [
            v
            for v in (
                self.ocr_confidence,
                self.parsing_confidence,
                self.semantic_confidence,
                self.evidence_quality,
            )
            if v is not None
        ]
        if not values:
            return None
        return round(sum(values) / len(values), 3)


def extraction_state_from_confidence(overall: float | None) -> str:
    """Map a confidence value to an extraction state label.

    These are deterministic thresholds, not calibrated scores.
    """
    if overall is None:
        return "UNVERIFIED"
    if overall >= 0.8:
        return "EXTRACTED"
    if overall >= 0.5:
        return "AMBIGUOUS"
    return "REJECTED"
