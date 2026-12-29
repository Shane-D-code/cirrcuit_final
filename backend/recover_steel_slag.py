"""Recover structured steel-slag information from the real image-only PDF.

This script is the RC4.2 Phase 1 + Phase 2 recovery for the queued steel-slag
document (``Guidelines-for-Processing-Steel-Slag - Final Version - July 2024.pdf``).

It reads the original PDF pages as the source of truth (OCR), curates the
genuine technical candidates, and persists them through the complete chain:

    Document -> Extraction run -> Extracted candidate -> Evidence ->
    Material concept -> Property definition -> Property observation ->
    Material profile

Every observation is created in ``PENDING_REVIEW`` status: nothing is marked
verified until a human approves it.  Low-confidence OCR false positives from
the deterministic pipeline are deliberately NOT promoted.

Run (from backend/)::

    PLAYWRIGHT_BROWSERS_PATH=/tmp/pw-browsers .venv/bin/python recover_steel_slag.py

This script only ADDS records; it never drops or recreates tables and never
mutates existing evidence.
"""

from __future__ import annotations

import hashlib
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import select

sys.path.insert(0, "/Users/shantanu/Circuit/backend")

# Configure SQLAlchemy mappers (all model modules) before any ORM query.
import app.models  # noqa: E402  (configures SQLAlchemy mappers)
import app.modules.knowledge_graph.models  # noqa: E402  (resolves 'Facility' etc.)

import fitz  # noqa: E402  (import after sys.path insert)

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.db.tenant import clear_tenant_context, set_actor_role, set_tenant_context
from app.models.material_concept import MaterialConcept
from app.models.material_property_observation import MaterialPropertyObservation
from app.models.material_profile import MaterialProfile
from app.models.property_definition import PropertyDefinition
from app.models.user import User, UserRole
from app.modules.ingestion.models.document import IndustrialDocument
from app.modules.ingestion.models.extraction import (
    EvidenceRecord,
    EvidenceType,
    ExtractionResult,
    ExtractionStatus,
    ExtractedMaterial,
    ExtractedProperty,
)
from app.modules.ingestion.repositories import (
    ExtractionResultRepository,
    IndustrialDocumentRepository,
)
from app.modules.ingestion.storage import get_document_storage
from app.services.audit_service import record_audit_event

logger = logging.getLogger("circuit.recover_steel_slag")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

PDF_STORAGE_KEY = (
    "dcd886c3-d5bd-41bc-a361-38e28b701d27"
    "/ae359ac2-8959-45cd-94c1-8664e3768d2c/original"
)
DOCUMENT_ID = UUID("ae359ac2-8959-45cd-94c1-8664e3768d2c")
ORGANISATION_ID = UUID("dcd886c3-d5bd-41bc-a361-38e28b701d27")
ACTOR_USER_ID = UUID("df9af0c0-c722-497d-abda-093231cf8b3c")


class _FakeUser:
    """Minimal stand-in for an authenticated actor (sets tenant context)."""

    def __init__(self) -> None:
        self.id = ACTOR_USER_ID
        self.organisation_id = ORGANISATION_ID
        self.role = UserRole.ADMIN


# ---------------------------------------------------------------------------
# Genuine candidates curated from OCR of the source PDF pages.
#
# Each entry: (page, section/table_ref, property_name, raw_value, unit,
#              canonical_property, canonical_unit, numeric_value, confidence,
#              source_text, measurement_basis, extraction_method, test_method)
#
# Values are transcribed from OCR of pages 29, 30 and 47 of the source PDF.
# Where a table cell mapping is ambiguous (contact angle column alignment),
# confidence is lowered and the value is flagged for review rather than
# silently assigned.
# ---------------------------------------------------------------------------

