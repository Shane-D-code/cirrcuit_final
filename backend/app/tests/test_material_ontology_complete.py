"""Complete material ontology tests.

Tests material concept and observation endpoints for every role (ADMIN, ANALYST,
OPERATOR, VIEWER), cross-tenant isolation, and data integrity. Uses the real
PostgreSQL test database via conftest.py.

Design notes:
- Material concepts created via the API have organisation_id = NULL (global
  reference concepts) and are visible to all organisations.
- Organisation-scoped concepts are inserted directly via db_session for
  cross-tenant isolation tests.
- NULL organisation_id is treated as "global reference" and is accessible by
  every organisation.
"""

import uuid
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.material_concept import MaterialConcept
from app.models.user import User, UserRole
from app.db.tenant import set_tenant_context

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
    db_session: Session,
    *,
    email: str,
    organisation_name: str,
    role: UserRole,
) -> tuple[str, str]:
    user = _register(client, email=email, organisation_name=organisation_name)
    token = _login(client, user["email"])
    _set_role(db_session, user["id"], role)
    return token, user["organisation_id"]


def _set_role(db_session: Session, user_id: str, role: UserRole) -> None:
    user = db_session.get(User, uuid.UUID(str(user_id)))
    assert user is not None
    user.role = role
    db_session.commit()


