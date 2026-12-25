from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session


def test_migrations_are_at_head_and_create_expected_schema(
    db_session: Session,
    alembic_head: str,
) -> None:
    assert alembic_head == "0008_batch04_knowledge_graph"

    tables = set(
        db_session.scalars(
            text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
        ).all()
    )
    assert {
        "alembic_version",
        "organisations",
        "users",
        "refresh_tokens",
        "audit_events",
        "material_concepts",
        "material_property_definitions",
        "material_profiles",
        "material_property_observations",
        "measurement_conditions",
        "observation_versions",
        "industrial_applications",
        "application_requirements",
        "material_application_suitability",
        "application_requirement_assessments",
        "graph_nodes",
        "graph_relationships",
        "graph_relationship_evidence",
        "graph_review_events",
        "facilities",
        "industrial_processes",
        "industrial_process_versions",
        "resource_flows",
        "industrial_symbiosis_pathways",
        "pathway_stages",
    }.issubset(tables)


def test_postgis_extension_is_installed(db_session: Session) -> None:
    version = db_session.scalar(
        text("SELECT extversion FROM pg_extension WHERE extname = 'postgis'")
    )

    assert version is not None
    assert str(version).startswith("3.")


def test_uuid_and_utc_timestamp_defaults_are_applied(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    db_session: Session,
) -> None:
    user = register_organisation()["user"]

    row = db_session.execute(
        text("SELECT id, created_at, updated_at FROM users WHERE id = :id"),
        {"id": user["id"]},
    ).one()
    assert str(row.id) == user["id"]
    assert row.created_at.tzinfo is not None
    assert row.updated_at.tzinfo is not None


def test_audit_events_are_append_only_at_database_level(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    db_session: Session,
) -> None:
    register_organisation()
    before_count = db_session.scalar(text("SELECT count(*) FROM audit_events"))
    assert before_count and before_count > 0

    with pytest.raises(DBAPIError, match="append-only"), db_session.begin_nested():
        db_session.execute(text("UPDATE audit_events SET action = 'tampered'"))

    with pytest.raises(DBAPIError, match="append-only"), db_session.begin_nested():
        db_session.execute(text("DELETE FROM audit_events"))

    after_count = db_session.scalar(text("SELECT count(*) FROM audit_events"))
    assert after_count == before_count
