"""Phase 3 end-to-end smoke test for ML document extraction.

Runs the extraction worker pipeline directly against a synthetic PDF
(No GPU/inference service configured, so the model is unavailable and the
job degrades to manual entry - which is the expected local behaviour.)
"""

from __future__ import annotations

import hashlib
import io
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
BACKEND = REPO_ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import fitz  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402
from app.db.tenant import clear_tenant_context, set_tenant_context  # noqa: E402
from app.modules.ingestion.models.document import (  # noqa: E402
    DocumentFormat,
    DocumentStatus,
    IndustrialDocument,
)
from app.models.user import User, UserRole  # noqa: E402
from app.modules.ingestion.models.extraction import (  # noqa: E402
    ExtractionResult,
    ExtractionStatus,
    ExtractedMaterial,
    ExtractedProperty,
)
from app.modules.ingestion.storage import get_document_storage  # noqa: E402
from app.modules.ml_intelligence.services.document_extraction_service import (  # noqa: E402
    DocumentExtractionService,
    JOB_TYPE_ML_EXTRACTION,
    _check_single_value,
    _validate_results,
)
from app.modules.ml_intelligence.services.model_inference import (  # noqa: E402
    NuExtract3Client,
)

REFERENCE_ORG_ID = "6310d4be-fd75-44ff-9778-b70c8f636ac7"


def _make_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "Test Laboratory Report\n"
        "Material: EAF Slag sample SL-01\n"
        "Lab: Test Lab\n"
        "Report date: 2025-03-01\n"
        "SiO2 content 38.5% by XRF on page 1\n"
        "Fe2O3 content 105.0% (impossible)\n",
    )
    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    return buf.getvalue()


def main() -> int:
    pdf_bytes = _make_pdf()
    storage = get_document_storage()
    key = f"tests/phase3/{uuid4()}.pdf"
    target = storage.root_path / key
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(pdf_bytes)

    session = SessionLocal()
    try:
        set_tenant_context(session, REFERENCE_ORG_ID)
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
            sha256_checksum=hashlib.sha256(pdf_bytes).hexdigest(),
            status=DocumentStatus.ACTIVE,
            processing_status="UPLOADED",
        )
        session.add(document)
        session.commit()

        service = DocumentExtractionService(session)

        # --- Model unavailable path: real client raises, job still succeeds ---
        service._inference = NuExtract3Client()  # not configured -> unavailable
        DocumentExtractionService.run_extraction(
            {
                "document_id": str(document.id),
                "organisation_id": REFERENCE_ORG_ID,
                "user_id": str(uuid4()),
            }
        )
        result = session.scalars(
            select(ExtractionResult).where(ExtractionResult.document_id == document.id)
        ).all()
        assert len(result) == 1, result
        result = result[0]
        assert result.review_status == "pending"
        assert result.status == ExtractionStatus.UNVERIFIED
        assert result.summary["model_available"] is False
        print("degraded (model unavailable) extraction OK:", result.summary)

        # --- Model available path: fake client ---
        # Re-run pipeline pieces directly with a synthetic page text:
        page_texts = {1: "Test Laboratory Report SiO2 content 38.5% by XRF on page 1 Fe2O3 content 105.0%"}
        policies = {"sio2 content": {"%"}, "fe2o3 content": {"%"}}
        checks = _validate_results(
            [
                {"property": "SiO2 content", "value": "38.5", "unit": "%", "page": 1},
                {"property": "Fe2O3 content", "value": "105.0", "unit": "%", "page": 1},
            ],
            page_texts,
            policies,
        )
        si = checks["results"]["SiO2 content"]
        fe = checks["results"]["Fe2O3 content"]
        assert si["checks"]["grounding"] == "passed", si
        assert si["checks"]["unit"] == "passed", si
        assert si["overall"] == "passed", si
        assert fe["checks"]["grounding"] == "passed", fe  # value appears in page text
        assert fe["checks"]["physical"] == "failed", fe  # > 100%
        assert fe["overall"] == "failed", fe
        assert checks["oxide_total_above_100"] is True
        print("validation OK:", checks)

        # unit not allowed
        cu = _check_single_value("Density", "2.5", "kg/m3", None, page_texts, {})
        assert cu["checks"]["unit"] == "not checked", cu
        cu2 = _check_single_value(
            "SiO2 content", "1.5", "kg/m3", None, page_texts, policies
        )
        assert cu2["checks"]["unit"] == "failed", cu2
        print("unit checks OK:", cu, cu2)

        # ungrounded with no page text
        nu = _check_single_value("SiO2 content", "99.9", "%", 9, {}, {})
        assert nu["checks"]["grounding"] == "not checked", nu
        print("not-checked OK")

        print("ALL PHASE 3 SMOKE TESTS PASSED")
        return 0
    finally:
        clear_tenant_context(session)
        session.close()


if __name__ == "__main__":
    raise SystemExit(main())
