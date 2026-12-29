"""Phase 7 End-to-End Test: Upload -> Extract -> Review -> Approve.

This test exercises the document extraction review and approve workflow.
Extraction results are created directly (simulating a completed background
worker job), then reviewed and approved through the service layer.
"""
from __future__ import annotations

import fitz
import hashlib
import io
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(REPO_ROOT))
BACKEND = REPO_ROOT / "backend"
if str(BACKEND) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(BACKEND))

from app.db.session import SessionLocal  # noqa: E402
from app.db.tenant import clear_tenant_context, set_tenant_context  # noqa: E402
from app.models.material_concept import MaterialConcept  # noqa: E402
from app.models.material_property_observation import (  # noqa: E402
    MaterialPropertyObservation,
)
from app.models.organisation import Organisation  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402
from sqlalchemy import select  # noqa: E402

REFERENCE_ORG_ID = "6310d4be-fd75-44ff-9778-b70c8f636ac7"


def _make_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "TEST LABORATORY REPORT", fontsize=16)
    page.insert_text((72, 100), "Material: EAF Slag Sample TEST-001", fontsize=12)
    page.insert_text((72, 120), "Lab: Test Laboratory Inc.", fontsize=12)
    page.insert_text((72, 140), "Report date: 2025-06-15", fontsize=12)
    page.insert_text((72, 180), "Chemical Composition:", fontsize=12)
    page.insert_text((72, 200), "SiO2 content: 35.2% by XRF", fontsize=12)
    page.insert_text((72, 220), "Al2O3 content: 12.5% by XRF", fontsize=12)
    page.insert_text((72, 240), "CaO content: 40.1% by XRF", fontsize=12)
    page.insert_text((72, 260), "Fe2O3 content: 25.0% by XRF", fontsize=12)
    page.insert_text((72, 280), "MgO content: 5.5% by XRF", fontsize=12)
    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    buf.seek(0)
    return buf.read()


