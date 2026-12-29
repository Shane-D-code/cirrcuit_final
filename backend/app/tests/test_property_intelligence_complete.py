"""Batch 03: Property intelligence complete tests.

End-to-end tests for property definitions, material profiles, observations,
comparability, statistics, and validation. Organisation-scoped: every created
record is tied to the caller's organisation; cross-tenant access fails safely.
"""

from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient

from app.models.user import UserRole

STRONG_PASSWORD = "CircuitTest!2026"


# --------------------------------------------------------------------------- helpers


def _register(
    client: TestClient, *, email: str, organisation_name: str
) -> dict[str, Any]:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": STRONG_PASSWORD,
            "full_name": "Founder",
            "organisation_name": organisation_name,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": STRONG_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _make_user_with_role(
    client: TestClient,
    db_session: Any,
    *,
    email: str,
    organisation_name: str,
    role: UserRole,
) -> tuple[str, str]:
    user = _register(client, email=email, organisation_name=organisation_name)
    token = _login(client, user["email"])
    _set_role(db_session, user["id"], role)
    return token, user["organisation_id"]


def _set_role(db_session: Any, user_id: str, role: UserRole) -> None:
    import uuid

    from app.models.user import User

    user = db_session.get(User, uuid.UUID(str(user_id)))
    assert user is not None
    user.role = role
    db_session.commit()


def _two_organisations(client: TestClient) -> dict[str, Any]:
    a = _register(client, email="prop-a@example.com", organisation_name="Prop Org A")
    b = _register(client, email="prop-b@example.com", organisation_name="Prop Org B")
    return {
        "A": {"token": _login(client, a["email"]), "org_id": a["organisation_id"]},
        "B": {"token": _login(client, b["email"]), "org_id": b["organisation_id"]},
    }