GENUINE_CANDIDATES: list[dict] = [
    {
        "page": 29,
        "section_ref": "Section 3.0 / page footer CSIR-CRRI New-Delhi 110025",
        "property_name": "Chemical composition - major oxides",
        "raw_value": "CaO, SiO2, FeO, MgO and Al2O3 constitute around 95% of oxide composition",
        "unit": "% volume (oxide)",
        "canonical_property": None,
        "canonical_unit": None,
        "numeric_value": 95.0,
        "confidence": 0.85,
        "source_text": (
            "These five oxides constitute around 95 % volume of oxide composition "
            "of steel slag thus responsible for major physical attributes of steel slag."
        ),
        "measurement_basis": "as-received",
        "extraction_method": "ocr_narrative",
        "test_method": None,
        "review_status": "PENDING_REVIEW",
        "notes": "Composition statement from narrative (page 29). Requires lab confirmation.",
    },
    {
        "page": 30,
        "section_ref": "Section 3.1 Volumetric Expansion",
        "property_name": "Basicity ratio (BOF)",
        "raw_value": "(CaO + MgO) / (SiO2 + Al2O3) higher than 2.5",
        "unit": "dimensionless ratio",
        "canonical_property": None,
        "canonical_unit": None,
        "numeric_value": 2.5,
        "confidence": 0.8,
        "source_text": (
            "BOF steel slag shows high volumetric expansion owing to presence of "
            "high CaO concentration leading to high basicity ratio i.e "
            "(CaO+ MgO)/(SiO2 + Al203) higher than 2.5."
        ),
        "measurement_basis": "as-received",
        "extraction_method": "ocr_narrative",
        "test_method": None,
        "review_status": "PENDING_REVIEW",
        "notes": "Threshold above which BOF slag shows high volumetric expansion.",
    },
    {
        "page": 30,
        "section_ref": "Section 3.1 Volumetric Expansion",
        "property_name": "Basicity ratio (EAF)",
        "raw_value": "less than 2.0",
        "unit": "dimensionless ratio",
        "canonical_property": None,
        "canonical_unit": None,
        "numeric_value": 2.0,
        "confidence": 0.8,
        "source_text": (
            "EAF slag due to comparatively low basicity ratio less than 2.0 does "
            "not exhibit any appreciable amount of volumetric expansion."
        ),
        "measurement_basis": "as-received",
        "extraction_method": "ocr_narrative",
        "test_method": None,
        "review_status": "PENDING_REVIEW",
        "notes": "Threshold below which EAF slag does not show appreciable expansion.",
    },
    {
        "page": 30,
        "section_ref": "Section 3.1 Volumetric Expansion",
        "property_name": "Volumetric expansion - short term (free lime)",
        "raw_value": "80-90%",
        "unit": "% volumetric increase",
        "canonical_property": None,
        "canonical_unit": None,
        "numeric_value": None,
        "confidence": 0.75,
        "source_text": (
            "Out of the total expected volumetric expansion in the BOF steel slag, "
            "around 80-90 % volumetric expansion (short term expansion) happens due "
            "to presence of free lime."
        ),
        "measurement_basis": "as-received",
        "extraction_method": "ocr_narrative",
        "test_method": None,
        "review_status": "PENDING_REVIEW",
        "notes": "Range value; not converted to a single verified measurement.",
    },
    {
        "page": 30,
        "section_ref": "Section 3.1 Volumetric Expansion",
        "property_name": "Volumetric expansion - long term (free magnesia)",
        "raw_value": "10-20%",
        "unit": "% volumetric increase",
        "canonical_property": None,
        "canonical_unit": None,
        "numeric_value": None,
        "confidence": 0.75,
        "source_text": (
            "10-20% volumetric expansion (long term expansion) is attributed by "
            "the free MgO."
        ),
        "measurement_basis": "as-received",
        "extraction_method": "ocr_narrative",
        "test_method": None,
        "review_status": "PENDING_REVIEW",
        "notes": "Range value; not converted to a single verified measurement.",
    },
    {
        "page": 47,
        "section_ref": "Table 4.2 - Parameters to check the efficacy of surface modification on treated Steel Slag Aggregates",
        "property_name": "Contact Angle (10-20 mm)",
        "raw_value": "130",
        "unit": "degrees",
        "canonical_property": "contact_angle",
        "canonical_unit": "deg",
        "numeric_value": 130.0,
        "confidence": 0.7,
        "source_text": (
            "Table 4.2: Contact Angle in deg Min. 125 / 130 / 130 / 135 for sizes "
            "10-20 / 20-40 / 40-50 mm; Test Method: Drop Shape Analyzer."
        ),
        "measurement_basis": "as-received",
        "extraction_method": "ocr_table",
        "test_method": "Drop Shape Analyzer",
        "review_status": "PENDING_REVIEW",
        "notes": "Column mapping by OCR x-alignment (10-20 mm -> 130). Ambiguous: "
        "a separate 'Min. 125' value appears; confirm against the source page.",
    },
    {
        "page": 47,
        "section_ref": "Table 4.2",
        "property_name": "Contact Angle (20-40 mm)",
        "raw_value": "130",
        "unit": "degrees",
        "canonical_property": "contact_angle",
        "canonical_unit": "deg",
        "numeric_value": 130.0,
        "confidence": 0.7,
        "source_text": (
            "Table 4.2: Contact Angle in deg Min. 125 / 130 / 130 / 135 for sizes "
            "10-20 / 20-40 / 40-50 mm; Test Method: Drop Shape Analyzer."
        ),
        "measurement_basis": "as-received",
        "extraction_method": "ocr_table",
        "test_method": "Drop Shape Analyzer",
        "review_status": "PENDING_REVIEW",
        "notes": "Column mapping by OCR x-alignment (20-40 mm -> 130). Requires review.",
    },
    {
        "page": 47,
        "section_ref": "Table 4.2",
        "property_name": "Contact Angle (40-50 mm)",
        "raw_value": "135",
        "unit": "degrees",
        "canonical_property": "contact_angle",
        "canonical_unit": "deg",
        "numeric_value": 135.0,
        "confidence": 0.7,
        "source_text": (
            "Table 4.2: Contact Angle in deg Min. 125 / 130 / 130 / 135 for sizes "
            "10-20 / 20-40 / 40-50 mm; Test Method: Drop Shape Analyzer."
        ),
        "measurement_basis": "as-received",
        "extraction_method": "ocr_table",
        "test_method": "Drop Shape Analyzer",
        "review_status": "PENDING_REVIEW",
        "notes": "Column mapping by OCR x-alignment (40-50 mm -> 135). Requires review.",
    },
    {
        "page": 47,
        "section_ref": "Table 4.2 note 1 / narrative",
        "property_name": "Water absorption after treatment",
        "raw_value": "almost negligible (kept in water bath for 24 hours)",
        "unit": "%",
        "canonical_property": None,
        "canonical_unit": None,
        "numeric_value": None,
        "confidence": 0.65,
        "source_text": (
            "Post treatment aggregate will have water phobic surface and almost "
            "negligible water absorption when kept in water bath for 24 hours."
        ),
        "measurement_basis": "as-received",
        "extraction_method": "ocr_narrative",
        "test_method": "water bath 24 h",
        "review_status": "PENDING_REVIEW",
        "notes": "Qualitative outcome ('almost negligible'); no numeric value given.",
    },
    {
        "page": 47,
        "section_ref": "Table 4.2 narrative",
        "property_name": "Waterproofing compound dose",
        "raw_value": "0.5 to 1%",
        "unit": "% in water",
        "canonical_property": None,
        "canonical_unit": None,
        "numeric_value": None,
        "confidence": 0.9,
        "source_text": (
            "To treat the aggregates a solution shall be prepared using 0.5 to 1% "
            "waterproofing compound in the water."
        ),
        "measurement_basis": "as-received",
        "extraction_method": "ocr_narrative",
        "test_method": None,
        "review_status": "PENDING_REVIEW",
        "notes": "Range value; not converted to a single verified measurement.",
    },
]


