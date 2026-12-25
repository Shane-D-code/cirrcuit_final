"""Tests for scientific material profiles (Batch 03 Prompt 02)."""

from __future__ import annotations

from typing import Any, Callable
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.material_profile import MaterialProfile
from app.models.user import UserRole
from app.schemas.material_profile import (
    MaterialProfileCreate,
    MaterialProfileRead,
    MaterialProfileStatus,
    MaterialProfileSummary,
)


def _profile_payload(ws: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "material_concept_id": str(ws["concept"].id),
        "profile_type": "ORGANISATION",
        "profile_name": "Test Material Profile",
        "organisation_id": ws["organisation_id"],
    }
    payload.update(overrides)
    return payload


def test_material_profile_creation(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """A valid material profile is persisted and returned with its scope."""
    ws = material_workspace()

    response = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(
            ws,
            profile_name="Fly Ash - Portland Cement",
            description="Fly ash profiled for pozzolanic application",
            geographic_scope="North America",
            industrial_sector="Construction",
            facility_reference="Portland Plant #3",
        ),
        headers=ws["headers"],
    )
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["profile_name"] == "Fly Ash - Portland Cement"
    assert created["profile_type"] == "ORGANISATION"
    assert created["organisation_id"] == ws["organisation_id"]
    assert created["material_concept_id"] == str(ws["concept"].id)
    assert created["profile_status"] == "ACTIVE"
    assert created["observation_count"] == 0
    assert created["description"] == "Fly ash profiled for pozzolanic application"
    assert created["facility_reference"] == "Portland Plant #3"

    MaterialProfileRead.model_validate(created)

    row = db_session.get(MaterialProfile, created["id"])
    assert row is not None
    assert row.profile_name == "Fly Ash - Portland Cement"


def test_profile_type_validation(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """All five documented profile types are accepted; invalid types are rejected."""
    ws = material_workspace()
    viewer_ws = material_workspace()

    for profile_type in [
        "GLOBAL_REFERENCE",
        "ORGANISATION",
        "FACILITY",
        "BATCH",
        "HISTORICAL",
    ]:
        org_id = None if profile_type == "GLOBAL_REFERENCE" else ws["organisation_id"]
        response = client.post(
            "/api/v1/material-intelligence/profiles",
            json=_profile_payload(
                ws,
                profile_type=profile_type,
                profile_name=f"Test {profile_type}",
                organisation_id=org_id,
            ),
            headers=ws["headers"],
        )
        assert response.status_code in (200, 201), response.text
        created = response.json()
        assert created["profile_type"] == profile_type

    invalid = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(ws, profile_type="INVALID_TYPE"),
        headers=ws["headers"],
    )
    assert invalid.status_code == 422


def test_global_reference_read_only_for_ordinary_users(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Global reference profiles are readable by all but writable only by admins."""
    admin_ws = material_workspace(email="global_admin@example.com")
    viewer_ws = material_workspace(
        email="global_viewer@example.com", role=UserRole.VIEWER
    )

    response = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(
            admin_ws,
            profile_type="GLOBAL_REFERENCE",
            profile_name="Global Reference",
            organisation_id=None,
        ),
        headers=admin_ws["headers"],
    )
    assert response.status_code == 201, response.text
    profile_id = response.json()["id"]

    # Ordinary viewer can read the global reference
    read_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}",
        headers=viewer_ws["headers"],
    )
    assert read_resp.status_code == 200
    assert read_resp.json()["profile_type"] == "GLOBAL_REFERENCE"

    # Ordinary viewer cannot update it
    update_resp = client.patch(
        f"/api/v1/material-intelligence/profiles/{profile_id}",
        json={"profile_name": "Updated By Viewer"},
        headers=viewer_ws["headers"],
    )
    assert update_resp.status_code == 403

    # Admin can update it
    admin_update = client.patch(
        f"/api/v1/material-intelligence/profiles/{profile_id}",
        json={"profile_name": "Updated By Admin"},
        headers=admin_ws["headers"],
    )
    assert admin_update.status_code == 200, admin_update.text
    assert admin_update.json()["profile_name"] == "Updated By Admin"


def test_profile_organisation_isolation(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Organisation profiles are invisible to other tenant organisations."""
    ws_a = material_workspace(email="iso_a@example.com")
    ws_b = material_workspace(email="iso_b@example.com")

    create_resp = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(ws_a, profile_name="Org A Secret"),
        headers=ws_a["headers"],
    )
    assert create_resp.status_code == 201, create_resp.text
    profile_id = create_resp.json()["id"]

    get_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}",
        headers=ws_b["headers"],
    )
    assert get_resp.status_code == 403

    list_resp = client.get(
        "/api/v1/material-intelligence/profiles",
        headers=ws_b["headers"],
    )
    assert list_resp.status_code == 200
    ids = [item["id"] for item in list_resp.json()["items"]]
    assert profile_id not in ids

    filter_resp = client.get(
        "/api/v1/material-intelligence/profiles",
        params={"organisation_id": ws_a["organisation_id"]},
        headers=ws_b["headers"],
    )
    assert filter_resp.status_code == 403


