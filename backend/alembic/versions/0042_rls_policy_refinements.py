"""Refine RLS policies for mixed global/tenant and two-party fulfilment tables.

Revision ID: 0042_rls_policy_refinements
Revises: 0041_complete_rls_and_roles
Create Date: 2026-12-29
"""

from __future__ import annotations

from alembic import op

revision = "0042_rls_policy_refinements"
down_revision = "0041_complete_rls_and_roles"
branch_labels = None
depends_on = None


def _drop_policies(table: str) -> None:
    for suffix in ("select", "insert", "update", "delete"):
        op.execute(f"DROP POLICY IF EXISTS rc2_{table}_{suffix} ON {table}")


def _apply_policies(
    table: str,
    *,
    select_expr: str,
    insert_expr: str,
    update_using: str,
    update_check: str | None = None,
    delete_expr: str,
) -> None:
    check = update_check or update_using
    op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY rc2_{table}_select ON {table} FOR SELECT USING ({select_expr})"
    )
    op.execute(
        f"CREATE POLICY rc2_{table}_insert ON {table} FOR INSERT WITH CHECK ({insert_expr})"
    )
    op.execute(
        f"CREATE POLICY rc2_{table}_update ON {table} FOR UPDATE "
        f"USING ({update_using}) WITH CHECK ({check})"
    )
    op.execute(
        f"CREATE POLICY rc2_{table}_delete ON {table} FOR DELETE USING ({delete_expr})"
    )


def _apply_strict(table: str, tenant: str) -> None:
    _drop_policies(table)
    _apply_policies(
        table,
        select_expr=f"organisation_id = {tenant}",
        insert_expr=f"organisation_id = {tenant}",
        update_using=f"organisation_id = {tenant}",
        delete_expr=f"organisation_id = {tenant}",
    )


def _apply_nullable(table: str, tenant: str) -> None:
    _drop_policies(table)
    _apply_policies(
        table,
        select_expr=f"organisation_id IS NULL OR organisation_id = {tenant}",
        insert_expr=(
            f"organisation_id = {tenant} "
            f"OR (organisation_id IS NULL AND {tenant} IS NOT NULL)"
        ),
        update_using=(
            f"organisation_id = {tenant} "
            f"OR (organisation_id IS NULL AND {tenant} IS NOT NULL)"
        ),
        delete_expr=f"organisation_id = {tenant}",
    )


