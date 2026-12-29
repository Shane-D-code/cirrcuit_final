"""End-to-end checks for the ML API: training, approval, serving and job results."""

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

from sqlalchemy.orm import Session

from app.core.worker import Worker
from app.models.material_concept import MaterialConcept
from app.models.material_profile import MaterialProfile
from app.models.material_property_observation import MaterialPropertyObservation
from app.models.property_definition import PropertyDefinition
from app.models.user import UserRole
from app.modules.policy.models.model_registry import ModelRegistry


def _admin(register_organisation, login, auth_headers, set_user_role):
    reg = register_organisation(email="ml-admin@example.com")
    set_user_role(reg["user"]["id"], UserRole.ADMIN)
    headers = auth_headers(login("ml-admin@example.com")["access_token"])
    return uuid.UUID(reg["user"]["organisation_id"]), headers


def _seed_samples(db_session, organisation_id):
    """30 samples over 6 profiles where CaO = 90 - SiO2."""
    suffix = uuid.uuid4().hex[:6]
    concept = MaterialConcept(
        canonical_code=f"ML-{suffix}",
        preferred_name="Synthetic ash",
        ontology_version="1.0",
        lifecycle_status="ACTIVE",
    )
    definitions = {
        name: PropertyDefinition(
            property_code=f"{name.upper()}_{suffix}",
            preferred_name=name,
            property_category="chemical_composition",
            data_type="NUMERIC",
            canonical_unit="%",
            measurement_dimension="ratio",
            valid_measurement_units=["%"],
            is_quantitative=True,
            ontology_version="1.0",
        )
        for name in ("SiO2", "CaO")
    }
    db_session.add_all([concept, *definitions.values()])
    db_session.flush()
    for p in range(6):
        profile = MaterialProfile(
            material_concept_id=concept.id,
            organisation_id=organisation_id,
            profile_type="GLOBAL_REFERENCE",
            profile_name=f"{suffix}-{p}",
            profile_status="ACTIVE",
        )
        db_session.add(profile)
        db_session.flush()
        for i in range(5):
            sio2 = 30.0 + (p * 5 + i * 3) % 30
            for name, value in (("SiO2", sio2), ("CaO", 90.0 - sio2)):
                db_session.add(
                    MaterialPropertyObservation(
                        material_profile_id=profile.id,
                        material_concept_id=concept.id,
                        property_definition_id=definitions[name].id,
                        property_name=name,
                        raw_value=str(value),
                        numeric_value=value,
                        raw_unit="%",
                        canonical_unit="%",
                        sample_identifier=f"s{p}-{i}",
                        organisation_id=organisation_id,
                        observation_status="VERIFIED",
                        observed_at=datetime.now(UTC),
                    )
                )
    db_session.commit()


def test_train_approve_predict(
    client, register_organisation, login, auth_headers, set_user_role, db_session
):
    org, headers = _admin(register_organisation, login, auth_headers, set_user_role)
    _seed_samples(db_session, org)
    predict = {"target_property": "SiO2", "input_features": {"CaO": 55.0}}

    trained = client.post(
        "/api/v1/predictions/property/train",
        json={"target_property": "SiO2"},
        headers=headers,
    )
    assert trained.status_code == 200, trained.text
    body = trained.json()
    assert body["beats_baseline"] is True
    assert body["split_strategy"] == "repeated_grouped_by_material_profile"

    # A candidate model is not served.
    before = client.post(
        "/api/v1/predictions/property/predict", json=predict, headers=headers
    )
    assert before.json()["prediction_method"] == "historical_mean"

    toggled = client.post(
        f"/api/v1/ml-intelligence/models/{body['model_id']}/toggle", headers=headers
    )
    assert toggled.status_code == 200, toggled.text

    after = client.post(
        "/api/v1/predictions/property/predict", json=predict, headers=headers
    ).json()
    assert after["prediction_method"] == "random_forest"
    assert abs(after["predicted_value"] - 35.0) < 4

    cards = client.get("/api/v1/ml-intelligence/models", headers=headers).json()
    assert body["model_id"] in [c["model_id"] for c in cards]


def test_classify_job_result_is_saved(
    client, register_organisation, login, auth_headers, set_user_role, db_session
):
    _, headers = _admin(register_organisation, login, auth_headers, set_user_role)
    job = client.post(
        "/api/v1/ml-intelligence/classify", json={"SiO2": 35}, headers=headers
    )
    assert job.status_code == 202, job.text
    job_id = job.json()["job_id"]

    # The worker must share the test transaction to see the uncommitted job.
    connection = db_session.connection()
    Worker(
        worker_id="test",
        session_factory=lambda: Session(
            bind=connection, join_transaction_mode="create_savepoint"
        ),
    )._process_job(uuid.UUID(job_id))

    status = client.get(
        f"/api/v1/ml-intelligence/classify/jobs/{job_id}", headers=headers
    ).json()
    assert status["status"].lower() == "completed", status
    assert status["suggestion"]["abstain_reason"] == "classifier not registered"