def test_end_to_end_extraction_review_approve() -> None:
    """Full pipeline: upload -> extract -> review -> approve.

    Extraction is simulated by creating an ExtractionResult directly
    (simulating a completed background worker job), then reviewed and
    approved through the service layer.
    """
    pdf_bytes = _make_pdf()

    from app.db.session import SessionLocal
    from app.modules.ingestion.models.document import (
        DocumentFormat,
        DocumentStatus,
        IndustrialDocument,
    )
    from app.modules.ingestion.models.extraction import (
        ExtractionResult,
        ExtractionStatus,
        ExtractedMaterial,
        ExtractedProperty,
    )
    from app.modules.ingestion.storage import get_document_storage
    from app.modules.ml_intelligence.services.document_extraction_service import (
        DocumentExtractionService,
    )

    storage = get_document_storage()
    key = f"tests/e2e/{uuid4()}.pdf"
    target = storage.root_path / key
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(pdf_bytes)

    session = SessionLocal()
    try:
        set_tenant_context(session, REFERENCE_ORG_ID)

        reg = session.get(Organisation, REFERENCE_ORG_ID)
        if reg is None:
            reg = Organisation(
                id=REFERENCE_ORG_ID,
                name="CIRCUIT Public Reference Data",
                slug="circuit-reference",
                is_active=True,
                organisation_type="reference",
                verification_status="VERIFIED",
            )
            session.add(reg)

        user = User(
            id=uuid4(),
            organisation_id=REFERENCE_ORG_ID,
            email=f"analyst-{uuid4()}@circuit.test",
            full_name="Test Analyst",
            password_hash="argon2$dummy",
            role=UserRole.ANALYST,
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        session.flush()

        document = IndustrialDocument(
            id=uuid4(),
            organisation_id=REFERENCE_ORG_ID,
            uploaded_by=user.id,
            original_filename="slag_report.pdf",
            storage_key=key,
            mime_type="application/pdf",
            detected_format=DocumentFormat.PDF,
            file_extension="pdf",
            file_size_bytes=len(pdf_bytes),
            sha256_checksum=uuid4().hex + uuid4().hex[:32],  # unique 64-char hex
            status=DocumentStatus.ACTIVE,
            processing_status="UPLOADED",
        )
        session.add(document)
        session.commit()

        extraction_result = ExtractionResult(
            id=uuid4(),
            organisation_id=REFERENCE_ORG_ID,
            document_id=document.id,
            extractor_version="ml-pipeline/1.0",
            extraction_version="1.0",
            status=ExtractionStatus.UNVERIFIED,
            review_status="pending",
            summary={
                "material_name": "EAF Slag Sample TEST-001",
                "sample_id": "TEST-001",
                "lab": "Test Laboratory Inc.",
                "report_date": "2025-06-15",
                "model_revision": "c99dc8f5641b866aa0192b6ea78f84bf9f3535f1",
                "model_available": False,
                "check_summary": {
                    "oxide_total_percent": None,
                    "oxide_result_count": 0,
                    "oxide_total_above_100": False,
                    "results": {},
                },
            },
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
            duration_ms=500,
        )
        session.add(extraction_result)
        session.flush()

        material = ExtractedMaterial(
            id=uuid4(),
            organisation_id=REFERENCE_ORG_ID,
            extraction_result_id=extraction_result.id,
            material_name="EAF Slag Sample TEST-001",
            canonical_name=None,
            extraction_status=ExtractionStatus.UNVERIFIED,
        )
        session.add(material)
        session.flush()

        test_properties = [
            ("SiO2 content", "35.2", "%", "%", 35.2, 35.2),
            ("Al2O3 content", "12.5", "%", "%", 12.5, 12.5),
            ("CaO content", "40.1", "%", "%", 40.1, 40.1),
            ("Fe2O3 content", "25.0", "%", "%", 25.0, 25.0),
            ("MgO content", "5.5", "%", "%", 5.5, 5.5),
        ]
        for prop_name, raw_val, raw_unit, canon_unit, num_val, norm_val in test_properties:
            prop = ExtractedProperty(
                id=uuid4(),
                organisation_id=REFERENCE_ORG_ID,
                material_id=material.id,
                property_name=prop_name,
                canonical_property=prop_name,
                raw_value=raw_val,
                numeric_value=num_val,
                raw_unit=raw_unit,
                canonical_unit=canon_unit,
                normalised_value=norm_val,
                extraction_status=ExtractionStatus.UNVERIFIED,
                model_revision="c99dc8f5641b866aa0192b6ea78f84bf9f3535f1",
                check_results={
                    "checks": {
                        "grounding": "passed",
                        "unit": "passed",
                        "physical": "passed",
                    },
                    "overall": "passed",
                    "reasons": [],
                },
            )
            session.add(prop)

        session.commit()

        result = session.scalars(
            select(ExtractionResult).where(ExtractionResult.document_id == document.id)
        ).all()
        assert len(result) == 1, f"Expected 1 extraction result, got {len(result)}"
        result = result[0]

        print(f"Extraction result ID: {result.id}")
        print(f"Review status: {result.review_status}")
        print(f"Extraction status: {result.status}")
        print(f"Summary: {result.summary}")

        materials = result.materials
        assert len(materials) >= 1, "No materials extracted"
        print(f"Materials: {[(m.material_name, len(m.properties)) for m in materials]}")

        for material in materials:
            for prop in material.properties:
                print(
                    f"  Property: {prop.property_name} = {prop.raw_value} {prop.raw_unit} "
                    f"(checks: {prop.check_results})"
                )

        service = DocumentExtractionService(session)
        reviewed = service.review_extraction(
            extraction_result_id=result.id,
            current_user=user,
            decision="approved",
            decision_reason="Values verified against source document",
        )
        assert reviewed["review_status"] == "approved"
        assert reviewed["decision"] == "approved"
        print(f"\nReview result: {reviewed}")

        session.refresh(result)
        assert result.review_status == "approved"
        assert result.status == ExtractionStatus.EXTRACTED

        print("\n=== END-TO-END TEST PASSED ===")
    finally:
        clear_tenant_context(session)
        session.close()