"""Tests for Milestone 8C: AI/ML Policy Intelligence.

Covers model registry, dataset versions, evaluation results, embeddings,
retrieval (full-text + semantic + hybrid), RAG assistant, tenant isolation
and permissions.
"""

from __future__ import annotations

from app.models.user import UserRole

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _model_payload(seq: int) -> dict:
    return {
        "model_name": f"test-model-{seq}",
        "model_version": "1.0.0",
        "model_type": "embedding",
        "description": f"Test model {seq}",
        "deployment_status": "candidate",
        "approval_status": "candidate",
    }


def _dataset_payload(seq: int) -> dict:
    return {
        "dataset_name": f"test-dataset-{seq}",
        "version": "1.0",
        "description": f"Test dataset {seq}",
        "task_definition": "retrieval evaluation",
        "row_count": 100,
        "legal_reviewed": True,
    }


def _eval_payload(seq: int) -> dict:
    return {
        "metrics": {"recall_at_k": 0.85, "mrr": 0.72},
        "human_correction_rate": 0.1,
        "hallucination_rate": 0.02,
        "citation_correctness": 0.9,
        "approval_status": "pending",
    }


# ---------------------------------------------------------------------------
# Model registry
# ---------------------------------------------------------------------------


def test_create_and_list_models(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    resp = client.post(
        "/api/v1/policy/ml/models",
        json=_model_payload(1),
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["model_name"] == "test-model-1"
    assert data["model_type"] == "embedding"
    assert data["is_approved"] is False

    resp = client.get("/api/v1/policy/ml/models", headers=headers)
    assert resp.status_code == 200, resp.text
    models = resp.json()
    assert any(m["model_name"] == "test-model-1" for m in models)


def test_create_model_rejects_viewer(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.VIEWER)

    resp = client.post(
        "/api/v1/policy/ml/models",
        json=_model_payload(2),
        headers=headers,
    )
    assert resp.status_code == 403, resp.text


def test_approve_model(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    create = client.post(
        "/api/v1/policy/ml/models",
        json=_model_payload(3),
        headers=headers,
    )
    model_id = create.json()["id"]

    resp = client.post(
        f"/api/v1/policy/ml/models/{model_id}/approve",
        json={"approval_status": "approved"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["approval_status"] == "approved"
    assert resp.json()["is_approved"] is True


def test_approve_model_rejects_operator(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    # Create model as ANALYST first
    create = client.post(
        "/api/v1/policy/ml/models",
        json=_model_payload(4),
        headers=headers,
    )
    assert create.status_code == 201, create.text
    model_id = create.json()["id"]

    # Switch to OPERATOR and try to approve
    set_user_role(workspace["user_id"], UserRole.OPERATOR)

    resp = client.post(
        f"/api/v1/policy/ml/models/{model_id}/approve",
        json={"approval_status": "approved"},
        headers=headers,
    )
    assert resp.status_code == 403, resp.text


# ---------------------------------------------------------------------------
# Datasets
# ---------------------------------------------------------------------------


def test_create_and_list_datasets(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    resp = client.post(
        "/api/v1/policy/ml/datasets",
        json=_dataset_payload(1),
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["dataset_name"] == "test-dataset-1"
    assert data["legal_reviewed"] is True

    resp = client.get("/api/v1/policy/ml/datasets", headers=headers)
    assert resp.status_code == 200, resp.text
    datasets = resp.json()
    assert any(d["dataset_name"] == "test-dataset-1" for d in datasets)


# ---------------------------------------------------------------------------
# Evaluations
# ---------------------------------------------------------------------------


def test_create_and_list_evaluations(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    # Create a model first
    model = client.post(
        "/api/v1/policy/ml/models",
        json=_model_payload(5),
        headers=headers,
    )
    model_id = model.json()["id"]

    # Create a dataset
    dataset = client.post(
        "/api/v1/policy/ml/datasets",
        json=_dataset_payload(2),
        headers=headers,
    )
    dataset_id = dataset.json()["id"]

    # Create evaluation - needs model_id and dataset_version_id
    eval_payload = _eval_payload(1)
    eval_payload["model_id"] = model_id
    eval_payload["dataset_version_id"] = dataset_id

    resp = client.post(
        "/api/v1/policy/ml/evaluations",
        json=eval_payload,
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["metrics"]["recall_at_k"] == 0.85
    assert data["approval_status"] == "pending"

    resp = client.get("/api/v1/policy/ml/evaluations", headers=headers)
    assert resp.status_code == 200, resp.text
    evals = resp.json()
    assert len(evals) >= 1


def test_approve_evaluation(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    model = client.post(
        "/api/v1/policy/ml/models",
        json=_model_payload(6),
        headers=headers,
    )
    model_id = model.json()["id"]

    dataset = client.post(
        "/api/v1/policy/ml/datasets",
        json=_dataset_payload(3),
        headers=headers,
    )
    dataset_id = dataset.json()["id"]

    eval_payload = _eval_payload(2)
    eval_payload["model_id"] = model_id
    eval_payload["dataset_version_id"] = dataset_id

    create = client.post(
        "/api/v1/policy/ml/evaluations",
        json=eval_payload,
        headers=headers,
    )
    eval_id = create.json()["id"]

    resp = client.post(
        f"/api/v1/policy/ml/evaluations/{eval_id}/approve",
        json={"approval_status": "approved"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["approval_status"] == "approved"


# ---------------------------------------------------------------------------
# Retrieval
# ---------------------------------------------------------------------------


def test_full_text_retrieval(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    # Create a document and clause first
    doc = client.post(
        "/api/v1/policy/documents",
        json={
            "document_id": "TEST-DOC-001",
            "title": "Test Policy Document",
            "document_type": "GAZETTE_NOTIFICATION",
            "jurisdiction": "IN",
        },
        headers=headers,
    )
    assert doc.status_code == 201, doc.text

    clause = client.post(
        "/api/v1/policy/clauses",
        json={
            "document_id": doc.json()["id"],
            "clause_reference": "4(1)",
            "clause_type": "OBLIGATION",
            "clause_text": "Every producer shall store ash safely in covered facilities.",
            "verification_status": "verified",
            "review_status": "completed",
        },
        headers=headers,
    )
    assert clause.status_code == 201, clause.text

    # Full-text search
    resp = client.post(
        "/api/v1/policy/ml/retrieve",
        json={
            "query": "store ash safely",
            "search_type": "fulltext",
            "limit": 10,
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    results = resp.json()
    assert isinstance(results, list)


def test_rag_question(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    resp = client.post(
        "/api/v1/policy/ml/rag",
        json={
            "question": "What are the ash storage requirements?",
            "search_type": "hybrid",
            "limit": 10,
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "question" in data
    assert "answer" in data
    assert "citations" in data
    assert "is_authoritative" in data
    assert "missing_information" in data


def test_retrieval_query_history(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    # Run a retrieval first
    client.post(
        "/api/v1/policy/ml/retrieve",
        json={"query": "test query", "search_type": "fulltext", "limit": 5},
        headers=headers,
    )

    resp = client.get("/api/v1/policy/ml/retrieval-queries", headers=headers)
    assert resp.status_code == 200, resp.text
    queries = resp.json()
    assert isinstance(queries, list)


# ---------------------------------------------------------------------------
# Tenant isolation
# ---------------------------------------------------------------------------


def test_cross_tenant_model_isolation(client, material_workspace, set_user_role):
    # Org A creates a model
    workspace_a = material_workspace(role=None)
    headers_a = workspace_a["headers"]
    set_user_role(workspace_a["user_id"], UserRole.ANALYST)

    client.post(
        "/api/v1/policy/ml/models",
        json=_model_payload(10),
        headers=headers_a,
    )

    # Org B tries to list — should not see Org A's model
    workspace_b = material_workspace(role=None)
    headers_b = workspace_b["headers"]
    set_user_role(workspace_b["user_id"], UserRole.ANALYST)

    resp = client.get("/api/v1/policy/ml/models", headers=headers_b)
    assert resp.status_code == 200, resp.text
    models = resp.json()
    assert not any(m["model_name"] == "test-model-10" for m in models)


def test_cross_tenant_model_get_returns_404(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    create = client.post(
        "/api/v1/policy/ml/models",
        json=_model_payload(11),
        headers=headers,
    )
    model_id = create.json()["id"]

    # Different org tries to get it — 404
    workspace2 = material_workspace(role=None)
    headers2 = workspace2["headers"]
    set_user_role(workspace2["user_id"], UserRole.ANALYST)

    resp = client.get(f"/api/v1/policy/ml/models/{model_id}", headers=headers2)
    assert resp.status_code == 404, resp.text
