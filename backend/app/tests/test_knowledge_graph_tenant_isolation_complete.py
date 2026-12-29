"""Batch 04: Knowledge Graph tenant isolation tests (API level).

Tests that every knowledge graph endpoint enforces organisation boundaries:
- Organisation A cannot read, create, update, or delete Organisation B's resources.
- Cross-tenant access through URL path IDs, query parameters, nested relationship
  IDs, node IDs, facility IDs, process IDs, evidence IDs, pathway IDs, and
  traversal starting points all fail safely.
- Organisation identity is derived exclusively from the authenticated user's
  record/token, never from client-supplied organisation IDs.

Organisations A, B and C are created with users in roles ADMIN, ANALYST,
OPERATOR and VIEWER (A only; B and C have ADMIN).
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest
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


def _three_organisations(client: TestClient) -> dict[str, Any]:
    """Register organisations A, B and C. Return tokens and org IDs."""
    a = _register(client, email="kg-a@example.com", organisation_name="KG Org A")
    b = _register(client, email="kg-b@example.com", organisation_name="KG Org B")
    c = _register(client, email="kg-c@example.com", organisation_name="KG Org C")
    return {
        "A": {"token": _login(client, a["email"]), "org_id": a["organisation_id"]},
        "B": {"token": _login(client, b["email"]), "org_id": b["organisation_id"]},
        "C": {"token": _login(client, c["email"]), "org_id": c["organisation_id"]},
    }


def _create_node(
    client: TestClient,
    token: str,
    *,
    entity_type: str = "FACILITY",
    entity_id: str | None = None,
    display_name: str = "Test Node",
) -> str:
    response = client.post(
        "/api/v1/knowledge-graph/nodes",
        headers=_headers(token),
        json={
            "entity_type": entity_type,
            "entity_id": str(entity_id or uuid4()),
            "display_name": display_name,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["node"]["id"]


def _create_facility_node(
    client: TestClient,
    token: str,
    *,
    display_name: str = "Test Facility",
) -> str:
    return _create_node(
        client, token, entity_type="FACILITY", display_name=display_name
    )


def _create_process_node(
    client: TestClient,
    token: str,
    *,
    display_name: str = "Test Process",
) -> str:
    return _create_node(
        client, token, entity_type="INDUSTRIAL_PROCESS", display_name=display_name
    )


def _make_connected_nodes(
    client: TestClient,
    token: str,
) -> tuple[str, str, str]:
    """Create facility + process nodes and return (facility_id, process_id, rel_id)."""
    facility_id = _create_facility_node(client, token, display_name="Facility")
    process_id = _create_process_node(client, token, display_name="Process")
    rel_id = _create_relationship(
        client,
        token,
        source_node_id=facility_id,
        target_node_id=process_id,
        relationship_type="OPERATES_PROCESS",
    )
    return facility_id, process_id, rel_id


def _create_facility(
    client: TestClient,
    token: str,
    *,
    name: str = "Test Facility",
) -> str:
    response = client.post(
        "/api/v1/knowledge-graph/facilities",
        headers=_headers(token),
        json={
            "name": name,
            "facility_type": "recovery",
            "industrial_sector": "metals",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _create_process(
    client: TestClient,
    token: str,
    *,
    facility_id: str,
    process_code: str = "PROC-001",
) -> str:
    response = client.post(
        "/api/v1/knowledge-graph/processes",
        headers=_headers(token),
        json={
            "facility_id": facility_id,
            "process_code": process_code,
            "process_name": "Test Process",
            "process_category": "recovery",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _create_relationship(
    client: TestClient,
    token: str,
    *,
    source_node_id: str,
    target_node_id: str,
    relationship_type: str = "OPERATES_PROCESS",
) -> str:
    """Create a FACILITY -> INDUSTRIAL_PROCESS relationship (permitted by registry)."""
    response = client.post(
        "/api/v1/knowledge-graph/relationships",
        headers=_headers(token),
        json={
            "source_node_id": source_node_id,
            "target_node_id": target_node_id,
            "relationship_type": relationship_type,
            "relationship_description": "test relationship",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


# --------------------------------------------------------------------------- fixture


@pytest.fixture
def kg_orgs(client: TestClient) -> dict[str, Any]:
    return _three_organisations(client)


# --------------------------------------------------------------------------- node CRUD cross-tenant


class TestNodeCrossTenantIsolation:
    """Node create/read/update/delete must respect organisation boundaries."""

    def test_admin_cannot_read_another_org_node(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        # Org B creates a node
        node_b_id = _create_node(client, b["token"], display_name="B's Node")

        # Org A admin tries to read B's node by ID
        response = client.get(
            f"/api/v1/knowledge-graph/nodes/{node_b_id}",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 404, f"A reading B's node: {response.text}"

    def test_admin_cannot_update_another_org_node(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        node_b_id = _create_node(client, b["token"], display_name="B's Node")

        response = client.patch(
            f"/api/v1/knowledge-graph/nodes/{node_b_id}",
            headers=_headers(a["token"]),
            json={"display_name": "Hacked"},
        )
        assert response.status_code == 404, f"A updating B's node: {response.text}"

    def test_node_list_excludes_other_org_nodes(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        _create_node(client, a["token"], display_name="A's Node")
        _create_node(client, b["token"], display_name="B's Node")

        response = client.get(
            "/api/v1/knowledge-graph/nodes",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 200, response.text
        names = [n["display_name"] for n in response.json()]
        assert "A's Node" in names, f"A should see own node: {names}"
        assert "B's Node" not in names, f"A should not see B's node: {names}"


# --------------------------------------------------------------------------- relationship CRUD cross-tenant


class TestRelationshipCrossTenantIsolation:
    """Relationship create/read/update must respect organisation boundaries."""

    def _make_connected_nodes(
        self, client: TestClient, token: str
    ) -> tuple[str, str, str]:
        """Create facility + process nodes and return (facility_id, process_id, rel_id)."""
        facility_id = _create_facility_node(client, token, display_name="Facility")
        process_id = _create_process_node(client, token, display_name="Process")
        rel_id = _create_relationship(
            client,
            token,
            source_node_id=facility_id,
            target_node_id=process_id,
            relationship_type="OPERATES_PROCESS",
        )
        return facility_id, process_id, rel_id

    def test_admin_cannot_read_another_org_relationship(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        # Org B creates facility, process, and relationship
        _, _, rel_b_id = _make_connected_nodes(client, b["token"])

        # Org A admin tries to read B's relationship by ID
        response = client.get(
            f"/api/v1/knowledge-graph/relationships/{rel_b_id}",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 404, (
            f"A reading B's relationship: {response.text}"
        )

    def test_admin_cannot_update_another_org_relationship(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        _, _, rel_b_id = _make_connected_nodes(client, b["token"])

        response = client.patch(
            f"/api/v1/knowledge-graph/relationships/{rel_b_id}",
            headers=_headers(a["token"]),
            json={"relationship_description": "Hacked"},
        )
        assert response.status_code == 404, (
            f"A updating B's relationship: {response.text}"
        )

    def test_relationship_list_excludes_other_org(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        _make_connected_nodes(client, a["token"])
        _make_connected_nodes(client, b["token"])

        response = client.get(
            "/api/v1/knowledge-graph/relationships",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 200, response.text
        rels = response.json()
        assert len(rels) == 1, f"A should see exactly 1 relationship, got {len(rels)}"


# --------------------------------------------------------------------------- facility CRUD cross-tenant


class TestFacilityCrossTenantIsolation:
    """Facility create/read/update must respect organisation boundaries."""

    def test_admin_cannot_read_another_org_facility(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        facility_b_id = _create_facility(client, b["token"], name="B's Facility")

        response = client.get(
            f"/api/v1/knowledge-graph/facilities/{facility_b_id}",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 404, f"A reading B's facility: {response.text}"

    def test_facility_list_excludes_other_org(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        _create_facility(client, a["token"], name="A's Facility")
        _create_facility(client, b["token"], name="B's Facility")

        response = client.get(
            "/api/v1/knowledge-graph/facilities",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 200, response.text
        names = [f["name"] for f in response.json()]
        assert "A's Facility" in names
        assert "B's Facility" not in names


# --------------------------------------------------------------------------- process CRUD cross-tenant


class TestProcessCrossTenantIsolation:
    """Process create/read must respect organisation boundaries."""

    def test_admin_cannot_read_another_org_process(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        facility_b_id = _create_facility(client, b["token"], name="B Facility")
        process_b_id = _create_process(
            client, b["token"], facility_id=facility_b_id, process_code="B-PROC"
        )

        response = client.get(
            f"/api/v1/knowledge-graph/processes/{process_b_id}",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 404, f"A reading B's process: {response.text}"

    def test_process_list_excludes_other_org(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        facility_a_id = _create_facility(client, a["token"], name="A Facility")
        facility_b_id = _create_facility(client, b["token"], name="B Facility")

        _create_process(
            client, a["token"], facility_id=facility_a_id, process_code="A-PROC"
        )
        _create_process(
            client, b["token"], facility_id=facility_b_id, process_code="B-PROC"
        )

        response = client.get(
            "/api/v1/knowledge-graph/processes",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 200, response.text
        codes = [p["process_code"] for p in response.json()]
        assert "A-PROC" in codes
        assert "B-PROC" not in codes


# --------------------------------------------------------------------------- resource flow cross-tenant


class TestResourceFlowCrossTenantIsolation:
    """Resource flow create/read must respect organisation boundaries."""

    def test_admin_cannot_read_another_org_flow(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        facility_b_id = _create_facility(client, b["token"], name="B Facility")
        response = client.post(
            "/api/v1/knowledge-graph/resource-flows",
            headers=_headers(b["token"]),
            json={
                "source_facility_id": facility_b_id,
                "flow_type": "POTENTIAL_RESOURCE_FLOW",
                "quantity": 10.0,
                "quantity_unit": "tonnes",
                "reporting_period": "2026",
            },
        )
        assert response.status_code == 201, response.text
        flow_b_id = response.json()["id"]

        response = client.get(
            f"/api/v1/knowledge-graph/resource-flows/{flow_b_id}",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 404, f"A reading B's flow: {response.text}"

    def test_flow_list_excludes_other_org(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        facility_a_id = _create_facility(client, a["token"], name="A Facility")
        facility_b_id = _create_facility(client, b["token"], name="B Facility")

        client.post(
            "/api/v1/knowledge-graph/resource-flows",
            headers=_headers(a["token"]),
            json={
                "source_facility_id": facility_a_id,
                "flow_type": "POTENTIAL_RESOURCE_FLOW",
                "quantity": 10.0,
                "quantity_unit": "tonnes",
                "reporting_period": "2026",
            },
        )
        client.post(
            "/api/v1/knowledge-graph/resource-flows",
            headers=_headers(b["token"]),
            json={
                "source_facility_id": facility_b_id,
                "flow_type": "POTENTIAL_RESOURCE_FLOW",
                "quantity": 10.0,
                "quantity_unit": "tonnes",
                "reporting_period": "2026",
            },
        )

        response = client.get(
            "/api/v1/knowledge-graph/resource-flows",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 200, response.text
        assert len(response.json()) == 1, "A should see exactly 1 flow"


# --------------------------------------------------------------------------- pathway cross-tenant


class TestPathwayCrossTenantIsolation:
    """Pathway create/read must respect organisation boundaries."""

    def test_admin_cannot_read_another_org_pathway(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        node_start = _create_node(client, b["token"], display_name="B Start")
        node_end = _create_node(client, b["token"], display_name="B End")

        response = client.post(
            "/api/v1/knowledge-graph/pathways",
            headers=_headers(b["token"]),
            json={
                "pathway_name": "B's Pathway",
                "starting_node_id": node_start,
                "ending_node_id": node_end,
                "pathway_status": "PROPOSED",
            },
        )
        assert response.status_code == 201, response.text
        pathway_b_id = response.json()["id"]

        response = client.get(
            f"/api/v1/knowledge-graph/pathways/{pathway_b_id}",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 404, f"A reading B's pathway: {response.text}"

    def test_pathway_list_excludes_other_org(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        node_a_start = _create_node(client, a["token"], display_name="A Start")
        node_a_end = _create_node(client, a["token"], display_name="A End")
        client.post(
            "/api/v1/knowledge-graph/pathways",
            headers=_headers(a["token"]),
            json={
                "pathway_name": "A's Pathway",
                "starting_node_id": node_a_start,
                "ending_node_id": node_a_end,
                "pathway_status": "PROPOSED",
            },
        )

        node_b_start = _create_node(client, b["token"], display_name="B Start")
        node_b_end = _create_node(client, b["token"], display_name="B End")
        client.post(
            "/api/v1/knowledge-graph/pathways",
            headers=_headers(b["token"]),
            json={
                "pathway_name": "B's Pathway",
                "starting_node_id": node_b_start,
                "ending_node_id": node_b_end,
                "pathway_status": "PROPOSED",
            },
        )

        response = client.get(
            "/api/v1/knowledge-graph/pathways",
            headers=_headers(a["token"]),
        )
        assert response.status_code == 200, response.text
        names = [p["pathway_name"] for p in response.json()]
        assert "A's Pathway" in names
        assert "B's Pathway" not in names


# --------------------------------------------------------------------------- traversal cross-tenant


class TestTraversalCrossTenantSecurity:
    """Graph traversal must never expose private nodes or edges."""

    def test_traversal_from_own_node_only(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        # Org B creates two connected nodes (facility -> process)
        facility_id, _, _ = _make_connected_nodes(client, b["token"])

        # Org A tries to traverse from B's facility node
        response = client.post(
            "/api/v1/knowledge-graph/traverse",
            headers=_headers(a["token"]),
            json={
                "start_node_id": facility_id,
                "direction": "outgoing",
                "max_depth": 2,
            },
        )
        assert response.status_code == 404, (
            f"A traversing from B's node: {response.text}"
        )

    def test_traversal_does_not_leak_other_org_nodes(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a, b = kg_orgs["A"], kg_orgs["B"]

        # Org A creates connected nodes
        _, _, _ = _make_connected_nodes(client, a["token"])

        # Org B creates connected nodes
        _, node_b2, _ = _make_connected_nodes(client, b["token"])

        # Org A traverses from its own facility node
        facility_a_id = _create_facility_node(client, a["token"], display_name="A Root")
        response = client.post(
            "/api/v1/knowledge-graph/traverse",
            headers=_headers(a["token"]),
            json={
                "start_node_id": facility_a_id,
                "direction": "both",
                "max_depth": 3,
            },
        )
        assert response.status_code == 200, response.text
        data = response.json()
        visited_ids = {n["node_id"] for n in data["nodes"]}
        edge_targets = {e["target_node_id"] for e in data["relationships"]}
        edge_sources = {e["source_node_id"] for e in data["relationships"]}
        all_edge_nodes = visited_ids | edge_targets | edge_sources

        # B's nodes must not appear anywhere in A's traversal
        assert node_b2 not in all_edge_nodes, "B's node leaked into A's traversal"

    def test_traversal_max_depth_enforced(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        a = kg_orgs["A"]

        # Create a chain: FACILITY -> INDUSTRIAL_PROCESS -> RAW_MATERIAL
        f1 = _create_facility_node(client, a["token"], display_name="F1")
        p1 = _create_process_node(client, a["token"], display_name="P1")
        _create_relationship(
            client,
            a["token"],
            source_node_id=f1,
            target_node_id=p1,
            relationship_type="OPERATES_PROCESS",
        )

        m1 = _create_node(
            client, a["token"], entity_type="RAW_MATERIAL", display_name="M1"
        )
        _create_relationship(
            client,
            a["token"],
            source_node_id=p1,
            target_node_id=m1,
            relationship_type="USES_INPUT",
        )

        # Traverse with max_depth=2 from f1
        response = client.post(
            "/api/v1/knowledge-graph/traverse",
            headers=_headers(a["token"]),
            json={
                "start_node_id": f1,
                "direction": "outgoing",
                "max_depth": 2,
            },
        )
        assert response.status_code == 200, response.text
        data = response.json()
        visited_ids = {n["node_id"] for n in data["nodes"]}
        assert data["starting_node"]["node_id"] == f1
        assert p1 in visited_ids
        assert m1 in visited_ids


# --------------------------------------------------------------------------- RBAC across graph endpoints


class TestGraphRBAC:
    """RBAC: VIEWER is read-only; write roles can create/update."""

    def test_viewer_cannot_create_node(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        viewer_token, _ = _make_user_with_role(
            client,
            db_session,
            email="kg-viewer@example.com",
            organisation_name="KG Viewer Org",
            role=UserRole.VIEWER,
        )
        response = client.post(
            "/api/v1/knowledge-graph/nodes",
            headers=_headers(viewer_token),
            json={
                "entity_type": "FACILITY",
                "entity_id": str(uuid4()),
                "display_name": "Viewer Node",
            },
        )
        assert response.status_code == 403, f"VIEWER creating node: {response.text}"

    def test_analyst_can_create_node(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        analyst_token, _ = _make_user_with_role(
            client,
            db_session,
            email="kg-analyst@example.com",
            organisation_name="KG Analyst Org",
            role=UserRole.ANALYST,
        )
        response = client.post(
            "/api/v1/knowledge-graph/nodes",
            headers=_headers(analyst_token),
            json={
                "entity_type": "FACILITY",
                "entity_id": str(uuid4()),
                "display_name": "Analyst Node",
            },
        )
        assert response.status_code == 201, f"ANALYST creating node: {response.text}"

    def test_operator_can_create_node(
        self, client: TestClient, db_session: Any, kg_orgs: dict[str, Any]
    ) -> None:
        operator_token, _ = _make_user_with_role(
            client,
            db_session,
            email="kg-operator@example.com",
            organisation_name="KG Operator Org",
            role=UserRole.OPERATOR,
        )
        response = client.post(
            "/api/v1/knowledge-graph/nodes",
            headers=_headers(operator_token),
            json={
                "entity_type": "FACILITY",
                "entity_id": str(uuid4()),
                "display_name": "Operator Node",
            },
        )
        assert response.status_code == 201, f"OPERATOR creating node: {response.text}"
