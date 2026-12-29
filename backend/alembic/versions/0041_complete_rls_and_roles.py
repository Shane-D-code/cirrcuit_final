"""Complete Row-Level Security (RLS), FORCE RLS, and least-privilege auth/worker helpers.

Revision ID: 0041_complete_rls_and_roles
Revises: 0040_malware_scanning
Create Date: 2026-12-29
"""

from __future__ import annotations

from alembic import op

revision = "0041_complete_rls_and_roles"
down_revision = "0040_malware_scanning"
branch_labels = None
depends_on = None

# 1. Global reference tables: readable by all authenticated sessions,
#    writable only by circuit_migrator.
GLOBAL_REFERENCE_TABLES = (
    "match_scoring_configs",
    "material_families",
    "measurement_dimensions",
    "unit_definitions",
    "unit_conversion_rules",
    "notification_templates",
)

# 2. Tenant-owned & security-critical tables with NOT NULL organisation_id.
STRICT_ORG_TABLES = (
    "assessment_reports",
    "assessment_snapshots",
    "compliance_assessments",
    "delivery_locations",
    "document_processing_events",
    "evidence_records",
    "extracted_materials",
    "extracted_properties",
    "extraction_results",
    "extraction_versions",
    "facilities",
    "facility_compliance_profiles",
    "graph_nodes",
    "graph_relationship_evidence",
    "graph_relationships",
    "graph_review_events",
    "industrial_applications",
    "industrial_documents",
    "industrial_processes",
    "industrial_symbiosis_pathways",
    "ingestion_jobs",
    "listing_audit_events",
    "loads",
    "malware_scan_records",
    "match_cost_assumption_profiles",
    "match_decisions",
    "match_results",
    "match_runs",
    "material_aliases",
    "material_application_suitability",
    "material_property_observations",
    "notification_deliveries",
    "observation_reviews",
    "observation_versions",
    "organisation_compliance_profiles",
    "organisation_invitations",
    "organisation_memberships",
    "outbox_events",
    "permits",
    "quality_findings",
    "queued_jobs",
    "rate_cards",
    "resource_flows",
    "retrieval_queries",
    "service_areas",
    "shipments",
    "transporter_permits",
    "transporters",
    "users",
    "vehicles",
)

# 3. Tables with nullable organisation_id (global-optional rows + tenant rows).
#    SELECT allows global (organisation_id IS NULL) or own tenant;
#    INSERT/UPDATE/DELETE strictly require own tenant.
NULLABLE_ORG_TABLES = (
    "anomaly_reviews",
    "applicability_rules",
    "conversion_predictions",
    "cost_estimates",
    "data_drift_records",
    "dataset_versions",
    "exchange_opportunities",
    "forecast_accuracy",
    "forecast_records",
    "fulfilment_risk_assessments",
    "industrial_activities",
    "jurisdictions",
    "material_categories",
    "material_concepts",
    "material_property_definitions",
    "material_quality_anomalies",
    "model_registry",
    "policy_change_events",
    "policy_clauses",
    "policy_documents",
    "policy_embeddings",
    "policy_extractions",
    "policy_obligations",
    "prediction_records",
    "predictive_alerts",
    "processing_requirements",
    "quality_reviews",
    "recommendation_reviews",
    "regulatory_authorities",
    "regulatory_entity_types",
    "required_evidence_types",
    "resource_recovery_opportunities",
    "standards",
)

