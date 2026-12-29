import io
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.db.tenant import set_tenant_context
from app.models.user import User, UserRole
from app.modules.ingestion.models.document import (
    DocumentStatus,
    IndustrialDocument,
    ProcessingStatus,
)
from app.modules.ingestion.models.job import IngestionJob, IngestionJobStatus
from app.modules.ingestion.storage import get_document_storage
from app.modules.ingestion.workers.runner import IngestionJobRunner
from app.tests.conftest import TEST_PASSWORD

from .test_ingestion_validation import (
    minimal_csv,
    minimal_docx,
    minimal_pdf,
    minimal_xlsx,
)


def _register(
    client: TestClient,
    *,
    email: str | None = None,
    organisation_name: str | None = None,
    full_name: str = "Ada Lovelace",
) -> dict[str, Any]:
    sequence = uuid4().hex[:6]
    payload = {
        "email": email or f"ing{sequence}@example.com",
        "password": TEST_PASSWORD,
        "full_name": full_name,
        "organisation_name": organisation_name or f"Foundry {sequence}",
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


def _upload_file(
    client: TestClient,
    token: str,
    filename: str,
    content: bytes,
    mime: str,
    extra: dict[str, str] | None = None,
):
    files = {"file": (filename, io.BytesIO(content), mime)}
    data = extra or {}
    return client.post(
        "/api/v1/ingestion/documents",
        headers=_headers(token),
        files=files,
        data=data,
    )


def test_upload_requires_authentication(client: TestClient) -> None:
    response = client.post(
        "/api/v1/ingestion/documents",
        files={
            "file": ("report.pdf", io.BytesIO(b"%PDF-1.4\n%%EOF\n"), "application/pdf")
        },
    )
    assert response.status_code == 401


def test_upload_requires_permitted_role(
    client: TestClient,
    db_session,
    register_organisation,
) -> None:
    account = register_organisation(email="viewer@example.com")
    user = db_session.get(User, account["user"]["id"])
    assert user is not None
    user.role = UserRole.VIEWER
    db_session.commit()

    token = _login(client, "viewer@example.com")
    response = _upload_file(
        client,
        token,
        "report.pdf",
        minimal_pdf(),
        "application/pdf",
    )
    assert response.status_code == 403


@pytest.mark.parametrize(
    ("filename", "content_factory", "mime"),
    [
        ("report.pdf", minimal_pdf, "application/pdf"),
        (
            "report.docx",
            minimal_docx,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ),
        (
            "report.xlsx",
            minimal_xlsx,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ),
        ("dataset.csv", minimal_csv, "text/csv"),
    ],
)
def test_upload_supported_formats_creates_document_and_job(
    client: TestClient,
    db_session,
    register_organisation,
    filename,
    content_factory,
    mime,
) -> None:
    account = register_organisation()
    token = _login(client, account["payload"]["email"])
    response = _upload_file(client, token, filename, content_factory(), mime)

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["filename"] == filename
    assert body["size"] == len(content_factory())
    assert len(body["checksum"]) == 64
    assert body["processing_job_id"]
    assert body["upload_status"] == ProcessingStatus.QUEUED.value

    document_id = body["document_id"]
    fetched = client.get(
        f"/api/v1/ingestion/documents/{document_id}", headers=_headers(token)
    )
    assert fetched.status_code == 200
    fetched_body = fetched.json()
    assert fetched_body["id"] == document_id
    assert fetched_body["original_filename"] == filename
    assert fetched_body["processing_status"] == ProcessingStatus.QUEUED.value
    assert fetched_body["sha256_checksum"] == body["checksum"]

    job = client.get(
        f"/api/v1/ingestion/jobs/{body['processing_job_id']}", headers=_headers(token)
    )
    assert job.status_code == 200
    assert job.json()["status"] == IngestionJobStatus.QUEUED.value


def test_upload_unsupported_extension_is_rejected(
    client: TestClient, register_organisation, login
) -> None:
    token = _login(client, register_organisation()["payload"]["email"])
    response = _upload_file(
        client,
        token,
        "payload.exe",
        b"MZ\x90\x00",
        "application/octet-stream",
    )
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "unsupported_file_format"


def test_upload_mime_mismatch_is_rejected(
    client: TestClient, register_organisation, login
) -> None:
    token = _login(client, register_organisation()["payload"]["email"])
    response = _upload_file(
        client,
        token,
        "report.docx",
        minimal_docx(),
        "application/pdf",
    )
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "mime_type_mismatch"


def test_upload_empty_file_is_rejected(
    client: TestClient, register_organisation, login
) -> None:
    token = _login(client, register_organisation()["payload"]["email"])
    response = _upload_file(client, token, "empty.pdf", b"", "application/pdf")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "empty_file"


def test_upload_oversized_file_is_rejected(
    client: TestClient, register_organisation, login
) -> None:
    token = _login(client, register_organisation()["payload"]["email"])
    content = b"a,b\n" + b"x" * (11 * 1024 * 1024)
    response = _upload_file(client, token, "big.csv", content, "text/csv")
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "file_too_large"


def test_duplicate_upload_within_organisation_is_rejected(
    client: TestClient, register_organisation, login
) -> None:
    token = _login(client, register_organisation()["payload"]["email"])
    content = minimal_pdf()
    first = _upload_file(client, token, "report.pdf", content, "application/pdf")
    assert first.status_code == 201
    existing_id = first.json()["document_id"]

    second = _upload_file(client, token, "copy.pdf", content, "application/pdf")
    assert second.status_code == 409, second.text
    body = second.json()
    assert body["error"]["code"] == "duplicate_document"
    assert body["error"]["details"]["document_id"] == str(existing_id)
    assert body["error"]["details"]["filename"] == "report.pdf"


def test_duplicate_checksum_is_isolated_across_organisations(
    client: TestClient, register_organisation, login
) -> None:
    content = minimal_csv()
    token_a = _login(
        client, register_organisation(organisation_name="Org A")["payload"]["email"]
    )
    token_b = _login(
        client, register_organisation(organisation_name="Org B")["payload"]["email"]
    )

    first = _upload_file(client, token_a, "dataset.csv", content, "text/csv")
    assert first.status_code == 201

    second = _upload_file(client, token_b, "dataset.csv", content, "text/csv")
    assert second.status_code == 201, second.text
    assert second.json()["document_id"] != first.json()["document_id"]


def test_document_list_pagination_search_and_filters(
    client: TestClient, register_organisation, login
) -> None:
    token = _login(client, register_organisation()["payload"]["email"])
    _upload_file(client, token, "steel report.pdf", minimal_pdf(), "application/pdf")
    _upload_file(client, token, "assay dataset.csv", minimal_csv(), "text/csv")

    list_response = client.get(
        "/api/v1/ingestion/documents?page=1&page_size=10", headers=_headers(token)
    )
    assert list_response.status_code == 200
    body = list_response.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2
    assert body["page"] == 1
    assert body["page_size"] == 10
    assert body["total_pages"] == 1

    search = client.get(
        "/api/v1/ingestion/documents?search=assay", headers=_headers(token)
    )
    assert search.json()["total"] == 1
    assert search.json()["items"][0]["original_filename"] == "assay dataset.csv"

    format_filter = client.get(
        "/api/v1/ingestion/documents?format=CSV", headers=_headers(token)
    )
    assert format_filter.json()["total"] == 1

    processing_filter = client.get(
        "/api/v1/ingestion/documents?processing_status=QUEUED", headers=_headers(token)
    )
    assert processing_filter.json()["total"] == 2


def test_download_returns_original_bytes(
    client: TestClient, register_organisation, login
) -> None:
    token = _login(client, register_organisation()["payload"]["email"])
    content = minimal_docx()
    upload = _upload_file(
        client,
        token,
        "technical.docx",
        content,
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    document_id = upload.json()["document_id"]

    response = client.get(
        f"/api/v1/ingestion/documents/{document_id}/download", headers=_headers(token)
    )
    assert response.status_code == 200
    assert response.content == content
    assert response.headers["content-type"].startswith("application/vnd.openxmlformats")
    assert "attachment" in response.headers["content-disposition"]
    assert response.headers["x-content-type-options"] == "nosniff"


def test_download_is_scoped_to_owning_organisation(
    client: TestClient, register_organisation, login
) -> None:
    token_a = _login(
        client, register_organisation(organisation_name="Org A")["payload"]["email"]
    )
    token_b = _login(
        client, register_organisation(organisation_name="Org B")["payload"]["email"]
    )

    upload = _upload_file(
        client, token_a, "report.pdf", minimal_pdf(), "application/pdf"
    )
    document_id = upload.json()["document_id"]

    get_b = client.get(
        f"/api/v1/ingestion/documents/{document_id}", headers=_headers(token_b)
    )
    assert get_b.status_code == 404

    download_b = client.get(
        f"/api/v1/ingestion/documents/{document_id}/download", headers=_headers(token_b)
    )
    assert download_b.status_code == 404

    list_b = client.get("/api/v1/ingestion/documents", headers=_headers(token_b))
    assert list_b.json()["total"] == 0


def test_archive_document(client: TestClient, register_organisation, login) -> None:
    token = _login(client, register_organisation()["payload"]["email"])
    upload = _upload_file(client, token, "report.pdf", minimal_pdf(), "application/pdf")
    document_id = upload.json()["document_id"]

    archived = client.post(
        f"/api/v1/ingestion/documents/{document_id}/archive",
        headers=_headers(token),
    )
    assert archived.status_code == 200, archived.text
    assert archived.json()["status"] == DocumentStatus.ARCHIVED.value

    fetched = client.get(
        f"/api/v1/ingestion/documents/{document_id}", headers=_headers(token)
    )
    assert fetched.json()["status"] == DocumentStatus.ARCHIVED.value


def test_delete_document_soft_deletes(
    client: TestClient, db_session, register_organisation, login
) -> None:
    token = _login(client, register_organisation()["payload"]["email"])
    upload = _upload_file(client, token, "report.pdf", minimal_pdf(), "application/pdf")
    document_id = upload.json()["document_id"]
    document = db_session.get(IndustrialDocument, document_id)
    storage_key = document.storage_key

    deleted = client.delete(
        f"/api/v1/ingestion/documents/{document_id}", headers=_headers(token)
    )
    assert deleted.status_code == 204

    fetched = client.get(
        f"/api/v1/ingestion/documents/{document_id}", headers=_headers(token)
    )
    assert fetched.status_code == 404

    record = db_session.get(IndustrialDocument, document_id)
    assert record is not None
    assert record.status is DocumentStatus.DELETED
    assert record.deleted_at is not None

    # The stored original survives soft deletion for retention.
    storage = get_document_storage()
    assert storage.exists(storage_key) is True


def test_job_and_event_endpoints(
    client: TestClient, register_organisation, login
) -> None:
    token = _login(client, register_organisation()["payload"]["email"])
    upload = _upload_file(client, token, "report.pdf", minimal_pdf(), "application/pdf")
    document_id = upload.json()["document_id"]
    job_id = upload.json()["processing_job_id"]

    jobs = client.get("/api/v1/ingestion/jobs", headers=_headers(token))
    assert jobs.status_code == 200
    assert jobs.json()["total"] == 1

    document_jobs = client.get(
        f"/api/v1/ingestion/documents/{document_id}/jobs", headers=_headers(token)
    )
    assert document_jobs.json()["total"] == 1

    job = client.get(f"/api/v1/ingestion/jobs/{job_id}", headers=_headers(token))
    assert job.json()["id"] == job_id
    assert job.json()["document_id"] == document_id

    events = client.get(
        f"/api/v1/ingestion/documents/{document_id}/events", headers=_headers(token)
    )
    assert events.status_code == 200
    event_types = {event["event_type"] for event in events.json()}
    assert "DOCUMENT_UPLOADED" in event_types
    assert "DOCUMENT_VALIDATED" in event_types
    assert "DOCUMENT_QUEUED" in event_types


def test_job_runs_to_completion_via_runner(
    client: TestClient, db_session, register_organisation, login
) -> None:
    token = _login(client, register_organisation()["payload"]["email"])
    upload = _upload_file(client, token, "report.pdf", minimal_pdf(), "application/pdf")
    document_id = upload.json()["document_id"]
    job_id = upload.json()["processing_job_id"]

    runner = IngestionJobRunner(db_session, get_document_storage())
    job = runner.run_job(job_id)
    assert job is not None
    assert job.status is IngestionJobStatus.COMPLETED
    assert job.progress_percentage == 100
    assert job.duration_ms is not None and job.duration_ms >= 0

    refreshed = client.get(
        f"/api/v1/ingestion/documents/{document_id}", headers=_headers(token)
    )
    assert refreshed.json()["processing_status"] == ProcessingStatus.COMPLETED.value

    events = client.get(
        f"/api/v1/ingestion/documents/{document_id}/events", headers=_headers(token)
    )
    event_types = [event["event_type"] for event in events.json()]
    assert "DOCUMENT_PROCESSING_STARTED" in event_types
    assert "DOCUMENT_PROCESSING_COMPLETED" in event_types

    # Running the job again must not re-execute it.
    again = runner.run_job(job_id)
    assert again.status is IngestionJobStatus.COMPLETED
    assert again.attempt_count == 1


def test_failed_job_records_error_without_stack_traces(
    client: TestClient, db_session, register_organisation, login
) -> None:
    account = register_organisation(email="fail@example.com")
    token = _login(client, account["payload"]["email"])
    upload = _upload_file(client, token, "report.pdf", minimal_pdf(), "application/pdf")
    job_id = upload.json()["processing_job_id"]

    # A document belonging to another organisation triggers the same
    # missing-document failure path without cascade-deleting the job.
    other = register_organisation(email="other@example.com")
    other_token = _login(client, other["payload"]["email"])
    foreign = _upload_file(
        client, other_token, "foreign.pdf", minimal_pdf(), "application/pdf"
    )
    foreign_document_id = foreign.json()["document_id"]

    # The shared session currently carries the other organisation's tenant
    # context from the last API request; switch back to the job's tenant.
    set_tenant_context(db_session, account["user"]["organisation_id"])
    job = db_session.get(IngestionJob, job_id)
    job.document_id = foreign_document_id
    db_session.commit()

    runner = IngestionJobRunner(db_session, get_document_storage())
    job = runner.run_job(job_id)
    assert job is not None
    assert job.status is IngestionJobStatus.FAILED
    assert job.error_code == "document_not_found"
    assert job.error_message
    assert "Traceback" not in job.error_message

    fetched = client.get(f"/api/v1/ingestion/jobs/{job_id}", headers=_headers(token))
    assert fetched.status_code == 200
    assert fetched.json()["error_code"] == "document_not_found"
