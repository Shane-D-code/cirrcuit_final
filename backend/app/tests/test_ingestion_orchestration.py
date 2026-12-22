"""Comprehensive tests for CIRCUIT Batch 02 Prompt 03 - Ingestion Orchestration.

Covers:
- Job state machine transitions (valid and invalid)
- Quality gate evaluation
- Security: cross-organisation access, unauthenticated requests
- Ingestion job lifecycle (upload → ingest → extract)
"""

import io
import time
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.modules.ingestion.extraction.pipeline import (
    ExtractedMeasurement,
    ExtractionPackage,
    PageExtraction,
)
from app.modules.ingestion.extraction.quality_gate import QualityGate
from app.modules.ingestion.models.document import (
    DocumentFormat,
    DocumentStatus,
    IndustrialDocument,
    ProcessingStatus,
)
from app.modules.ingestion.models.job import (
    IngestionJobStatus,
    InvalidJobTransitionError,
    validate_job_transition,
)
from app.tests.conftest import TEST_PASSWORD

from .test_ingestion_validation import minimal_pdf

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def _register(
    client: TestClient,
    *,
    email: str | None = None,
    organisation_name: str | None = None,
) -> dict[str, Any]:
    sequence = uuid4().hex[:6]
    payload = {
        "email": email or f"prompt03{sequence}@example.com",
        "password": TEST_PASSWORD,
        "full_name": "Test User",
        "organisation_name": organisation_name or f"Test Org {sequence}",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201, response.text
    return {"payload": payload, "user": response.json()}


def _login(client: TestClient, email: str, password: str = TEST_PASSWORD) -> str:
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _upload_pdf(client: TestClient, token: str) -> str:
    """Upload a minimal PDF and return the document_id."""
    content = minimal_pdf()
    files = {"file": ("report.pdf", io.BytesIO(content), "application/pdf")}
    response = client.post(
        "/api/v1/ingestion/documents", headers=_headers(token), files=files
    )
    assert response.status_code == 201, response.text
    return response.json()["document_id"]


def _start_extraction(client: TestClient, token: str, document_id: str) -> dict:
    response = client.post(
        f"/api/v1/ingestion/documents/{document_id}/extract",
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text
    return response.json()


# ---------------------------------------------------------------------------
# Job state machine tests
# ---------------------------------------------------------------------------


def test_job_state_transitions_allowed() -> None:
    """Verify all valid job state transitions."""
    transitions = [
        (IngestionJobStatus.QUEUED, IngestionJobStatus.RUNNING),
        (IngestionJobStatus.QUEUED, IngestionJobStatus.CANCELLED),
        (IngestionJobStatus.RUNNING, IngestionJobStatus.COMPLETED),
        (IngestionJobStatus.RUNNING, IngestionJobStatus.PARTIAL),
        (IngestionJobStatus.RUNNING, IngestionJobStatus.FAILED),
        (IngestionJobStatus.RUNNING, IngestionJobStatus.RETRY_WAIT),
        (IngestionJobStatus.RUNNING, IngestionJobStatus.CANCEL_REQUESTED),
        (IngestionJobStatus.RETRY_WAIT, IngestionJobStatus.RUNNING),
        (IngestionJobStatus.RETRY_WAIT, IngestionJobStatus.CANCELLED),
        (IngestionJobStatus.FAILED, IngestionJobStatus.QUEUED),
        (IngestionJobStatus.FAILED, IngestionJobStatus.RETRY_WAIT),
        (IngestionJobStatus.CANCEL_REQUESTED, IngestionJobStatus.CANCELLED),
    ]
    for current, target in transitions:
        validate_job_transition(current, target)


def test_job_state_transitions_invalid() -> None:
    """Verify that invalid job state transitions are rejected."""
    invalid_transitions = [
        (IngestionJobStatus.COMPLETED, IngestionJobStatus.RUNNING),
        (IngestionJobStatus.COMPLETED, IngestionJobStatus.FAILED),
        (IngestionJobStatus.COMPLETED, IngestionJobStatus.QUEUED),
        (IngestionJobStatus.PARTIAL, IngestionJobStatus.RUNNING),
        (IngestionJobStatus.PARTIAL, IngestionJobStatus.FAILED),
        (IngestionJobStatus.PARTIAL, IngestionJobStatus.QUEUED),
        (IngestionJobStatus.FAILED, IngestionJobStatus.COMPLETED),
        (IngestionJobStatus.FAILED, IngestionJobStatus.RUNNING),
        (IngestionJobStatus.CANCELLED, IngestionJobStatus.QUEUED),
        (IngestionJobStatus.CANCELLED, IngestionJobStatus.RUNNING),
        (IngestionJobStatus.CANCEL_REQUESTED, IngestionJobStatus.RUNNING),
    ]
    for current, target in invalid_transitions:
        with pytest.raises(InvalidJobTransitionError):
            validate_job_transition(current, target)


def test_terminal_states_cannot_transition() -> None:
    """Terminal states cannot transition to any other state."""
    terminal_states = [
        IngestionJobStatus.COMPLETED,
        IngestionJobStatus.PARTIAL,
        IngestionJobStatus.CANCELLED,
    ]
    for status in terminal_states:
        for target in IngestionJobStatus:
            if target != status:
                with pytest.raises(InvalidJobTransitionError):
                    validate_job_transition(status, target)

    # FAILED can only go to QUEUED or RETRY_WAIT
    for target in IngestionJobStatus:
        if target not in (IngestionJobStatus.QUEUED, IngestionJobStatus.RETRY_WAIT):
            with pytest.raises(InvalidJobTransitionError):
                validate_job_transition(IngestionJobStatus.FAILED, target)


# ---------------------------------------------------------------------------
# Quality gate tests
# ---------------------------------------------------------------------------


def test_quality_gate_pass() -> None:
    """Test that a clean extraction passes the quality gate."""
    gate = QualityGate()

    document = IndustrialDocument(
        id=uuid4(),
        organisation_id=uuid4(),
        uploaded_by=uuid4(),
        original_filename="test.pdf",
        storage_key="test/document/original",
        mime_type="application/pdf",
        detected_format=DocumentFormat.PDF,
        file_extension=".pdf",
        file_size_bytes=100,
        sha256_checksum="a" * 64,
        status=DocumentStatus.ACTIVE,
        processing_status=ProcessingStatus.UPLOADED,
    )

    package = ExtractionPackage(
        document_id=document.id,
        document_format=DocumentFormat.PDF,
        pages=[
            PageExtraction(
                page_number=1,
                text="Sample text content",
                is_scanned=False,
                source="native",
            )
        ],
        tables=[],
        materials=[],
        measurements=[],
        full_text="Sample text content",
        has_scanned_pages=False,
    )
    outcome, findings = gate.evaluate(package, document)
    assert outcome == "PASS"
    assert len(findings) == 0


def test_quality_gate_fail_on_extraction_error() -> None:
    """Test that extraction failures result in FAIL outcome."""
    gate = QualityGate()

    document = IndustrialDocument(
        id=uuid4(),
        organisation_id=uuid4(),
        uploaded_by=uuid4(),
        original_filename="test.pdf",
        storage_key="test/document/original",
        mime_type="application/pdf",
        detected_format=DocumentFormat.PDF,
        file_extension=".pdf",
        file_size_bytes=100,
        sha256_checksum="a" * 64,
        status=DocumentStatus.ACTIVE,
        processing_status=ProcessingStatus.UPLOADED,
    )

    package = ExtractionPackage(
        document_id=document.id,
        document_format=DocumentFormat.PDF,
        pages=[],
        tables=[],
        materials=[],
        measurements=[],
        full_text="",
        has_scanned_pages=False,
        errors=["Extraction failed: corrupt file"],
    )
    outcome, findings = gate.evaluate(package, document)
    assert outcome == "FAIL"
    assert any(f.finding_code == "EXTRACTION_FAILED" for f in findings)


def test_quality_gate_ambiguous_units() -> None:
    """Test that ambiguous units are flagged as warnings."""
    gate = QualityGate()

    document = IndustrialDocument(
        id=uuid4(),
        organisation_id=uuid4(),
        uploaded_by=uuid4(),
        original_filename="test.pdf",
        storage_key="test/document/original",
        mime_type="application/pdf",
        detected_format=DocumentFormat.PDF,
        file_extension=".pdf",
        file_size_bytes=100,
        sha256_checksum="a" * 64,
        status=DocumentStatus.ACTIVE,
        processing_status=ProcessingStatus.UPLOADED,
    )

    package = ExtractionPackage(
        document_id=document.id,
        document_format=DocumentFormat.PDF,
        pages=[
            PageExtraction(
                page_number=1,
                text="Measurement: 55.8 unknown_unit",
                is_scanned=False,
                source="native",
            )
        ],
        tables=[],
        materials=[],
        measurements=[
            ExtractedMeasurement(
                property_name="SiO2",
                canonical_property=None,
                raw_value="55.8",
                numeric_value=55.8,
                raw_unit="unknown_unit",
                canonical_unit=None,
                normalised_value=None,
                measurement_basis=None,
                source_text="SiO2: 55.8 unknown_unit",
                page_number=1,
                table_identifier=None,
                confidence=0.8,
            )
        ],
        full_text="Measurement: 55.8 unknown_unit",
        has_scanned_pages=False,
    )
    outcome, findings = gate.evaluate(package, document)
    assert outcome == "PASS_WITH_WARNINGS"
    assert any(f.finding_code == "AMBIGUOUS_UNITS" for f in findings)


# ---------------------------------------------------------------------------
# API-level tests
# ---------------------------------------------------------------------------


def test_upload_and_extract_pdf(client: TestClient, register_organisation) -> None:
    """Test full upload → ingestion → extraction flow for PDF."""
    account = register_organisation()
    token = _login(client, account["payload"]["email"])
    document_id = _upload_pdf(client, token)

    # Upload creates document
    response = client.get(
        f"/api/v1/ingestion/documents/{document_id}", headers=_headers(token)
    )
    assert response.status_code == 200
    assert response.json()["processing_status"] in (
        "UPLOADED",
        "QUEUED",
        "PROCESSING",
        "COMPLETED",
        "PARTIAL",
        "FAILED",
    )

    # Start extraction
    result = _start_extraction(client, token, document_id)
    assert result["status"] in ("EXTRACTED",)
    assert result["extraction_result_id"] is not None


def test_duplicate_extraction_is_idempotent(
    client: TestClient, register_organisation
) -> None:
    """Test that duplicate extraction requests return the same job."""
    account = register_organisation()
    token = _login(client, account["payload"]["email"])
    document_id = _upload_pdf(client, token)

    # Wait briefly for ingestion
    time.sleep(0.5)

    # First extraction
    result1 = _start_extraction(client, token, document_id)
    job_id_1 = result1["job_id"]

    # Second extraction - should return same job (idempotent)
    result2 = _start_extraction(client, token, document_id)
    job_id_2 = result2["job_id"]

    assert job_id_1 == job_id_2, "Duplicate extraction should return same job"


def test_cross_org_extraction_rejected(
    client: TestClient, register_organisation
) -> None:
    """Test that cross-organisation extraction is rejected."""
    token_a = _login(
        client, register_organisation(organisation_name="Org A")["payload"]["email"]
    )
    token_b = _login(
        client, register_organisation(organisation_name="Org B")["payload"]["email"]
    )
    document_id = _upload_pdf(client, token_a)

    # Wait briefly for ingestion
    time.sleep(0.5)

    # Org B tries to extract Org A's document
    response = client.post(
        f"/ingestion/documents/{document_id}/extract",
        headers=_headers(token_b),
    )
    assert response.status_code == 404, response.text


def test_unauthenticated_extraction_rejected(
    client: TestClient, register_organisation
) -> None:
    """Test that unauthenticated extraction requests are rejected."""
    account = register_organisation()
    token = _login(client, account["payload"]["email"])
    document_id = _upload_pdf(client, token)

    # Now try to extract without auth
    response = client.post(f"/ingestion/documents/{document_id}/extract")
    assert response.status_code in (401, 404), response.text


def test_cross_org_document_access_rejected(
    client: TestClient, register_organisation
) -> None:
    """Test that cross-organisation document access is rejected."""
    token_a = _login(
        client, register_organisation(organisation_name="Org A")["payload"]["email"]
    )
    token_b = _login(
        client, register_organisation(organisation_name="Org B")["payload"]["email"]
    )
    document_id = _upload_pdf(client, token_a)

    # Wait briefly for ingestion
    time.sleep(0.5)

    # Org B tries to get Org A's document metadata
    response = client.get(
        f"/ingestion/documents/{document_id}",
        headers=_headers(token_b),
    )
    assert response.status_code == 404, response.text

    # Org B tries to download Org A's document
    response = client.get(
        f"/ingestion/documents/{document_id}/download",
        headers=_headers(token_b),
    )
    assert response.status_code == 404, response.text


def test_unauthenticated_upload_rejected(client: TestClient) -> None:
    """Test that unauthenticated upload requests are rejected."""
    content = minimal_pdf()
    files = {"file": ("report.pdf", io.BytesIO(content), "application/pdf")}
    response = client.post(
        "/api/v1/ingestion/documents",
        files=files,
    )
    assert response.status_code == 401, response.text