def upgrade() -> None:
    tenant = "circuit_current_tenant_org_id()"

    # material_profiles: nullable organisation_id is used for GLOBAL_REFERENCE
    # profiles, plus published-listing discovery for supply listings.
    _drop_policies("material_profiles")
    _apply_policies(
        "material_profiles",
        select_expr=(
            f"organisation_id = {tenant} "
            "OR organisation_id IS NULL "
            "OR EXISTS (SELECT 1 FROM supply_listings sl "
            "WHERE sl.material_profile_id = material_profiles.id "
            "AND sl.status = 'PUBLISHED' "
            f"AND {tenant} IS NOT NULL)"
        ),
        insert_expr=(
            f"organisation_id = {tenant} "
            f"OR (organisation_id IS NULL AND {tenant} IS NOT NULL)"
        ),
        update_using=(
            f"organisation_id = {tenant} "
            f"OR (organisation_id IS NULL AND {tenant} IS NOT NULL)"
        ),
        delete_expr=f"organisation_id = {tenant}",
    )

    # Mixed global/tenant tables whose organisation_id column is nullable.
    for table in (
        "industrial_applications",
        "material_aliases",
        "graph_nodes",
        "graph_review_events",
    ):
        _apply_nullable(table, tenant)

    # application_requirements / versions inherit a nullable parent application.
    for table in ("application_requirements", "application_requirement_versions"):
        _drop_policies(table)
    _apply_policies(
        "application_requirements",
        select_expr=(
            "EXISTS (SELECT 1 FROM industrial_applications a "
            "WHERE a.id = application_requirements.application_id "
            f"AND (a.organisation_id IS NULL OR a.organisation_id = {tenant}))"
        ),
        insert_expr=(
            "EXISTS (SELECT 1 FROM industrial_applications a "
            "WHERE a.id = application_requirements.application_id "
            f"AND (a.organisation_id = {tenant} "
            f"OR (a.organisation_id IS NULL AND {tenant} IS NOT NULL)))"
        ),
        update_using=(
            "EXISTS (SELECT 1 FROM industrial_applications a "
            "WHERE a.id = application_requirements.application_id "
            f"AND (a.organisation_id = {tenant} "
            f"OR (a.organisation_id IS NULL AND {tenant} IS NOT NULL)))"
        ),
        delete_expr=(
            "EXISTS (SELECT 1 FROM industrial_applications a "
            "WHERE a.id = application_requirements.application_id "
            f"AND a.organisation_id = {tenant})"
        ),
    )
    _apply_policies(
        "application_requirement_versions",
        select_expr=(
            "EXISTS (SELECT 1 FROM application_requirements r "
            "JOIN industrial_applications a ON a.id = r.application_id "
            "WHERE r.id = application_requirement_versions.requirement_id "
            f"AND (a.organisation_id IS NULL OR a.organisation_id = {tenant}))"
        ),
        insert_expr=(
            "EXISTS (SELECT 1 FROM application_requirements r "
            "JOIN industrial_applications a ON a.id = r.application_id "
            "WHERE r.id = application_requirement_versions.requirement_id "
            f"AND (a.organisation_id = {tenant} "
            f"OR (a.organisation_id IS NULL AND {tenant} IS NOT NULL)))"
        ),
        update_using=(
            "EXISTS (SELECT 1 FROM application_requirements r "
            "JOIN industrial_applications a ON a.id = r.application_id "
            "WHERE r.id = application_requirement_versions.requirement_id "
            f"AND (a.organisation_id = {tenant} "
            f"OR (a.organisation_id IS NULL AND {tenant} IS NOT NULL)))"
        ),
        delete_expr=(
            "EXISTS (SELECT 1 FROM application_requirements r "
            "JOIN industrial_applications a ON a.id = r.application_id "
            "WHERE r.id = application_requirement_versions.requirement_id "
            f"AND a.organisation_id = {tenant})"
        ),
    )

    # Explicit evidence-sharing: a grantee organisation with an active
    # evidence_access_grant may read the grantor's document, evidence records,
    # observations and measurement conditions for matching/review workflows.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION circuit_has_active_evidence_grant(p_document_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT EXISTS (
                SELECT 1 FROM evidence_access_grants g
                WHERE g.document_id = p_document_id
                  AND g.grantee_organisation_id = circuit_current_tenant_org_id()
                  AND g.revoked_at IS NULL
                  AND (g.expires_at IS NULL OR g.expires_at > now())
            );
        $$;
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_definer') THEN
                ALTER FUNCTION public.circuit_has_active_evidence_grant(uuid) OWNER TO circuit_definer;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_app') THEN
                GRANT EXECUTE ON FUNCTION public.circuit_has_active_evidence_grant(uuid) TO circuit_app;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_worker') THEN
                GRANT EXECUTE ON FUNCTION public.circuit_has_active_evidence_grant(uuid) TO circuit_worker;
            END IF;
        END
        $$;
        """
    )
    _drop_policies("industrial_documents")
    _apply_policies(
        "industrial_documents",
        select_expr=(
            f"organisation_id = {tenant} "
            "OR circuit_has_active_evidence_grant(id)"
        ),
        insert_expr=f"organisation_id = {tenant}",
        update_using=f"organisation_id = {tenant}",
        delete_expr=f"organisation_id = {tenant}",
    )
    _drop_policies("evidence_records")
    _apply_policies(
        "evidence_records",
        select_expr=(
            f"organisation_id = {tenant} "
            "OR circuit_has_active_evidence_grant(document_id)"
        ),
        insert_expr=f"organisation_id = {tenant}",
        update_using=f"organisation_id = {tenant}",
        delete_expr=f"organisation_id = {tenant}",
    )
    # Published-listing visibility helpers (SECURITY DEFINER, owned by the
    # BYPASSRLS definer role so inner reads do not re-enter row-level security
    # and cannot create policy recursion). They expose the provenance evidence
    # attached to a material profile that backs at least one published supply
    # listing - public due-diligence summary for marketplace matching.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION circuit_observation_visible(p_observation_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT EXISTS (
                SELECT 1 FROM supply_listings sl
                WHERE sl.material_profile_id = (
                    SELECT material_profile_id
                    FROM material_property_observations
                    WHERE id = p_observation_id
                )
                  AND sl.status = 'PUBLISHED'
                  AND circuit_current_tenant_org_id() IS NOT NULL
            );
        $$;
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION circuit_evidence_record_visible(p_evidence_record_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT EXISTS (
                SELECT 1 FROM material_property_observations o
                JOIN supply_listings sl ON sl.material_profile_id = o.material_profile_id
                WHERE o.evidence_record_id = p_evidence_record_id
                  AND sl.status = 'PUBLISHED'
                  AND circuit_current_tenant_org_id() IS NOT NULL
            );
        $$;
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION circuit_document_visible(p_document_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT EXISTS (
                SELECT 1 FROM material_property_observations o
                JOIN evidence_records er ON er.id = o.evidence_record_id
                JOIN supply_listings sl ON sl.material_profile_id = o.material_profile_id
                WHERE er.document_id = p_document_id
                  AND sl.status = 'PUBLISHED'
                  AND circuit_current_tenant_org_id() IS NOT NULL
            );
        $$;
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_definer') THEN
                ALTER FUNCTION public.circuit_observation_visible(uuid) OWNER TO circuit_definer;
                ALTER FUNCTION public.circuit_evidence_record_visible(uuid) OWNER TO circuit_definer;
                ALTER FUNCTION public.circuit_document_visible(uuid) OWNER TO circuit_definer;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_app') THEN
                GRANT EXECUTE ON FUNCTION public.circuit_observation_visible(uuid) TO circuit_app;
                GRANT EXECUTE ON FUNCTION public.circuit_evidence_record_visible(uuid) TO circuit_app;
                GRANT EXECUTE ON FUNCTION public.circuit_document_visible(uuid) TO circuit_app;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_worker') THEN
                GRANT EXECUTE ON FUNCTION public.circuit_observation_visible(uuid) TO circuit_worker;
                GRANT EXECUTE ON FUNCTION public.circuit_evidence_record_visible(uuid) TO circuit_worker;
                GRANT EXECUTE ON FUNCTION public.circuit_document_visible(uuid) TO circuit_worker;
            END IF;
        END
        $$;
        """
    )
    _drop_policies("material_property_observations")
    _apply_policies(
        "material_property_observations",
        select_expr=(
            f"organisation_id = {tenant} "
            "OR circuit_has_active_evidence_grant("
            "(SELECT er.document_id FROM evidence_records er "
            "WHERE er.id = material_property_observations.evidence_record_id)) "
            "OR circuit_observation_visible(material_property_observations.id)"
        ),
        insert_expr=f"organisation_id = {tenant}",
        update_using=f"organisation_id = {tenant}",
        delete_expr=f"organisation_id = {tenant}",
    )
    _drop_policies("evidence_records")
    _apply_policies(
        "evidence_records",
        select_expr=(
            f"organisation_id = {tenant} "
            "OR circuit_has_active_evidence_grant(document_id) "
            "OR circuit_evidence_record_visible(evidence_records.id)"
        ),
        insert_expr=f"organisation_id = {tenant}",
        update_using=f"organisation_id = {tenant}",
        delete_expr=f"organisation_id = {tenant}",
    )
    _drop_policies("industrial_documents")
    _apply_policies(
        "industrial_documents",
        select_expr=(
            f"organisation_id = {tenant} "
            "OR circuit_has_active_evidence_grant(id) "
            "OR circuit_document_visible(industrial_documents.id)"
        ),
        insert_expr=f"organisation_id = {tenant}",
        update_using=f"organisation_id = {tenant}",
        delete_expr=f"organisation_id = {tenant}",
    )
    _drop_policies("measurement_conditions")
    _apply_policies(
        "measurement_conditions",
        select_expr=(
            "EXISTS (SELECT 1 FROM material_property_observations o "
            "WHERE o.id = measurement_conditions.material_property_observation_id "
            f"AND (o.organisation_id = {tenant} "
            "OR circuit_has_active_evidence_grant("
            "(SELECT er.document_id FROM evidence_records er "
            "WHERE er.id = o.evidence_record_id)) "
            "OR circuit_observation_visible(o.id)))"
        ),
        insert_expr=(
            "EXISTS (SELECT 1 FROM material_property_observations o "
            "WHERE o.id = measurement_conditions.material_property_observation_id "
            f"AND o.organisation_id = {tenant})"
        ),
        update_using=(
            "EXISTS (SELECT 1 FROM material_property_observations o "
            "WHERE o.id = measurement_conditions.material_property_observation_id "
            f"AND o.organisation_id = {tenant})"
        ),
        delete_expr=(
            "EXISTS (SELECT 1 FROM material_property_observations o "
            "WHERE o.id = measurement_conditions.material_property_observation_id "
            f"AND o.organisation_id = {tenant})"
        ),
    )

    # Marketplace visibility: any authenticated tenant may read the public
    # profile of organisations, facilities and permits that back a published
    # supply listing. This is intentional cross-tenant visibility required for
    # match evaluation; writes remain owner-only.
    _drop_policies("organisations")
    _apply_policies(
        "organisations",
        select_expr=(
            f"id = {tenant} "
            "OR EXISTS (SELECT 1 FROM supply_listings sl "
            "WHERE sl.organisation_id = organisations.id "
            "AND sl.status = 'PUBLISHED' "
            f"AND {tenant} IS NOT NULL)"
        ),
        insert_expr=f"id = {tenant} OR {tenant} IS NOT NULL",
        update_using=f"id = {tenant}",
        delete_expr=f"id = {tenant}",
    )
    _drop_policies("facilities")
    _apply_policies(
        "facilities",
        select_expr=(
            f"organisation_id = {tenant} "
            "OR EXISTS (SELECT 1 FROM supply_listings sl "
            "WHERE sl.facility_id = facilities.id "
            "AND sl.status = 'PUBLISHED' "
            f"AND {tenant} IS NOT NULL)"
        ),
        insert_expr=f"organisation_id = {tenant}",
        update_using=f"organisation_id = {tenant}",
        delete_expr=f"organisation_id = {tenant}",
    )
    _drop_policies("permits")
    _apply_policies(
        "permits",
        select_expr=(
            f"organisation_id = {tenant} "
            "OR EXISTS (SELECT 1 FROM supply_listings sl "
            "JOIN facilities f ON f.id = sl.facility_id "
            "WHERE f.id = permits.facility_id "
            "AND sl.status = 'PUBLISHED' "
            f"AND {tenant} IS NOT NULL)"
        ),
        insert_expr=f"organisation_id = {tenant}",
        update_using=f"organisation_id = {tenant}",
        delete_expr=f"organisation_id = {tenant}",
    )

    # shipments: created by either party to an order but stored with
    # organisation_id = buyer organisation; both order parties must see/manage it.
    _drop_policies("shipments")
    party_expr = (
        "EXISTS (SELECT 1 FROM orders o WHERE o.id = shipments.order_id "
        f"AND (o.buyer_organisation_id = {tenant} OR o.seller_organisation_id = {tenant}))"
    )
    _apply_policies(
        "shipments",
        select_expr=f"organisation_id = {tenant} OR {party_expr}",
        insert_expr=f"organisation_id = {tenant} OR {party_expr}",
        update_using=f"organisation_id = {tenant} OR {party_expr}",
        delete_expr=f"organisation_id = {tenant}",
    )

    # loads: created by either order party but stored with organisation_id =
    # shipment organisation; order parties must see/manage it.
    _drop_policies("loads")
    load_party_expr = (
        "EXISTS (SELECT 1 FROM shipments s JOIN orders o ON o.id = s.order_id "
        "WHERE s.id = loads.shipment_id "
        f"AND (o.buyer_organisation_id = {tenant} OR o.seller_organisation_id = {tenant}))"
    )
    _apply_policies(
        "loads",
        select_expr=f"organisation_id = {tenant} OR {load_party_expr}",
        insert_expr=f"organisation_id = {tenant} OR {load_party_expr}",
        update_using=f"organisation_id = {tenant} OR {load_party_expr}",
        delete_expr=f"organisation_id = {tenant}",
    )

    # disputes: buyer/transporter parties, or a platform operator (ADMIN role
    # established from the server-side authenticated user record, never client input).
    op.execute(
        "CREATE OR REPLACE FUNCTION circuit_current_actor_role() RETURNS text "
        "LANGUAGE sql STABLE AS $$ "
        "SELECT NULLIF(current_setting('circuit.actor_role', true), '') $$"
    )
    _drop_policies("disputes")
    _apply_policies(
        "disputes",
        select_expr=(
            f"buyer_organisation_id = {tenant} "
            f"OR transporter_organisation_id = {tenant} "
            "OR circuit_current_actor_role() = 'ADMIN'"
        ),
        insert_expr=(
            f"buyer_organisation_id = {tenant} "
            f"OR transporter_organisation_id = {tenant}"
        ),
        update_using=(
            f"buyer_organisation_id = {tenant} "
            f"OR transporter_organisation_id = {tenant} "
            "OR circuit_current_actor_role() = 'ADMIN'"
        ),
        delete_expr=f"buyer_organisation_id = {tenant}",
    )

    # standard_editions / standard_clauses: parent standards may be global
    # (organisation_id IS NULL) or tenant-owned; children inherit access.
    _drop_policies("standard_editions")
    _apply_policies(
        "standard_editions",
        select_expr=(
            "EXISTS (SELECT 1 FROM standards s WHERE s.id = standard_editions.standard_id "
            f"AND (s.organisation_id IS NULL OR s.organisation_id = {tenant}))"
        ),
        insert_expr=(
            "EXISTS (SELECT 1 FROM standards s WHERE s.id = standard_editions.standard_id "
            f"AND (s.organisation_id = {tenant} "
            f"OR (s.organisation_id IS NULL AND {tenant} IS NOT NULL)))"
        ),
        update_using=(
            "EXISTS (SELECT 1 FROM standards s WHERE s.id = standard_editions.standard_id "
            f"AND (s.organisation_id = {tenant} "
            f"OR (s.organisation_id IS NULL AND {tenant} IS NOT NULL)))"
        ),
        delete_expr=(
            "EXISTS (SELECT 1 FROM standards s WHERE s.id = standard_editions.standard_id "
            f"AND s.organisation_id = {tenant})"
        ),
    )
    _drop_policies("standard_clauses")
    _apply_policies(
        "standard_clauses",
        select_expr=(
            "EXISTS (SELECT 1 FROM standard_editions e "
            "JOIN standards s ON s.id = e.standard_id "
            "WHERE e.id = standard_clauses.edition_id "
            f"AND (s.organisation_id IS NULL OR s.organisation_id = {tenant}))"
        ),
        insert_expr=(
            "EXISTS (SELECT 1 FROM standard_editions e "
            "JOIN standards s ON s.id = e.standard_id "
            "WHERE e.id = standard_clauses.edition_id "
            f"AND (s.organisation_id = {tenant} "
            f"OR (s.organisation_id IS NULL AND {tenant} IS NOT NULL)))"
        ),
        update_using=(
            "EXISTS (SELECT 1 FROM standard_editions e "
            "JOIN standards s ON s.id = e.standard_id "
            "WHERE e.id = standard_clauses.edition_id "
            f"AND (s.organisation_id = {tenant} "
            f"OR (s.organisation_id IS NULL AND {tenant} IS NOT NULL)))"
        ),
        delete_expr=(
            "EXISTS (SELECT 1 FROM standard_editions e "
            "JOIN standards s ON s.id = e.standard_id "
            "WHERE e.id = standard_clauses.edition_id "
            f"AND s.organisation_id = {tenant})"
        ),
    )

    # transporters: public summary is readable by any authenticated tenant;
    # writes remain owner-only.
    _drop_policies("transporters")
    _apply_policies(
        "transporters",
        select_expr=f"organisation_id = {tenant} OR {tenant} IS NOT NULL",
        insert_expr=f"organisation_id = {tenant}",
        update_using=f"organisation_id = {tenant}",
        delete_expr=f"organisation_id = {tenant}",
    )


