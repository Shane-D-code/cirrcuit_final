from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient

from app.modules.ingestion.storage import get_document_storage
from app.modules.ingestion.workers.runner import IngestionJobRunner
from app.tests.conftest import TEST_PASSWORD

from .test_ingestion_validation import minimal_pdf


def _register(client: TestClient, *, email: str | None = None) -> dict[str, Any]:
    sequence = uuid4().hex[:6]
    payload = {
        "email": email or f"ext{sequence}@example.com",
        "password": TEST_PASSWORD,
        "full_name": "Extractor",
        "organisation_name": f"Extraction Lab {sequence}",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201, response.text
    return {"payload": payload, "user": response.json()}


def _login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _upload_pdf(client: TestClient, token: str, db_session) -> str:
    content = minimal_pdf()
    files = {"file": ("report.pdf", content, "application/pdf")}
    response = client.post(
        "/api/v1/ingestion/documents", headers=_headers(token), files=files
    )
    assert response.status_code == 201, response.text
    body = response.json()
    document_id = body["document_id"]
    job_id = body["processing_job_id"]

    # Run the ingestion job synchronously so the document reaches COMPLETED.
    runner = IngestionJobRunner(db_session, get_document_storage())
    runner.run_job(job_id)
    return document_id


def test_extract_endpoint_runs_pipeline(
    client: TestClient, db_session, register_organisation
) -> None:
    account = register_organisation()
    token = _login(client, account["payload"]["email"])
    document_id = _upload_pdf(client, token, db_session)

    response = client.post(
        f"/api/v1/ingestion/documents/{document_id}/extract",
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["extraction_result_id"]
    assert body["status"] in ("EXTRACTED", "AMBIGUOUS", "REJECTED")
    assert body["message"] == "Extraction completed."


def test_extract_requires_authentication(client: TestClient) -> None:
    response = client.post(
        "/api/v1/ingestion/documents/00000000-0000-0000-0000-000000000000/extract"
    )
    assert response.status_code == 401


def test_extract_cross_organisation_rejected(
    client: TestClient, db_session, register_organisation
) -> None:
    token_a = _login(
        client, register_organisation(organisation_name="Org A")["payload"]["email"]
    )
    token_b = _login(
        client, register_organisation(organisation_name="Org B")["payload"]["email"]
    )
    document_id = _upload_pdf(client, token_a, db_session)

    response = client.post(
        f"/api/v1/ingestion/documents/{document_id}/extract",
        headers=_headers(token_b),
    )
    assert response.status_code == 404


def test_extract_history_and_retrieval(
    client: TestClient, db_session, register_organisation
) -> None:
    token = _login(client, register_organisation()["payload"]["email"])
    document_id = _upload_pdf(client, token, db_session)

    client.post(
        f"/api/v1/ingestion/documents/{document_id}/extract",
        headers=_headers(token),
    )

    history = client.get(
        f"/api/v1/ingestion/documents/{document_id}/extraction/history",
        headers=_headers(token),
    )
    assert history.status_code == 200, history.text
    body = history.json()
    assert body["total"] >= 1

    latest = client.get(
        f"/api/v1/ingestion/documents/{document_id}/extraction", headers=_headers(token)
    )
    assert latest.status_code == 200
    assert latest.json()["document_id"] == document_id


def test_extract_nonexistent_document(
    client: TestClient, register_organisation
) -> None:
    token = _login(client, register_organisation()["payload"]["email"])
    response = client.post(
        f"/api/v1/ingestion/documents/{uuid4()}/extract", headers=_headers(token)
    )
    assert response.status_code == 404