def test_previously_crashing_endpoints(
    client, register_organisation, login, auth_headers, set_user_role, db_session
):
    org, headers = _admin(register_organisation, login, auth_headers, set_user_role)
    _seed_samples(db_session, org)
    missing = uuid.uuid4()

    def call(method, path, expected, **kwargs):
        response = client.request(method, f"/api/v1{path}", headers=headers, **kwargs)
        assert response.status_code == expected, f"{path}: {response.text}"
        return response.json()

    call(
        "POST",
        "/ml-intelligence/datasets/extract",
        201,
        params={"dataset_name": "d", "version": "1"},
    )
    assert call("GET", "/ml-intelligence/datasets", 200)[0]["record_count"] == 60
    assert call("POST", "/ml-intelligence/features/extract", 200)["row_count"] == 12
    call("GET", f"/forecasts/{missing}/accuracy", 200)
    call("GET", "/drift/records", 200)
    call(
        "POST",
        "/drift/detect",
        404,
        params={"model_id": str(missing), "feature_name": "x"},
        json={"reference_values": [1], "current_values": [2]},
    )
    call("GET", f"/exchange/orders/{missing}/fulfilment-risk", 404)
    call("GET", f"/exchange/shipments/{missing}/fulfilment-risk", 404)
    call(
        "POST",
        "/exchange/alerts",
        422,
        params={"alert_type": "risk", "severity": "nope", "title": "t"},
    )
    call("GET", "/ml-intelligence/extraction-results/pending-review", 200)


def test_global_model_requires_platform_operator_and_tenant_opt_in(
    client,
    register_organisation,
    login,
    auth_headers,
    set_user_role,
    db_session,
    monkeypatch,
):
    registration = register_organisation(email="global-model-admin@example.com")
    user_id = uuid.UUID(registration["user"]["id"])
    org = uuid.UUID(registration["user"]["organisation_id"])
    set_user_role(str(user_id), UserRole.ADMIN)
    headers = auth_headers(login("global-model-admin@example.com")["access_token"])
    model = ModelRegistry(
        organisation_id=None,
        model_name="property:SiO2_pct",
        model_version="cv-passing-1",
        model_type="regressor",
        deployment_status="candidate",
        approval_status="candidate",
        artefact_path=f"{org}/model.joblib",
        artefact_hash="0" * 64,
        evaluation_config={"beats_baseline": True},
        evaluation_metrics={"average_r2": 0.2},
    )
    db_session.add(model)
    db_session.commit()

    denied = client.post(
        f"/api/v1/ml-intelligence/models/{model.id}/toggle", headers=headers
    )
    assert denied.status_code == 403, denied.text
    assert model.deployment_status == "candidate"

    import app.api.v1.endpoints.ml_intelligence.extraction as extraction_endpoint

    monkeypatch.setattr(
        extraction_endpoint,
        "get_settings",
        lambda: SimpleNamespace(platform_operator_user_ids=[str(user_id)]),
    )
    approved = client.post(
        f"/api/v1/ml-intelligence/models/{model.id}/toggle", headers=headers
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["deployment_status"] == "approved"

    opted_in = client.post(
        f"/api/v1/ml-intelligence/reference-models/{model.id}/opt-in",
        headers=headers,
    )
    assert opted_in.status_code == 200, opted_in.text
    assert opted_in.json()["model_version"] == "cv-passing-1"
    cards = client.get("/api/v1/ml-intelligence/models", headers=headers).json()
    assert next(card for card in cards if card["model_id"] == str(model.id))["enabled"]

    opted_out = client.delete(
        f"/api/v1/ml-intelligence/reference-models/{model.id}/opt-in",
        headers=headers,
    )
    assert opted_out.status_code == 200, opted_out.text

    assert client.post(
        f"/api/v1/ml-intelligence/reference-models/{model.id}/opt-in",
        headers=headers,
    ).status_code == 200
    other = register_organisation(email="other-reference-model-admin@example.com")
    other_id = other["user"]["id"]
    set_user_role(other_id, UserRole.ADMIN)
    other_headers = auth_headers(login("other-reference-model-admin@example.com")["access_token"])
    other_cards = client.get("/api/v1/ml-intelligence/models", headers=other_headers).json()
    assert not next(card for card in other_cards if card["model_id"] == str(model.id))["enabled"]
    cross_tenant_opt_out = client.delete(
        f"/api/v1/ml-intelligence/reference-models/{model.id}/opt-in",
        headers=other_headers,
    )
    assert cross_tenant_opt_out.status_code == 404