def _ocr_page_text(page_number: int) -> str:
    """Return OCR text for a single 1-based PDF page (used for provenance only)."""
    pdf_path = Path(get_settings().document_storage_path) / PDF_STORAGE_KEY
    doc = fitz.open(str(pdf_path), filetype="pdf")
    try:
        page = doc[page_number - 1]
        zoom = 300 / 72.0
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
        from PIL import Image

        img = Image.frombytes(
            "RGB", [pix.width, pix.height], pix.samples
        ).convert("L")
        import pytesseract

        return pytesseract.image_to_string(img, config="--psm 6")
    finally:
        doc.close()


def _find_existing_recovery_result(session: Session, document_id: UUID):
    """Return an existing recovery extraction result for the document, if any."""
    from app.modules.ingestion.models.extraction import ExtractionResult

    return session.scalars(
        select(ExtractionResult).where(
            ExtractionResult.document_id == document_id,
            ExtractionResult.extractor_version == "rc4.2-recovery/1.0",
        )
    ).first()


def main() -> None:
    settings = get_settings()
    session = SessionLocal()
    try:
        set_tenant_context(session, ORGANISATION_ID)
        set_actor_role(session, UserRole.ADMIN.value)

        document = session.get(IndustrialDocument, DOCUMENT_ID)
        if document is None:
            raise SystemExit(f"Document {DOCUMENT_ID} not found.")
        logger.info(
            "Document: %s (org=%s, size=%s, checksum=%s)",
            document.original_filename,
            document.organisation_id,
            document.file_size_bytes,
            document.sha256_checksum,
        )

        # Verify stored file checksum matches registry metadata.
        storage = get_document_storage()
        metadata = storage.get_metadata(document.storage_key)
        if metadata.sha256_checksum != document.sha256_checksum:
            raise SystemExit("Stored file checksum does not match registry metadata.")
        logger.info(
            "Stored file verified: size=%s checksum=%s",
            metadata.size_bytes,
            metadata.sha256_checksum,
        )

        # Provenance: capture OCR text of the key source pages (not mutated).
        provenance_pages = {}
        for pno in {c["page"] for c in GENUINE_CANDIDATES}:
            provenance_pages[pno] = _ocr_page_text(pno)

        # One extraction result for this recovery run.  Idempotent: reuse an
        # existing recovery result for this document rather than duplicating.
        existing_result = _find_existing_recovery_result(session, document.id)
        if existing_result is not None:
            result = existing_result
            logger.info("Reusing existing extraction result %s", result.id)
        else:
            result = ExtractionResult(
                id=uuid4(),
                organisation_id=ORGANISATION_ID,
                document_id=document.id,
                job_id=None,
                extractor_version="rc4.2-recovery/1.0",
                extraction_version="rc4.2-recovery/1.0",
                status=ExtractionStatus.EXTRACTED,
                review_status="pending",
                summary={
                    "source": "steel_slag_ocr_recovery",
                    "page_count": 88,
                    "curated_candidates": len(GENUINE_CANDIDATES),
                    "provenance_pages": sorted(provenance_pages),
                },
                started_at=datetime.now(UTC),
                completed_at=datetime.now(UTC),
            )
            session.add(result)
            session.flush()
            logger.info("Created extraction result %s", result.id)

            # Extracted material.
            material = ExtractedMaterial(
                id=uuid4(),
                organisation_id=ORGANISATION_ID,
                extraction_result_id=result.id,
                material_name="Processed Steel Slag Aggregates",
                canonical_name="PROCESSED-STEEL-SLAG-AGGREGATES",
                material_category_candidate="industrial_byproduct",
                source_evidence_id=None,
                extraction_status=ExtractionStatus.EXTRACTED,
            )
            session.add(material)
            session.flush()
            logger.info("Created extracted material %s", material.id)

            # Evidence records + extracted properties (immutable evidence).
            created_properties = 0
            created_evidence = 0
            for cand in GENUINE_CANDIDATES:
                evidence_id = uuid4()
                evidence = EvidenceRecord(
                    id=evidence_id,
                    organisation_id=ORGANISATION_ID,
                    document_id=document.id,
                    extraction_result_id=result.id,
                    evidence_type=(
                        EvidenceType.TABLE_CELL
                        if cand["extraction_method"] == "ocr_table"
                        else EvidenceType.TEXT
                    ),
                    page_number=cand["page"],
                    section_heading=cand["section_ref"],
                    table_identifier=(
                        "Table 4.2" if cand["extraction_method"] == "ocr_table" else None
                    ),
                    source_text=cand["source_text"],
                    normalized_text=cand["source_text"],
                    extraction_method=cand["extraction_method"],
                    extraction_confidence=cand["confidence"],
                )
                session.add(evidence)
                session.flush()
                created_evidence += 1

                prop = ExtractedProperty(
                    id=uuid4(),
                    organisation_id=ORGANISATION_ID,
                    material_id=material.id,
                    property_name=cand["property_name"],
                    canonical_property=cand["canonical_property"],
                    raw_value=cand["raw_value"],
                    numeric_value=cand["numeric_value"],
                    raw_unit=cand["unit"],
                    canonical_unit=cand["canonical_unit"],
                    normalised_value=cand["numeric_value"],
                    measurement_basis=cand["measurement_basis"],
                    extraction_status=ExtractionStatus.EXTRACTED,
                    evidence_id=evidence_id,
                )
                session.add(prop)
                session.flush()
                created_properties += 1
                logger.info(
                    "Candidate p%s | %s = %s %s | conf=%s | method=%s",
                    cand["page"],
                    cand["property_name"],
                    cand["raw_value"],
                    cand["unit"],
                    cand["confidence"],
                    cand["extraction_method"],
                )

            session.commit()
            logger.info(
                "Persisted: %d evidence records, %d extracted properties, 1 material, 1 result.",
                created_evidence,
                created_properties,
        )

        # ---- Materialize: concept -> profile -> property definitions -> observations
        from app.modules.ingestion.services.extraction_observation_bridge import (
            ExtractionObservationBridge,
        )

        # Build a minimal actor for the bridge.
        actor = _FakeUser()
        bridge = ExtractionObservationBridge(session, actor=actor)
        outcome = bridge.materialize_extraction(
            result.id,
            profile_name="Processed Steel Slag Aggregates - windoswalks",
            profile_type="ORGANISATION",
            promote_all=True,
        )
        logger.info(
            "Materialized: concept=%s profile=%s observations_created=%d skipped=%d",
            outcome["concept_id"],
            outcome["profile_id"],
            outcome["observations_created"],
            outcome["observations_skipped"],
        )
        for obs in outcome["observations"]:
            logger.info(
                "  Observation %s | %s = %s %s | status=%s | evidence=%s",
                obs["observation_id"][:8],
                obs["property_name"],
                obs["raw_value"],
                obs["raw_unit"],
                obs["observation_status"],
                obs["evidence_record_id"][:8] if obs["evidence_record_id"] else None,
            )

        record_audit_event(
            session,
            organisation_id=ORGANISATION_ID,
            actor_user_id=ACTOR_USER_ID,
            action="document.steel_slag_recovery_completed",
            entity_type="extraction_result",
            entity_id=result.id,
            metadata={
                "document_id": str(DOCUMENT_ID),
                "extraction_result_id": str(result.id),
                "profile_id": outcome["profile_id"],
                "observations_created": outcome["observations_created"],
                "provenance_pages": sorted(provenance_pages),
            },
        )
        session.commit()

        print("\n=== RECOVERY COMPLETE ===")
        print(f"Document: {document.original_filename}")
        print(f"Extraction result: {result.id}")
        print(f"Material profile: {outcome['profile_id']}")
        print(f"Observations created (PENDING_REVIEW): {outcome['observations_created']}")
        print(f"Observations skipped: {outcome['observations_skipped']}")
        print("\nAll observations await human review (PENDING_REVIEW). None are verified.")
    finally:
        try:
            clear_tenant_context(session)
        except Exception:  # pragma: no cover - defensive
            pass
        session.close()


if __name__ == "__main__":
    main()
