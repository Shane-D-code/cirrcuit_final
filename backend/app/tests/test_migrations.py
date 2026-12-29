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
    assert alembic_head == "0049_ml_model_type_names"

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
        "material_aliases",
        "material_property_definitions",
        "material_profiles",
        "material_property_observations",
        "measurement_conditions",
        "observation_versions",
        "industrial_applications",
        "application_requirements",
        "application_requirement_versions",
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
        "standards",
        "standard_editions",
        "standard_clauses",
        "assessment_reports",
        "assessment_snapshots",
        "organisation_memberships",
        "organisation_invitations",
        "evidence_access_grants",
        "permits",
        "supply_listings",
        "demand_listings",
        "listing_audit_events",
        "delivery_locations",
        "match_scoring_configs",
        "match_cost_assumption_profiles",
        "match_runs",
        "match_results",
        "match_decisions",
        "quote_requests",
        "offer_revisions",
        "orders",
        "order_status_history",
        "notification_events",
        "notification_deliveries",
        # Module A — background workers
        "queued_jobs",
        # Module B — transactional outbox
        "outbox_events",
        # Module C — notifications
        "notification_preferences",
        "notification_templates",
        # Module E — security hardening
        "mfa_secrets",
        "user_sessions",
        "csrf_tokens",
        # Phase 8 — Policy Intelligence (Milestone 8A)
        "regulatory_authorities",
        "regulatory_sources",
        "policy_documents",
        "policy_document_versions",
        "policy_amendments",
        "policy_ingestion_history",
        "material_categories",
        "industrial_activities",
        "regulatory_entity_types",
        "jurisdictions",
        "required_evidence_types",
        "policy_clauses",
        "policy_clause_versions",
        "policy_extractions",
        "extraction_reviews",
        # Phase 8 — Policy Intelligence (Milestone 8B)
        "policy_obligations",
        "policy_obligation_versions",
        "policy_obligation_reviews",
        "applicability_rules",
        "applicability_conditions",
        "applicability_rule_versions",
        "applicability_rule_reviews",
        "organisation_compliance_profiles",
        "facility_compliance_profiles",
        "compliance_assessments",
        "compliance_findings",
        "compliance_evidence",
        "compliance_reviews",
        # Phase 8 — Policy Intelligence (Milestone 8C)
        "model_registry",
        "reference_model_subscriptions",
        "dataset_versions",
        "evaluation_results",
        "policy_embeddings",
        "retrieval_queries",
        # Phase 8 — Policy Intelligence (Milestone 8D)
        "policy_change_events",
        # Phase 9 — ML Intelligence Foundation (Milestone 9A)
        "prediction_records",
        "data_drift_records",
        "ml_extraction_reviews",
        # Phase 9 — Material Quality Intelligence (Milestone 9B)
        "material_quality_anomalies",
        "anomaly_reviews",
        "quality_reviews",
        # Phase 9 — Supply and Demand Forecasting (Milestone 9C)
        "forecast_records",
        "forecast_accuracy",
        # Phase 9 — Resource Recovery Intelligence (Milestone 9D)
        "resource_recovery_opportunities",
        "recommendation_reviews",
        "processing_requirements",
        # Phase 9 — Predictive Exchange Intelligence (Milestone 9E)
        "exchange_opportunities",
        "conversion_predictions",
        "fulfilment_risk_assessments",
        "cost_estimates",
        "predictive_alerts",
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