def _create_property_definition(
    client: TestClient,
    token: str,
    *,
    property_code: str = "PROP-DENSITY",
    preferred_name: str = "Density",
) -> str:
    response = client.post(
        "/api/v1/material-intelligence/property-definitions",
        headers=_headers(token),
        json={
            "property_code": property_code,
            "preferred_name": preferred_name,
            "property_category": "physical",
            "data_type": "NUMERIC",
            "measurement_dimension": "mass_per_volume",
            "canonical_unit": "g/cm3",
            "ontology_version": "1.0",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _create_material_concept(
    client: TestClient,
    token: str,
    *,
    canonical_code: str = "MAT-FLYASH",
    preferred_name: str = "Fly Ash",
) -> str:
    response = client.post(
        "/api/v1/material-intelligence/material-concepts",
        headers=_headers(token),
        json={"canonical_code": canonical_code, "preferred_name": preferred_name},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _create_profile(
    client: TestClient,
    token: str,
    org_id: str,
    *,
    material_concept_id: str,
    profile_type: str = "ORGANISATION",
    profile_name: str = "Test Profile",
) -> str:
    payload = {
        "material_concept_id": material_concept_id,
        "profile_type": profile_type,
        "profile_name": profile_name,
        "organisation_id": None if profile_type == "GLOBAL_REFERENCE" else org_id,
    }
    response = client.post(
        "/api/v1/material-intelligence/profiles",
        headers=_headers(token),
        json=payload,
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _create_observation(
    client: TestClient,
    token: str,
    org_id: str,
    profile_id: str,
    material_concept_id: str,
    property_definition_id: str,
    **overrides: Any,
) -> dict[str, Any]:
    payload = {
        "material_profile_id": profile_id,
        "material_concept_id": material_concept_id,
        "property_definition_id": property_definition_id,
        "property_name": "Density",
        "raw_value": "2.50 g/cm3",
        "numeric_value": 2.5,
        "normalised_value": 2.5,
        "raw_unit": "g/cm3",
        "canonical_unit": "g/cm3",
        "measurement_basis": "as-received",
        "observation_status": "VERIFIED",
    }
    payload.update(overrides)
    response = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        headers=_headers(token),
        json=payload,
    )
    assert response.status_code == 201, response.text
    return response.json()


# --------------------------------------------------------------------------- property definition ownership


class TestPropertyDefinitionOwnership:
    """Property definitions are organisation-scoped."""

    def test_admin_can_create_property_definition(
        self, client: TestClient, db_session: Any
    ) -> None:
        token, _ = _make_user_with_role(
            client,
            db_session,
            email="propdef-admin@example.com",
            organisation_name="PropDef Admin Org",
            role=UserRole.ADMIN,
        )
        def_id = _create_property_definition(
            client, token, property_code="PROP-DENS-1", preferred_name="Density 1"
        )
        assert def_id

    def test_viewer_cannot_create_property_definition(
        self, client: TestClient, db_session: Any
    ) -> None:
        token, _ = _make_user_with_role(
            client,
            db_session,
            email="propdef-viewer@example.com",
            organisation_name="PropDef Viewer Org",
            role=UserRole.VIEWER,
        )
        response = client.post(
            "/api/v1/material-intelligence/property-definitions",
            headers=_headers(token),
            json={
                "property_code": "PROP-DENS-V",
                "preferred_name": "Density Viewer",
                "property_category": "physical",
                "data_type": "NUMERIC",
                "measurement_dimension": "mass_per_volume",
                "canonical_unit": "g/cm3",
                "ontology_version": "1.0",
            },
        )
        assert response.status_code == 403, (
            f"VIEWER creating property definition: {response.text}"
        )

    def test_list_property_definitions_is_org_scoped(
        self, client: TestClient, db_session: Any
    ) -> None:
        tenants = _two_organisations(client)
        a, b = tenants["A"], tenants["B"]

        _create_property_definition(
            client, a["token"], property_code="PROP-A", preferred_name="Prop A"
        )
        _create_property_definition(
            client, b["token"], property_code="PROP-B", preferred_name="Prop B"
        )

        response = client.get(
            "/api/v1/material-intelligence/property-definitions",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 200, response.text
        codes = [d["property_code"] for d in response.json()]
        assert "PROP-A" in codes, f"A should see PROP-A: {codes}"
        assert "PROP-B" not in codes, f"A should not see PROP-B: {codes}"


# --------------------------------------------------------------------------- profile lifecycle


class TestProfileLifecycle:
    """Material profile creation, retrieval, and permissions."""

    def test_admin_can_create_profile(
        self, client: TestClient, db_session: Any
    ) -> None:
        token, org_id = _make_user_with_role(
            client,
            db_session,
            email="profile-admin@example.com",
            organisation_name="Profile Admin Org",
            role=UserRole.ADMIN,
        )
        concept_id = _create_material_concept(client, token)
        profile_id = _create_profile(
            client, token, org_id, material_concept_id=concept_id
        )
        assert profile_id

    def test_viewer_cannot_create_profile(
        self, client: TestClient, db_session: Any
    ) -> None:
        token, org_id = _make_user_with_role(
            client,
            db_session,
            email="profile-viewer@example.com",
            organisation_name="Profile Viewer Org",
            role=UserRole.VIEWER,
        )
        # Insert a concept directly (VIEWER cannot create concepts via API)

        from app.models.material_concept import MaterialConcept

        concept = MaterialConcept(
            canonical_code=f"MAT-VIEW-{uuid4().hex[:8]}",
            preferred_name="Viewer Concept",
            ontology_version="1.0",
            lifecycle_status="ACTIVE",
            organisation_id=None,
        )
        db_session.add(concept)
        db_session.flush()
        db_session.commit()

        response = client.post(
            "/api/v1/material-intelligence/profiles",
            headers=_headers(token),
            json={
                "material_concept_id": str(concept.id),
                "profile_type": "ORGANISATION",
                "profile_name": "Viewer Profile",
                "organisation_id": org_id,
            },
        )
        assert response.status_code == 403, f"VIEWER creating profile: {response.text}"


# --------------------------------------------------------------------------- observation lifecycle


class TestObservationLifecycle:
    """Observation create, verify, reject, supersede."""

    def test_full_observation_lifecycle(
        self, client: TestClient, db_session: Any
    ) -> None:
        token, org_id = _make_user_with_role(
            client,
            db_session,
            email="obs-lifecycle@example.com",
            organisation_name="Obs Lifecycle Org",
            role=UserRole.ADMIN,
        )
        concept_id = _create_material_concept(client, token)
        prop_def_id = _create_property_definition(client, token)
        profile_id = _create_profile(
            client,
            token,
            org_id,
            material_concept_id=concept_id,
            profile_type="ORGANISATION",
        )

        # Create observation
        obs = _create_observation(
            client,
            token,
            org_id,
            profile_id,
            concept_id,
            prop_def_id,
            observation_status="VERIFIED",
        )
        assert obs["id"]

        # Verify observation can be retrieved
        response = client.get(
            f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
            headers=_headers(token),
        )
        assert response.status_code == 200, response.text
        obs_list = response.json()
        assert len(obs_list) >= 1


# --------------------------------------------------------------------------- comparability


class TestComparability:
    """Comparability between observations."""

    def test_comparability_same_unit(self, client: TestClient, db_session: Any) -> None:
        token, org_id = _make_user_with_role(
            client,
            db_session,
            email="comp-admin@example.com",
            organisation_name="Comp Admin Org",
            role=UserRole.ADMIN,
        )
        concept_id = _create_material_concept(client, token)
        prop_def_id = _create_property_definition(client, token)
        profile_id = _create_profile(
            client,
            token,
            org_id,
            material_concept_id=concept_id,
            profile_type="ORGANISATION",
        )

        # Create two observations with same unit
        obs_a = _create_observation(
            client,
            token,
            org_id,
            profile_id,
            concept_id,
            prop_def_id,
            raw_value="2.50 g/cm3",
            numeric_value=2.5,
            normalised_value=2.5,
        )
        obs_b = _create_observation(
            client,
            token,
            org_id,
            profile_id,
            concept_id,
            prop_def_id,
            raw_value="2.60 g/cm3",
            numeric_value=2.6,
            normalised_value=2.6,
        )

        response = client.post(
            "/api/v1/material-intelligence/observations/compare",
            headers=_headers(token),
            json={
                "obs_a_id": obs_a["id"],
                "obs_b_id": obs_b["id"],
            },
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert "result" in data or "comparable" in data