# 4. Inherited child tables (parent has NOT NULL organisation_id).
INHERITED_STRICT_TABLES: dict[str, str] = {
    "application_requirement_assessments": (
        "EXISTS (SELECT 1 FROM material_application_suitability s "
        "WHERE s.id = application_requirement_assessments.suitability_id "
        "AND s.organisation_id = circuit_current_tenant_org_id())"
    ),
    "application_requirements": (
        "EXISTS (SELECT 1 FROM industrial_applications a "
        "WHERE a.id = application_requirements.application_id "
        "AND a.organisation_id = circuit_current_tenant_org_id())"
    ),
    "application_requirement_versions": (
        "EXISTS (SELECT 1 FROM application_requirements r "
        "JOIN industrial_applications a ON a.id = r.application_id "
        "WHERE r.id = application_requirement_versions.requirement_id "
        "AND a.organisation_id = circuit_current_tenant_org_id())"
    ),
    "compliance_findings": (
        "EXISTS (SELECT 1 FROM compliance_assessments a "
        "WHERE a.id = compliance_findings.assessment_id "
        "AND a.organisation_id = circuit_current_tenant_org_id())"
    ),
    "compliance_reviews": (
        "EXISTS (SELECT 1 FROM compliance_assessments a "
        "WHERE a.id = compliance_reviews.assessment_id "
        "AND a.organisation_id = circuit_current_tenant_org_id())"
    ),
    "compliance_evidence": (
        "EXISTS (SELECT 1 FROM compliance_findings f "
        "JOIN compliance_assessments a ON a.id = f.assessment_id "
        "WHERE f.id = compliance_evidence.finding_id "
        "AND a.organisation_id = circuit_current_tenant_org_id())"
    ),
    "environmental_impacts": (
        "EXISTS (SELECT 1 FROM shipments s "
        "WHERE s.id = environmental_impacts.shipment_id "
        "AND s.organisation_id = circuit_current_tenant_org_id()) "
        "OR EXISTS (SELECT 1 FROM loads l "
        "WHERE l.id = environmental_impacts.load_id "
        "AND l.organisation_id = circuit_current_tenant_org_id())"
    ),
    "industrial_process_versions": (
        "EXISTS (SELECT 1 FROM industrial_processes p "
        "WHERE p.id = industrial_process_versions.industrial_process_id "
        "AND p.organisation_id = circuit_current_tenant_org_id())"
    ),
    "job_stages": (
        "EXISTS (SELECT 1 FROM ingestion_jobs j "
        "WHERE j.id = job_stages.job_id "
        "AND j.organisation_id = circuit_current_tenant_org_id())"
    ),
    "measurement_conditions": (
        "EXISTS (SELECT 1 FROM material_property_observations o "
        "WHERE o.id = measurement_conditions.material_property_observation_id "
        "AND o.organisation_id = circuit_current_tenant_org_id())"
    ),
    "pathway_stages": (
        "EXISTS (SELECT 1 FROM industrial_symbiosis_pathways p "
        "WHERE p.id = pathway_stages.pathway_id "
        "AND p.organisation_id = circuit_current_tenant_org_id())"
    ),
    "standard_editions": (
        "EXISTS (SELECT 1 FROM standards s "
        "WHERE s.id = standard_editions.standard_id "
        "AND s.organisation_id = circuit_current_tenant_org_id())"
    ),
    "standard_clauses": (
        "EXISTS (SELECT 1 FROM standard_editions e "
        "JOIN standards s ON s.id = e.standard_id "
        "WHERE e.id = standard_clauses.edition_id "
        "AND s.organisation_id = circuit_current_tenant_org_id())"
    ),
    "csrf_tokens": (
        "EXISTS (SELECT 1 FROM users u "
        "WHERE u.id = csrf_tokens.user_id "
        "AND u.organisation_id = circuit_current_tenant_org_id())"
    ),
    "mfa_secrets": (
        "EXISTS (SELECT 1 FROM users u "
        "WHERE u.id = mfa_secrets.user_id "
        "AND u.organisation_id = circuit_current_tenant_org_id())"
    ),
    "notification_preferences": (
        "EXISTS (SELECT 1 FROM users u "
        "WHERE u.id = notification_preferences.user_id "
        "AND u.organisation_id = circuit_current_tenant_org_id())"
    ),
    "refresh_tokens": (
        "EXISTS (SELECT 1 FROM users u "
        "WHERE u.id = refresh_tokens.user_id "
        "AND u.organisation_id = circuit_current_tenant_org_id())"
    ),
    "user_sessions": (
        "EXISTS (SELECT 1 FROM users u "
        "WHERE u.id = user_sessions.user_id "
        "AND u.organisation_id = circuit_current_tenant_org_id())"
    ),
}