def downgrade() -> None:
    # Restore the 0041 policies.
    tenant = "circuit_current_tenant_org_id()"

    for table in (
        "graph_nodes",
        "graph_review_events",
        "shipments",
        "transporters",
        "loads",
        "industrial_applications",
        "material_aliases",
        "facilities",
        "permits",
        "industrial_documents",
        "evidence_records",
        "material_property_observations",
    ):
        _apply_strict(table, tenant)
    _drop_policies("organisations")
    _apply_policies(
        "organisations",
        select_expr=f"id = {tenant}",
        insert_expr=f"id = {tenant} OR {tenant} IS NOT NULL",
        update_using=f"id = {tenant}",
        delete_expr=f"id = {tenant}",
    )
    _drop_policies("measurement_conditions")
    _apply_policies(
        "measurement_conditions",
        select_expr=(
            "EXISTS (SELECT 1 FROM material_property_observations o "
            "WHERE o.id = measurement_conditions.material_property_observation_id "
            f"AND o.organisation_id = {tenant})"
        ),
        insert_expr=(
            "EXISTS (SELECT 1 FROM material_property_observations o "
            "WHERE o.id = measurement_conditions.material_property_observation_id "
            f"AND o.organisation_id = {tenant})"
        ),
        update_using=(
            "EXISTS (SELECT 1 FROM material_property_observations o "
            "WHERE o.id = measurement_conditions.material_property_observation_id "
            f"AND o.organisation_id = {tenant})"
        ),
        delete_expr=(
            "EXISTS (SELECT 1 FROM material_property_observations o "
            "WHERE o.id = measurement_conditions.material_property_observation_id "
            f"AND o.organisation_id = {tenant})"
        ),
    )
    op.execute("DROP FUNCTION IF EXISTS circuit_has_active_evidence_grant(uuid)")
    op.execute("DROP FUNCTION IF EXISTS circuit_observation_visible(uuid)")
    op.execute("DROP FUNCTION IF EXISTS circuit_evidence_record_visible(uuid)")
    op.execute("DROP FUNCTION IF EXISTS circuit_document_visible(uuid)")

    _drop_policies("disputes")
    _apply_policies(
        "disputes",
        select_expr=(
            f"buyer_organisation_id = {tenant} "
            f"OR transporter_organisation_id = {tenant}"
        ),
        insert_expr=(
            f"buyer_organisation_id = {tenant} "
            f"OR transporter_organisation_id = {tenant}"
        ),
        update_using=(
            f"buyer_organisation_id = {tenant} "
            f"OR transporter_organisation_id = {tenant}"
        ),
        delete_expr=f"buyer_organisation_id = {tenant}",
    )
    op.execute("DROP FUNCTION IF EXISTS circuit_current_actor_role()")

    app_req_expr = (
        "EXISTS (SELECT 1 FROM industrial_applications a "
        "WHERE a.id = application_requirements.application_id "
        f"AND a.organisation_id = {tenant})"
    )
    _drop_policies("application_requirements")
    _apply_policies(
        "application_requirements",
        select_expr=app_req_expr,
        insert_expr=app_req_expr,
        update_using=app_req_expr,
        delete_expr=app_req_expr,
    )
    app_req_ver_expr = (
        "EXISTS (SELECT 1 FROM application_requirements r "
        "JOIN industrial_applications a ON a.id = r.application_id "
        "WHERE r.id = application_requirement_versions.requirement_id "
        f"AND a.organisation_id = {tenant})"
    )
    _drop_policies("application_requirement_versions")
    _apply_policies(
        "application_requirement_versions",
        select_expr=app_req_ver_expr,
        insert_expr=app_req_ver_expr,
        update_using=app_req_ver_expr,
        delete_expr=app_req_ver_expr,
    )
    std_ed_expr = (
        "EXISTS (SELECT 1 FROM standards s "
        "WHERE s.id = standard_editions.standard_id "
        f"AND s.organisation_id = {tenant})"
    )
    _drop_policies("standard_editions")
    _apply_policies(
        "standard_editions",
        select_expr=std_ed_expr,
        insert_expr=std_ed_expr,
        update_using=std_ed_expr,
        delete_expr=std_ed_expr,
    )
    std_clause_expr = (
        "EXISTS (SELECT 1 FROM standard_editions e "
        "JOIN standards s ON s.id = e.standard_id "
        "WHERE e.id = standard_clauses.edition_id "
        f"AND s.organisation_id = {tenant})"
    )
    _drop_policies("standard_clauses")
    _apply_policies(
        "standard_clauses",
        select_expr=std_clause_expr,
        insert_expr=std_clause_expr,
        update_using=std_clause_expr,
        delete_expr=std_clause_expr,
    )

    _drop_policies("material_profiles")
    _apply_policies(
        "material_profiles",
        select_expr=(
            f"organisation_id = {tenant} "
            "OR EXISTS (SELECT 1 FROM supply_listings sl "
            "WHERE sl.material_profile_id = material_profiles.id "
            "AND sl.status = 'PUBLISHED' "
            f"AND {tenant} IS NOT NULL)"
        ),
        insert_expr=f"organisation_id = {tenant}",
        update_using=f"organisation_id = {tenant}",
        delete_expr=f"organisation_id = {tenant}",
    )