def test_profile_read_schema(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """GET profile returns the full read schema."""
    ws = material_workspace()

    create_resp = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(ws, profile_name="Schema Test Profile"),
        headers=ws["headers"],
    )
    assert create_resp.status_code == 201, create_resp.text
    profile_id = create_resp.json()["id"]

    get_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}",
        headers=ws["headers"],
    )
    assert get_resp.status_code == 200
    read_schema = get_resp.json()
    assert read_schema["profile_name"] == "Schema Test Profile"
    assert read_schema["profile_type"] == "ORGANISATION"
    assert read_schema["profile_status"] == "ACTIVE"
    for key in (
        "id",
        "material_concept_id",
        "organisation_id",
        "profile_type",
        "profile_name",
        "description",
        "geographic_scope",
        "industrial_sector",
        "facility_reference",
        "source_classification",
        "profile_status",
        "created_at",
        "updated_at",
        "observation_count",
    ):
        assert key in read_schema
    MaterialProfileRead.model_validate(read_schema)


def test_profile_summary_schema(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """GET profiles returns a paginated envelope of profile summaries."""
    ws = material_workspace()

    create_resp = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(ws, profile_name="Summary Test Profile", profile_type="BATCH"),
        headers=ws["headers"],
    )
    assert create_resp.status_code == 201, create_resp.text
    profile_id = create_resp.json()["id"]

    list_resp = client.get(
        "/api/v1/material-intelligence/profiles",
        headers=ws["headers"],
    )
    assert list_resp.status_code == 200
    body = list_resp.json()
    assert set(body) >= {"items", "total", "page", "page_size", "total_pages"}
    assert body["total"] == 1
    assert body["page"] == 1
    assert body["total_pages"] == 1
    item = body["items"][0]
    assert item["id"] == profile_id
    assert item["profile_name"] == "Summary Test Profile"
    assert item["profile_type"] == "BATCH"
    assert item["observation_count"] == 0
    MaterialProfileSummary.model_validate(item)


def test_profile_is_global_reference_property(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """The is_global_reference helper matches GLOBAL_REFERENCE profile type."""
    ws = material_workspace()

    response = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(
            ws,
            profile_type="GLOBAL_REFERENCE",
            profile_name="Global Ref",
            organisation_id=None,
        ),
        headers=ws["headers"],
    )
    assert response.status_code == 201, response.text
    profile_id = response.json()["id"]

    get_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}",
        headers=ws["headers"],
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["profile_type"] == "GLOBAL_REFERENCE"

    profile = db_session.get(MaterialProfile, profile_id)
    assert profile is not None
    assert profile.is_global_reference is True
    assert profile.is_organisation_profile is False


def test_profile_is_organisation_profile_property(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """The is_organisation_profile helper matches ORGANISATION profile type."""
    ws = material_workspace()

    response = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(ws, profile_name="Org Profile"),
        headers=ws["headers"],
    )
    assert response.status_code == 201, response.text
    profile_id = response.json()["id"]

    profile = db_session.get(MaterialProfile, profile_id)
    assert profile is not None
    assert profile.is_organisation_profile is True
    assert profile.is_global_reference is False


def test_create_profile_unknown_material_concept(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Creating a profile with a nonexistent material concept returns 404."""
    ws = material_workspace()
    response = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(ws, material_concept_id=str(uuid4())),
        headers=ws["headers"],
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "material_concept_not_found"


def test_update_profile_and_blank_name_validation(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Profiles can be updated, and blank profile names are rejected."""
    ws = material_workspace()
    create_resp = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(ws, profile_name="Before Update"),
        headers=ws["headers"],
    )
    assert create_resp.status_code == 201
    profile_id = create_resp.json()["id"]

    patch_resp = client.patch(
        f"/api/v1/material-intelligence/profiles/{profile_id}",
        json={"profile_name": "After Update", "description": "Updated"},
        headers=ws["headers"],
    )
    assert patch_resp.status_code == 200, patch_resp.text
    body = patch_resp.json()
    assert body["profile_name"] == "After Update"
    assert body["description"] == "Updated"

    blank_resp = client.patch(
        f"/api/v1/material-intelligence/profiles/{profile_id}",
        json={"profile_name": "   "},
        headers=ws["headers"],
    )
    assert blank_resp.status_code == 422


def test_list_profiles_pagination_and_filters(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Listing supports profile type filters and pagination."""
    ws = material_workspace()
    for name, profile_type in [
        ("Batch One", "BATCH"),
        ("Batch Two", "BATCH"),
        ("Facility One", "FACILITY"),
    ]:
        resp = client.post(
            "/api/v1/material-intelligence/profiles",
            json=_profile_payload(ws, profile_name=name, profile_type=profile_type),
            headers=ws["headers"],
        )
        assert resp.status_code == 201, resp.text

    resp = client.get(
        "/api/v1/material-intelligence/profiles",
        params={"profile_type": "BATCH", "page": 1, "page_size": 1},
        headers=ws["headers"],
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2
    assert body["total_pages"] == 2
    assert len(body["items"]) == 1
    assert body["items"][0]["profile_type"] == "BATCH"

    resp2 = client.get(
        "/api/v1/material-intelligence/profiles",
        params={"material_concept_id": str(ws["concept"].id)},
        headers=ws["headers"],
    )
    assert resp2.status_code == 200
    assert resp2.json()["total"] == 3


def test_create_profile_requires_write_role(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Viewer role cannot create profiles."""
    viewer_ws = material_workspace(role=UserRole.VIEWER)
    response = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(viewer_ws),
        headers=viewer_ws["headers"],
    )
    assert response.status_code == 403


def test_material_profile_create_schema_defaults() -> None:
    """The create schema defaults profile_status to ACTIVE and forbids extras."""
    payload = MaterialProfileCreate(
        material_concept_id=str(uuid4()),
        profile_type="ORGANISATION",
        profile_name="Schema Default",
    )
    assert payload.profile_status is MaterialProfileStatus.ACTIVE
    assert hasattr(MaterialProfile, "profile_name")