# 5. Inherited child tables where parent has nullable organisation_id.
INHERITED_NULLABLE_TABLES: dict[str, tuple[str, str, str]] = {
    # table: (parent_table, fk_col, parent_id_col)
    "applicability_conditions": ("applicability_rules", "rule_id", "id"),
    "applicability_rule_reviews": ("applicability_rules", "rule_id", "id"),
    "applicability_rule_versions": ("applicability_rules", "rule_id", "id"),
    "evaluation_results": ("model_registry", "model_id", "id"),
    "extraction_reviews": ("policy_extractions", "extraction_id", "id"),
    "material_relationships": ("material_concepts", "source_material_id", "id"),
    "policy_amendments": ("policy_documents", "amended_document_id", "id"),
    "policy_clause_versions": ("policy_clauses", "clause_id", "id"),
    "policy_document_versions": ("policy_documents", "document_id", "id"),
    "policy_ingestion_history": ("policy_documents", "document_id", "id"),
    "policy_obligation_reviews": ("policy_obligations", "obligation_id", "id"),
    "policy_obligation_versions": ("policy_obligations", "obligation_id", "id"),
}


def _apply_crud_policies(
    table: str,
    select_expr: str,
    write_expr: str | None = None,
    insert_expr: str | None = None,
    update_expr: str | None = None,
) -> None:
    w = write_expr or select_expr
    ins = insert_expr or w
    upd = update_expr or w
    op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY rc2_{table}_select ON {table} FOR SELECT USING ({select_expr})"
    )
    op.execute(
        f"CREATE POLICY rc2_{table}_insert ON {table} FOR INSERT WITH CHECK ({ins})"
    )
    op.execute(
        f"CREATE POLICY rc2_{table}_update ON {table} FOR UPDATE USING ({upd}) WITH CHECK ({upd})"
    )
    op.execute(
        f"CREATE POLICY rc2_{table}_delete ON {table} FOR DELETE USING ({w})"
    )