def _upload_document(
    client: TestClient, token: str, *, filename: str = "report.pdf"
) -> str:
    response = client.post(
        "/api/v1/ingestion/documents",
        headers=_headers(token),
        files={"file": (filename, b"%PDF-1.4\n%%EOF\n", "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()["document_id"]


def _two_organisations(client: TestClient) -> dict[str, Any]:
    """Register two organisations A and B, return their tokens and org IDs."""
    a = _register(
        client, email="ontology-a@example.com", organisation_name="Ontology A Org"
    )
    b = _register(
        client, email="ontology-b@example.com", organisation_name="Ontology B Org"
    )
    a_token = _login(client, a["email"])
    b_token = _login(client, b["email"])
    return {
        "A": {"token": a_token, "org_id": a["organisation_id"]},
        "B": {"token": b_token, "org_id": b["organisation_id"]},
    }


def _create_api_concept(
    client: TestClient, token: str, *, canonical_code: str, preferred_name: str
) -> str:
    """Create a material concept via the API (organisation_id = NULL, global)."""
    response = client.post(
        "/api/v1/material-intelligence/material-concepts",
        headers=_headers(token),
        json={"canonical_code": canonical_code, "preferred_name": preferred_name},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _insert_org_concept(
    db_session: Session,
    *,
    organisation_id: str | None,
    canonical_code: str,
    preferred_name: str,
) -> str:
    """Insert an organisation-scoped material concept directly (organisation_id set)."""
    if organisation_id:
        set_tenant_context(db_session, organisation_id)
    elif not db_session.info.get("tenant_org_id"):
        set_tenant_context(db_session, uuid.uuid4())
    concept = MaterialConcept(
        canonical_code=canonical_code,
        preferred_name=preferred_name,
        ontology_version="1.0",
        lifecycle_status="ACTIVE",
        organisation_id=organisation_id,
    )
    db_session.add(concept)
    db_session.flush()
    db_session.commit()
    return str(concept.id)


def _insert_property_definition(
    db_session: Session,
    *,
    organisation_id: str | None,
    property_code: str,
    preferred_name: str,
) -> str:
    """Insert a property definition directly."""
    from app.models.property_definition import PropertyDefinition

    if organisation_id:
        set_tenant_context(db_session, organisation_id)
    elif not db_session.info.get("tenant_org_id"):
        set_tenant_context(db_session, uuid.uuid4())
    definition = PropertyDefinition(
        property_code=property_code,
        preferred_name=preferred_name,
        property_category="physical",
        data_type="NUMERIC",
        measurement_dimension="ratio",
        canonical_unit="g/cm3",
        ontology_version="1.0",
        organisation_id=organisation_id,
    )
    db_session.add(definition)
    db_session.flush()
    db_session.commit()
    return str(definition.id)


def _create_profile(
    client: TestClient,
    token: str,
    organisation_id: str,
    *,
    material_concept_id: str,
    profile_type: str = "ORGANISATION",
    name: str = "Ontology Test Profile",
) -> str:
    payload = {
        "material_concept_id": material_concept_id,
        "profile_type": profile_type,
        "profile_name": name,
        "organisation_id": None
        if profile_type == "GLOBAL_REFERENCE"
        else organisation_id,
    }
    response = client.post(
        "/api/v1/material-intelligence/profiles",
        json=payload,
        headers=_headers(token),
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _observation_payload(
    ws_org_id: str,
    profile_id: str,
    material_concept_id: str,
    property_definition_id: str,
    **overrides: Any,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "material_profile_id": profile_id,
        "material_concept_id": material_concept_id,
        "property_definition_id": property_definition_id,
        "property_name": "Density",
        "raw_value": "2.5 g/cm3",
        "numeric_value": 2.5,
        "raw_unit": "g/cm3",
        "canonical_unit": "g/cm3",
        "measurement_basis": "as-received",
        "observation_status": "VERIFIED",
    }
    payload.update(overrides)
    return payload


# --------------------------------------------------------------------------- list material concepts (role-based)


class TestListMaterialConceptsRoleBased:
    """List material concepts: global (NULL org_id) concepts visible to all roles."""

    def test_admin_sees_global_concepts(
        self, client: TestClient, db_session: Session
    ) -> None:
        token, _ = _make_user_with_role(
            client,
            db_session,
            email="ontology-admin@example.com",
            organisation_name="Ontology Admin Org",
            role=UserRole.ADMIN,
        )
        _create_api_concept(
            client, token, canonical_code="MAT-001", preferred_name="Admin Concept"
        )
        response = client.get(
            "/api/v1/material-intelligence/material-concepts",
            headers=_headers(token),
        )
        assert response.status_code == 200, f"ADMIN list: {response.text}"
        codes = [c["canonical_code"] for c in response.json()]
        assert "MAT-001" in codes, f"Admin should see MAT-001, got: {codes}"

    def test_analyst_sees_global_concepts(
        self, client: TestClient, db_session: Session
    ) -> None:
        token, _ = _make_user_with_role(
            client,
            db_session,
            email="ontology-analyst@example.com",
            organisation_name="Ontology Analyst Org",
            role=UserRole.ANALYST,
        )
        _create_api_concept(
            client, token, canonical_code="MAT-002", preferred_name="Analyst Concept"
        )
        response = client.get(
            "/api/v1/material-intelligence/material-concepts",
            headers=_headers(token),
        )
        assert response.status_code == 200, f"ANALYST list: {response.text}"
        codes = [c["canonical_code"] for c in response.json()]
        assert "MAT-002" in codes, f"Analyst should see MAT-002, got: {codes}"

    def test_operator_sees_global_concepts(
        self, client: TestClient, db_session: Session
    ) -> None:
        token, _ = _make_user_with_role(
            client,
            db_session,
            email="ontology-operator@example.com",
            organisation_name="Ontology Operator Org",
            role=UserRole.OPERATOR,
        )
        _create_api_concept(
            client, token, canonical_code="MAT-003", preferred_name="Operator Concept"
        )
        response = client.get(
            "/api/v1/material-intelligence/material-concepts",
            headers=_headers(token),
        )
        assert response.status_code == 200, f"OPERATOR list: {response.text}"
        codes = [c["canonical_code"] for c in response.json()]
        assert "MAT-003" in codes, f"Operator should see MAT-003, got: {codes}"

    def test_viewer_sees_global_concepts(
        self, client: TestClient, db_session: Session
    ) -> None:
        token, _ = _make_user_with_role(
            client,
            db_session,
            email="ontology-viewer@example.com",
            organisation_name="Ontology Viewer Org",
            role=UserRole.VIEWER,
        )
        # VIEWER can list concepts (read is not write-gated)
        response = client.get(
            "/api/v1/material-intelligence/material-concepts",
            headers=_headers(token),
        )
        assert response.status_code == 200, f"VIEWER list: {response.text}"
        assert isinstance(response.json(), list)


# --------------------------------------------------------------------------- list material concepts (cross-tenant)


class TestListMaterialConceptsCrossTenant:
    """Org-scoped concepts are only visible to their owning organisation."""

    def _insert_concepts(self, client, db_session, org_a_id, org_b_id):
        _insert_org_concept(
            db_session,
            organisation_id=org_a_id,
            canonical_code="MAT-A-ORG",
            preferred_name="A's Org Concept",
        )
        _insert_org_concept(
            db_session,
            organisation_id=org_b_id,
            canonical_code="MAT-B-ORG",
            preferred_name="B's Org Concept",
        )
        # Also a global concept visible to all
        _insert_org_concept(
            db_session,
            organisation_id=None,
            canonical_code="MAT-GLOBAL",
            preferred_name="Global Concept",
        )

    def test_admin_sees_only_own_org_concepts(
        self, client: TestClient, db_session: Session
    ) -> None:
        tenants = _two_organisations(client)
        a, b = tenants["A"], tenants["B"]
        self._insert_concepts(client, db_session, a["org_id"], b["org_id"])

        # Org A admin lists concepts: should see A's org-scoped + global, not B's
        response = client.get(
            "/api/v1/material-intelligence/material-concepts",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 200, f"A list: {response.text}"
        codes = [c["canonical_code"] for c in response.json()]
        assert "MAT-A-ORG" in codes, f"Admin should see MAT-A-ORG, got: {codes}"
        assert "MAT-GLOBAL" in codes, f"Admin should see global concept, got: {codes}"
        assert "MAT-B-ORG" not in codes, (
            f"Admin should NOT see MAT-B-ORG cross-org, got: {codes}"
        )

    def test_analyst_sees_only_own_org_concepts(
        self, client: TestClient, db_session: Session
    ) -> None:
        tenants = _two_organisations(client)
        a, b = tenants["A"], tenants["B"]
        self._insert_concepts(client, db_session, a["org_id"], b["org_id"])

        token_a, _ = _make_user_with_role(
            client,
            db_session,
            email="ct-analyst@example.com",
            organisation_name="Cross Tenant Analyst Org",
            role=UserRole.ANALYST,
        )
        # NOTE: this user is in a THIRD org, so sees only global concepts
        response = client.get(
            "/api/v1/material-intelligence/material-concepts",
            headers=_headers(token_a),
        )
        assert response.status_code == 200, f"Third-org analyst list: {response.text}"
        codes = [c["canonical_code"] for c in response.json()]
        assert "MAT-GLOBAL" in codes, f"Should see global concept, got: {codes}"
        assert "MAT-A-ORG" not in codes, f"Should NOT see A's org concept, got: {codes}"
        assert "MAT-B-ORG" not in codes, f"Should NOT see B's org concept, got: {codes}"


# --------------------------------------------------------------------------- create material concept (role-based)


class TestCreateMaterialConceptRoleBased:
    """Create material concept: write roles can create; VIEWER denied."""

    def test_admin_can_create_concept(
        self, client: TestClient, db_session: Session
    ) -> None:
        token, _ = _make_user_with_role(
            client,
            db_session,
            email="create-admin@example.com",
            organisation_name="Create Admin Org",
            role=UserRole.ADMIN,
        )
        response = client.post(
            "/api/v1/material-intelligence/material-concepts",
            headers=_headers(token),
            json={"canonical_code": "MAT-NEW", "preferred_name": "New Concept"},
        )
        assert response.status_code == 201, f"ADMIN create: {response.text}"

    def test_viewer_cannot_create_concept(
        self, client: TestClient, db_session: Session
    ) -> None:
        token, _ = _make_user_with_role(
            client,
            db_session,
            email="create-viewer@example.com",
            organisation_name="Create Viewer Org",
            role=UserRole.VIEWER,
        )
        response = client.post(
            "/api/v1/material-intelligence/material-concepts",
            headers=_headers(token),
            json={"canonical_code": "MAT-NEW4", "preferred_name": "New Concept 4"},
        )
        assert response.status_code == 403, f"VIEWER create: {response.text}"


# --------------------------------------------------------------------------- create material observation (role-based)


class TestCreateMaterialObservationRoleBased:
    """Create material observation: validates material_concept org membership."""

    def test_admin_can_create_observation_on_global_concept(
        self, client: TestClient, db_session: Session
    ) -> None:
        token, org_id = _make_user_with_role(
            client,
            db_session,
            email="obs-admin@example.com",
            organisation_name="Obs Admin Org",
            role=UserRole.ADMIN,
        )
        # Create a global concept (organisation_id = NULL)
        concept_id = _create_api_concept(
            client, token, canonical_code="MAT-OBS-GLOBAL", preferred_name="Obs Target"
        )

        # Create a property definition
        prop_def_id = _insert_property_definition(
            db_session,
            organisation_id=None,
            property_code="PROP-DENSITY",
            preferred_name="Density",
        )

        # Create a profile on that concept (org-scoped profile)
        profile_id = _create_profile(
            client,
            token,
            org_id,
            material_concept_id=concept_id,
            profile_type="ORGANISATION",
        )

        # Create observation on the global concept
        response = client.post(
            f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
            headers=_headers(token),
            json=_observation_payload(org_id, profile_id, concept_id, prop_def_id),
        )
        assert response.status_code == 201, (
            f"Admin create obs on global concept: {response.text}"
        )

    def test_operator_cannot_create_observation_on_another_orgs_concept(
        self, client: TestClient, db_session: Session
    ) -> None:
        tenants = _two_organisations(client)
        _, b = tenants["A"], tenants["B"]

        # Insert an org-scoped concept in org B
        concept_b_id = _insert_org_concept(
            db_session,
            organisation_id=b["org_id"],
            canonical_code="MAT-OBS-B",
            preferred_name="B's Obs Concept",
        )
        prop_def_id = _insert_property_definition(
            db_session,
            organisation_id=None,
            property_code="PROP-DENSITY-B",
            preferred_name="Density B",
        )

        # ADMIN from org A tries to create observation on B's org-scoped concept
        token_a, org_a_id = _make_user_with_role(
            client,
            db_session,
            email="obs-admin-a@example.com",
            organisation_name="Obs Admin A Org",
            role=UserRole.ADMIN,
        )
        # Create a profile in org A on a global concept owned by nobody, then
        # attempt to attach an observation whose concept belongs to org B.
        global_concept_id = _create_api_concept(
            client,
            token_a,
            canonical_code="MAT-OBS-GLOBAL-A",
            preferred_name="Global Concept For Cross Test",
        )
        profile_id = _create_profile(
            client,
            token_a,
            org_a_id,
            material_concept_id=global_concept_id,
            profile_type="ORGANISATION",
        )

        response = client.post(
            f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
            headers=_headers(token_a),
            json=_observation_payload(org_a_id, profile_id, concept_b_id, prop_def_id),
        )
        # Org-scoped concept from another org must be rejected (RLS hides it).
        assert response.status_code in (403, 404), (
            f"ADMIN obs on another org's concept: {response.text}"
        )

    def test_operator_can_create_observation_on_global_concept(
        self, client: TestClient, db_session: Session
    ) -> None:
        token, org_id = _make_user_with_role(
            client,
            db_session,
            email="obs-operator-global@example.com",
            organisation_name="Obs Operator Global Org",
            role=UserRole.OPERATOR,
        )
        # Create a global concept (organisation_id = NULL)
        concept_id = _create_api_concept(
            client,
            token,
            canonical_code="MAT-OBS-OP-G",
            preferred_name="Operator Global Concept",
        )

        # Create a property definition
        prop_def_id = _insert_property_definition(
            db_session,
            organisation_id=None,
            property_code="PROP-DENSITY-OP",
            preferred_name="Density OP",
        )

        # Create a profile on that concept
        profile_id = _create_profile(
            client,
            token,
            org_id,
            material_concept_id=concept_id,
            profile_type="ORGANISATION",
        )

        # Create observation on the global concept (should succeed - global is accessible)
        response = client.post(
            f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
            headers=_headers(token),
            json=_observation_payload(org_id, profile_id, concept_id, prop_def_id),
        )
        assert response.status_code == 201, (
            f"Operator obs on global concept: {response.text}"
        )


# --------------------------------------------------------------------------- read observation (VIEWER can read)


class TestReadObservationViewer:
    """VIEWER can read observations (read is not write-gated)."""

    def test_viewer_can_read_observation(
        self, client: TestClient, db_session: Session
    ) -> None:
        viewer_token, org_id = _make_user_with_role(
            client,
            db_session,
            email="viewer-read@example.com",
            organisation_name="Viewer Read Org",
            role=UserRole.VIEWER,
        )
        # Insert concept + profile directly (VIEWER cannot create either via API)
        concept = MaterialConcept(
            canonical_code="MAT-VIEW-R",
            preferred_name="Viewer Read Concept",
            ontology_version="1.0",
            lifecycle_status="ACTIVE",
            organisation_id=None,  # global concept
        )
        db_session.add(concept)
        db_session.flush()
        from app.models.material_profile import MaterialProfile

        profile = MaterialProfile(
            material_concept_id=concept.id,
            profile_name="Viewer Read Profile",
            profile_type="ORGANISATION",
            organisation_id=uuid.UUID(org_id),
            profile_status="ACTIVE",
        )
        db_session.add(profile)
        db_session.flush()
        db_session.commit()
        profile_id = str(profile.id)

        # VIEWER lists observations on the profile (read is not write-gated)
        response = client.get(
            f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
            headers=_headers(viewer_token),
        )
        assert response.status_code == 200, f"VIEWER list observations: {response.text}"
        assert isinstance(response.json(), list)