def upgrade() -> None:
    # 1. Harden circuit_current_tenant_org_id() as STABLE.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION circuit_current_tenant_org_id()
        RETURNS uuid
        LANGUAGE plpgsql
        STABLE
        AS $$
        DECLARE
            v text;
        BEGIN
            v := current_setting('circuit.tenant_org_id', true);
            IF v IS NULL OR v = '' THEN
                RETURN NULL;
            END IF;
            RETURN v::uuid;
        EXCEPTION WHEN OTHERS THEN
            RETURN NULL;
        END;
        $$;
        """
    )

    # 2. Drop all pre-existing policies in public schema for a clean, uniform baseline.
    op.execute(
        """
        DO $$
        DECLARE
            r record;
        BEGIN
            FOR r IN
                SELECT tablename, policyname
                FROM pg_policies
                WHERE schemaname = 'public'
            LOOP
                EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', r.policyname, r.tablename);
            END LOOP;
        END
        $$;
        """
    )

    # 3. Global reference tables: read-only SELECT policy, revoke DML from runtime roles.
    for table in GLOBAL_REFERENCE_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY rc2_{table}_select ON {table} FOR SELECT USING (true)"
        )
        op.execute(
            f"""
            DO $$
            BEGIN
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_app') THEN
                    REVOKE INSERT, UPDATE, DELETE ON TABLE {table} FROM circuit_app;
                END IF;
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_worker') THEN
                    REVOKE INSERT, UPDATE, DELETE ON TABLE {table} FROM circuit_worker;
                END IF;
            END
            $$;
            """
        )

    # 4. Special-key tenant tables.
    _apply_crud_policies(
        "organisations",
        select_expr="id = circuit_current_tenant_org_id()",
        write_expr="id = circuit_current_tenant_org_id()",
        insert_expr="id = circuit_current_tenant_org_id() OR circuit_current_tenant_org_id() IS NOT NULL",
    )
    _apply_crud_policies(
        "regulatory_sources",
        select_expr=(
            "EXISTS (SELECT 1 FROM regulatory_authorities a "
            "WHERE a.id = regulatory_sources.authority_id "
            "AND (a.organisation_id IS NULL OR a.organisation_id = circuit_current_tenant_org_id()))"
        ),
        write_expr=(
            "EXISTS (SELECT 1 FROM regulatory_authorities a "
            "WHERE a.id = regulatory_sources.authority_id "
            "AND (a.organisation_id = circuit_current_tenant_org_id() "
            "OR (a.organisation_id IS NULL AND circuit_current_tenant_org_id() IS NOT NULL)))"
        ),
    )
    _apply_crud_policies(
        "evidence_access_grants",
        "grantee_organisation_id = circuit_current_tenant_org_id() "
        "OR EXISTS (SELECT 1 FROM industrial_documents d "
        "WHERE d.id = document_id AND d.organisation_id = circuit_current_tenant_org_id())",
    )
    _apply_crud_policies(
        "buyer_receipts", "buyer_organisation_id = circuit_current_tenant_org_id()"
    )
    _apply_crud_policies(
        "disputes",
        "buyer_organisation_id = circuit_current_tenant_org_id() "
        "OR transporter_organisation_id = circuit_current_tenant_org_id()",
    )
    _apply_crud_policies(
        "custody_events", "actor_organisation_id = circuit_current_tenant_org_id()"
    )
    _apply_crud_policies(
        "audit_events",
        select_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR EXISTS (SELECT 1 FROM users u WHERE u.id = audit_events.actor_user_id "
            "AND u.organisation_id = circuit_current_tenant_org_id())"
        ),
        insert_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR EXISTS (SELECT 1 FROM users u WHERE u.id = audit_events.actor_user_id "
            "AND u.organisation_id = circuit_current_tenant_org_id())"
        ),
        write_expr="organisation_id = circuit_current_tenant_org_id()",
    )
    _apply_crud_policies(
        "material_profiles",
        select_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR EXISTS (SELECT 1 FROM supply_listings sl "
            "WHERE sl.material_profile_id = material_profiles.id "
            "AND sl.status = 'PUBLISHED' "
            "AND circuit_current_tenant_org_id() IS NOT NULL)"
        ),
        write_expr="organisation_id = circuit_current_tenant_org_id()",
    )
    _apply_crud_policies(
        "notification_events",
        select_expr="organisation_id = circuit_current_tenant_org_id()",
        insert_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR actor_organisation_id = circuit_current_tenant_org_id()"
        ),
        write_expr="organisation_id = circuit_current_tenant_org_id()",
    )
    _apply_crud_policies(
        "supply_listings",
        select_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR (status = 'PUBLISHED' AND circuit_current_tenant_org_id() IS NOT NULL)"
        ),
        write_expr="organisation_id = circuit_current_tenant_org_id()",
    )
    _apply_crud_policies(
        "demand_listings",
        select_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR (status = 'PUBLISHED' AND circuit_current_tenant_org_id() IS NOT NULL)"
        ),
        write_expr="organisation_id = circuit_current_tenant_org_id()",
    )
    _apply_crud_policies(
        "quote_requests",
        select_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR seller_organisation_id = circuit_current_tenant_org_id()"
        ),
        insert_expr="organisation_id = circuit_current_tenant_org_id()",
        update_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR seller_organisation_id = circuit_current_tenant_org_id()"
        ),
        write_expr="organisation_id = circuit_current_tenant_org_id()",
    )
    _apply_crud_policies(
        "offer_revisions",
        select_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR EXISTS (SELECT 1 FROM quote_requests qr WHERE qr.id = offer_revisions.quote_request_id "
            "AND (qr.organisation_id = circuit_current_tenant_org_id() "
            "OR qr.seller_organisation_id = circuit_current_tenant_org_id()))"
        ),
        insert_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR EXISTS (SELECT 1 FROM quote_requests qr WHERE qr.id = offer_revisions.quote_request_id "
            "AND qr.seller_organisation_id = circuit_current_tenant_org_id())"
        ),
        update_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR EXISTS (SELECT 1 FROM quote_requests qr WHERE qr.id = offer_revisions.quote_request_id "
            "AND (qr.organisation_id = circuit_current_tenant_org_id() "
            "OR qr.seller_organisation_id = circuit_current_tenant_org_id()))"
        ),
        write_expr="organisation_id = circuit_current_tenant_org_id()",
    )
    _apply_crud_policies(
        "orders",
        select_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR buyer_organisation_id = circuit_current_tenant_org_id() "
            "OR seller_organisation_id = circuit_current_tenant_org_id()"
        ),
        insert_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR buyer_organisation_id = circuit_current_tenant_org_id()"
        ),
        update_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR buyer_organisation_id = circuit_current_tenant_org_id() "
            "OR seller_organisation_id = circuit_current_tenant_org_id()"
        ),
        write_expr="organisation_id = circuit_current_tenant_org_id()",
    )
    _apply_crud_policies(
        "order_status_history",
        select_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR EXISTS (SELECT 1 FROM orders o WHERE o.id = order_status_history.order_id "
            "AND (o.buyer_organisation_id = circuit_current_tenant_org_id() "
            "OR o.seller_organisation_id = circuit_current_tenant_org_id()))"
        ),
        insert_expr=(
            "organisation_id = circuit_current_tenant_org_id() "
            "OR EXISTS (SELECT 1 FROM orders o WHERE o.id = order_status_history.order_id "
            "AND (o.buyer_organisation_id = circuit_current_tenant_org_id() "
            "OR o.seller_organisation_id = circuit_current_tenant_org_id()))"
        ),
        write_expr="organisation_id = circuit_current_tenant_org_id()",
    )

    # 5. Strict direct-org tables.
    for table in STRICT_ORG_TABLES:
        _apply_crud_policies(table, "organisation_id = circuit_current_tenant_org_id()")

    # 6. Nullable-org tables (global read, authenticated global insert/update, tenant-only delete).
    for table in NULLABLE_ORG_TABLES:
        _apply_crud_policies(
            table,
            select_expr="organisation_id IS NULL OR organisation_id = circuit_current_tenant_org_id()",
            write_expr="organisation_id = circuit_current_tenant_org_id()",
            insert_expr=(
                "organisation_id = circuit_current_tenant_org_id() "
                "OR (organisation_id IS NULL AND circuit_current_tenant_org_id() IS NOT NULL)"
            ),
            update_expr=(
                "organisation_id = circuit_current_tenant_org_id() "
                "OR (organisation_id IS NULL AND circuit_current_tenant_org_id() IS NOT NULL)"
            ),
        )

    # 7. Inherited strict child tables.
    for table, expr in INHERITED_STRICT_TABLES.items():
        _apply_crud_policies(table, expr)

    # 8. Inherited nullable-parent child tables.
    for table, (parent, fk_col, p_id) in INHERITED_NULLABLE_TABLES.items():
        select_expr = (
            f"EXISTS (SELECT 1 FROM {parent} p WHERE p.{p_id} = {table}.{fk_col} "
            f"AND (p.organisation_id IS NULL OR p.organisation_id = circuit_current_tenant_org_id()))"
        )
        write_expr = (
            f"EXISTS (SELECT 1 FROM {parent} p WHERE p.{p_id} = {table}.{fk_col} "
            f"AND p.organisation_id = circuit_current_tenant_org_id())"
        )
        _apply_crud_policies(table, select_expr=select_expr, write_expr=write_expr)

    # 9. Audited SECURITY DEFINER helpers for pre-auth lookup and worker/outbox dispatch.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION circuit_auth_email_exists(p_email text)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT EXISTS(SELECT 1 FROM users WHERE lower(email) = lower(p_email));
        $$;

        CREATE OR REPLACE FUNCTION circuit_auth_slug_exists(p_slug text)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT EXISTS(SELECT 1 FROM organisations WHERE slug = p_slug);
        $$;

        CREATE OR REPLACE FUNCTION circuit_auth_lookup_user_by_email(p_email text)
        RETURNS TABLE(user_id uuid, organisation_id uuid)
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT id, organisation_id
            FROM users
            WHERE lower(email) = lower(p_email)
            LIMIT 1;
        $$;

        CREATE OR REPLACE FUNCTION circuit_auth_lookup_refresh_token(p_token_hash text)
        RETURNS TABLE(token_id uuid, user_id uuid, organisation_id uuid)
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT rt.id, rt.user_id, u.organisation_id
            FROM refresh_tokens rt
            JOIN users u ON u.id = rt.user_id
            WHERE rt.token_hash = p_token_hash
            LIMIT 1;
        $$;

        CREATE OR REPLACE FUNCTION circuit_worker_list_due_jobs(p_limit int)
        RETURNS TABLE(id uuid, organisation_id uuid)
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT qj.id, qj.organisation_id
            FROM queued_jobs qj
            WHERE qj.status = 'PENDING'
              AND qj.next_run_at <= now()
            ORDER BY qj.next_run_at ASC
            LIMIT p_limit;
        $$;

        CREATE OR REPLACE FUNCTION circuit_worker_get_job_org(p_job_id uuid)
        RETURNS uuid
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT organisation_id
            FROM queued_jobs
            WHERE id = p_job_id
            LIMIT 1;
        $$;

        CREATE OR REPLACE FUNCTION circuit_outbox_list_due_events(p_limit int)
        RETURNS TABLE(id uuid, organisation_id uuid)
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT oe.id, oe.organisation_id
            FROM outbox_events oe
            WHERE oe.status IN ('PENDING', 'FAILED')
              AND oe.next_attempt_at <= now()
            ORDER BY oe.next_attempt_at ASC
            LIMIT p_limit;
        $$;

        CREATE OR REPLACE FUNCTION circuit_org_exists(p_org_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT EXISTS(
                SELECT 1 FROM organisations
                WHERE id = p_org_id AND is_active = true
            );
        $$;

        CREATE OR REPLACE FUNCTION circuit_org_is_verified(p_org_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT EXISTS(
                SELECT 1 FROM organisations
                WHERE id = p_org_id
                  AND is_active = true
                  AND verification_status = 'VERIFIED'
            );
        $$;

        CREATE OR REPLACE FUNCTION circuit_lookup_invitation_by_token_hash(p_token_hash text)
        RETURNS TABLE(id uuid, organisation_id uuid)
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT oi.id, oi.organisation_id
            FROM organisation_invitations oi
            WHERE oi.token = p_token_hash
            LIMIT 1;
        $$;
        """
    )

    op.execute(
        """
        DO $$
        DECLARE
            fn text;
            fns text[] := ARRAY[
                'circuit_auth_email_exists(text)',
                'circuit_auth_slug_exists(text)',
                'circuit_auth_lookup_user_by_email(text)',
                'circuit_auth_lookup_refresh_token(text)',
                'circuit_worker_list_due_jobs(int)',
                'circuit_worker_get_job_org(uuid)',
                'circuit_outbox_list_due_events(int)',
                'circuit_org_exists(uuid)',
                'circuit_org_is_verified(uuid)',
                'circuit_lookup_invitation_by_token_hash(text)'
            ];
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_definer') THEN
                FOREACH fn IN ARRAY fns LOOP
                    EXECUTE format('ALTER FUNCTION public.%s OWNER TO circuit_definer', fn);
                END LOOP;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_app') THEN
                GRANT SELECT ON TABLE public.alembic_version TO circuit_app;
                FOREACH fn IN ARRAY fns LOOP
                    EXECUTE format('GRANT EXECUTE ON FUNCTION public.%s TO circuit_app', fn);
                END LOOP;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_worker') THEN
                FOREACH fn IN ARRAY fns LOOP
                    EXECUTE format('GRANT EXECUTE ON FUNCTION public.%s TO circuit_worker', fn);
                END LOOP;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP FUNCTION IF EXISTS circuit_lookup_invitation_by_token_hash(text);
        DROP FUNCTION IF EXISTS circuit_org_is_verified(uuid);
        DROP FUNCTION IF EXISTS circuit_org_exists(uuid);
        DROP FUNCTION IF EXISTS circuit_outbox_list_due_events(int);
        DROP FUNCTION IF EXISTS circuit_worker_get_job_org(uuid);
        DROP FUNCTION IF EXISTS circuit_worker_list_due_jobs(int);
        DROP FUNCTION IF EXISTS circuit_auth_lookup_refresh_token(text);
        DROP FUNCTION IF EXISTS circuit_auth_lookup_user_by_email(text);
        DROP FUNCTION IF EXISTS circuit_auth_slug_exists(text);
        DROP FUNCTION IF EXISTS circuit_auth_email_exists(text);
        """
    )
    all_tables = (
        list(GLOBAL_REFERENCE_TABLES)
        + [
            "organisations",
            "regulatory_sources",
            "evidence_access_grants",
            "buyer_receipts",
            "disputes",
            "custody_events",
            "audit_events",
            "material_profiles",
            "notification_events",
            "supply_listings",
            "demand_listings",
            "quote_requests",
            "offer_revisions",
            "orders",
            "order_status_history",
        ]
        + list(STRICT_ORG_TABLES)
        + list(NULLABLE_ORG_TABLES)
        + list(INHERITED_STRICT_TABLES)
        + list(INHERITED_NULLABLE_TABLES)
    )
    for table in all_tables:
        op.execute(f"DROP POLICY IF EXISTS rc2_{table}_select ON {table}")
        op.execute(f"DROP POLICY IF EXISTS rc2_{table}_insert ON {table}")
        op.execute(f"DROP POLICY IF EXISTS rc2_{table}_update ON {table}")
        op.execute(f"DROP POLICY IF EXISTS rc2_{table}_delete ON {table}")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
