"""Batch 04: Industrial Knowledge Graph and Circular Resource Relationship Intelligence.

Creates the graph node registry, typed relationship model with evidence and
provenance, facility and industrial process models, resource flow model,
industrial symbiosis pathway model, and graph review event audit table.

Revision ID: 0008_batch04_knowledge_graph
Revises: 0007_batch03_prompt03
Create Date: 2026-12-26 00:01:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0008_batch04_knowledge_graph"
down_revision: str | None = "0007_batch03_prompt03"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _utc_now() -> sa.sql.elements.TextClause:
    return sa.text("now()")


def upgrade() -> None:
    # ── graph_nodes ──
    op.create_table(
        "graph_nodes",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("entity_type", sa.String(length=64), nullable=False, index=True),
        sa.Column(
            "entity_id", postgresql.UUID(as_uuid=True), nullable=False, index=True
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column(
            "canonical_identifier",
            sa.String(length=255),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "node_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'ACTIVE'"),
        ),
        sa.Column("source_type", sa.String(length=64), nullable=True, index=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(trim(display_name)) > 0",
            name="ck_graph_nodes_display_name_not_blank",
        ),
        sa.CheckConstraint(
            "entity_type IN ('ORGANISATION','FACILITY','INDUSTRIAL_SECTOR',"
            "'INDUSTRIAL_PROCESS','MATERIAL_CONCEPT','MATERIAL_CATEGORY',"
            "'RAW_MATERIAL','INTERMEDIATE_MATERIAL','FINISHED_PRODUCT',"
            "'WASTE_STREAM','BYPRODUCT','RECOVERED_RESOURCE',"
            "'INDUSTRIAL_APPLICATION','APPLICATION_CATEGORY','MATERIAL_PROFILE',"
            "'MATERIAL_PROPERTY_OBSERVATION','EVIDENCE_RECORD',"
            "'APPLICATION_ASSESSMENT','PATHWAY','PATHWAY_STAGE','RESOURCE_FLOW',"
            "'USER','GLOBAL_REFERENCE')",
            name="ck_graph_nodes_entity_type",
        ),
        sa.CheckConstraint(
            "node_status IN ('ACTIVE','INACTIVE','PROPOSED','UNDER_REVIEW','RETIRED')",
            name="ck_graph_nodes_node_status",
        ),
        sa.CheckConstraint(
            "source_type IN ('USER_ENTERED','DOCUMENT_EXTRACTED','SYSTEM_DERIVED',"
            "'GLOBAL_REFERENCE','INDEPENDENTLY_VERIFIED','INFERRED')",
            name="ck_graph_nodes_source_type",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_graph_nodes_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_graph_nodes"),
        sa.UniqueConstraint(
            "entity_type", "entity_id", name="uq_graph_nodes_entity_type_entity_id"
        ),
    )
    op.create_index(
        "ix_graph_nodes_entity",
        "graph_nodes",
        ["entity_type", "entity_id"],
        unique=True,
    )
    op.create_index(
        "ix_graph_nodes_org_status",
        "graph_nodes",
        ["organisation_id", "node_status"],
        unique=False,
    )
    op.create_index(
        "ix_graph_nodes_type_status",
        "graph_nodes",
        ["entity_type", "node_status"],
        unique=False,
    )
    op.create_index(
        "ix_graph_nodes_canonical_id",
        "graph_nodes",
        ["canonical_identifier"],
        unique=False,
    )

    # ── graph_relationships ──
    op.create_table(
        "graph_relationships",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "source_node_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "target_node_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "relationship_type", sa.String(length=64), nullable=False, index=True
        ),
        sa.Column("relationship_description", sa.Text(), nullable=True),
        sa.Column(
            "relationship_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'PROPOSED'"),
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            index=True,
        ),
        sa.Column("source_reference", sa.String(length=255), nullable=True),
        sa.Column(
            "evidence_reference",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "verification_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'UNVERIFIED'"),
        ),
        sa.Column(
            "confidence_metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=True),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(trim(relationship_type)) > 0",
            name="ck_graph_relationships_relationship_type_not_blank",
        ),
        sa.CheckConstraint(
            "relationship_status IN ('PROPOSED','UNDER_REVIEW','VERIFIED',"
            "'REJECTED','EXPIRED','RETIRED')",
            name="ck_graph_relationships_relationship_status",
        ),
        sa.CheckConstraint(
            "verification_status IN ('UNVERIFIED','PENDING','VERIFIED',"
            "'REJECTED','EXTERNALLY_VERIFIED')",
            name="ck_graph_relationships_verification_status",
        ),
        sa.CheckConstraint(
            "(valid_until IS NULL) OR (valid_from IS NULL) OR (valid_until >= valid_from)",
            name="ck_graph_relationships_valid_period",
        ),
        sa.ForeignKeyConstraint(
            ["source_node_id"],
            ["graph_nodes.id"],
            name="fk_graph_relationships_source_node_id_graph_nodes",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["target_node_id"],
            ["graph_nodes.id"],
            name="fk_graph_relationships_target_node_id_graph_nodes",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_graph_relationships_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_graph_relationships"),
    )
    op.create_index(
        "ix_graph_relationships_source_type",
        "graph_relationships",
        ["source_node_id", "relationship_type"],
        unique=False,
    )
    op.create_index(
        "ix_graph_relationships_org_status",
        "graph_relationships",
        ["organisation_id", "relationship_status"],
        unique=False,
    )

    # ── graph_relationship_evidence ──
    op.create_table(
        "graph_relationship_evidence",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "graph_relationship_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "evidence_record_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "contributed_by_user_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "provenance_type",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'UNKNOWN'"),
        ),
        sa.Column("source_document", sa.String(length=255), nullable=True),
        sa.Column("source_observation", sa.String(length=255), nullable=True),
        sa.Column("source_facility_record", sa.String(length=255), nullable=True),
        sa.Column("source_process_record", sa.String(length=255), nullable=True),
        sa.Column("extracted_text", sa.Text(), nullable=True),
        sa.Column("page_or_table_location", sa.String(length=255), nullable=True),
        sa.Column("verification_state", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "provenance_type IN ('DOCUMENT_EXTRACTED','USER_DECLARED',"
            "'LABORATORY_CONFIRMED','TECHNICAL_REVIEWED','OFFICIALLY_PUBLISHED',"
            "'SYSTEM_DERIVED','EXTERNALLY_VERIFIED','UNKNOWN')",
            name="ck_graph_relationship_evidence_provenance_type",
        ),
        sa.ForeignKeyConstraint(
            ["graph_relationship_id"],
            ["graph_relationships.id"],
            name="fk_gr_evidence_relationship_id_graph_relationships",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["evidence_record_id"],
            ["evidence_records.id"],
            name="fk_gr_evidence_evidence_record_id_evidence_records",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_gr_evidence_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["contributed_by_user_id"],
            ["users.id"],
            name="fk_gr_evidence_contributed_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_graph_relationship_evidence"),
    )
    op.create_index(
        "ix_gr_evidence_evidence_record",
        "graph_relationship_evidence",
        ["evidence_record_id"],
        unique=False,
    )
    op.create_index(
        "ix_gr_evidence_org",
        "graph_relationship_evidence",
        ["organisation_id"],
        unique=False,
    )

    # ── facilities ──
    op.create_table(
        "facilities",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            index=True,
        ),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("facility_type", sa.String(length=64), nullable=True, index=True),
        sa.Column(
            "industrial_sector", sa.String(length=100), nullable=True, index=True
        ),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("country", sa.String(length=100), nullable=True),
        sa.Column("state", sa.String(length=100), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column(
            "status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'ACTIVE'"),
        ),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "verification_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'UNVERIFIED'"),
        ),
        sa.Column(
            "data_source",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'USER_ENTERED'"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(trim(name)) > 0", name="ck_facilities_name_not_blank"
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE','INACTIVE','PROPOSED','UNDER_REVIEW','RETIRED')",
            name="ck_facilities_status",
        ),
        sa.CheckConstraint(
            "verification_status IN ('UNVERIFIED','PENDING','VERIFIED','REJECTED')",
            name="ck_facilities_verification_status",
        ),
        sa.CheckConstraint(
            "data_source IN ('USER_ENTERED','DOCUMENT_EXTRACTED',"
            "'INDEPENDENTLY_VERIFIED','INFERRED')",
            name="ck_facilities_data_source",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_facilities_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_facilities"),
    )
    op.create_index("ix_facilities_status", "facilities", ["status"], unique=False)
    op.create_index("ix_facilities_type", "facilities", ["facility_type"], unique=False)
    op.create_index(
        "ix_facilities_sector", "facilities", ["industrial_sector"], unique=False
    )

    # ── industrial_processes ──
    op.create_table(
        "industrial_processes",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("process_code", sa.String(length=64), nullable=False, index=True),
        sa.Column("process_name", sa.String(length=255), nullable=False),
        sa.Column("process_category", sa.String(length=64), nullable=True, index=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "industrial_sector", sa.String(length=100), nullable=True, index=True
        ),
        sa.Column(
            "facility_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'ACTIVE'"),
        ),
        sa.Column(
            "process_version",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'1.0'"),
        ),
        sa.Column("evidence_reference", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(trim(process_code)) > 0",
            name="ck_processes_process_code_not_blank",
        ),
        sa.CheckConstraint(
            "length(trim(process_name)) > 0",
            name="ck_processes_process_name_not_blank",
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE','INACTIVE','PROPOSED','UNDER_REVIEW','RETIRED')",
            name="ck_processes_status",
        ),
        sa.ForeignKeyConstraint(
            ["facility_id"],
            ["facilities.id"],
            name="fk_processes_facility_id_facilities",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_processes_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_industrial_processes"),
    )
    op.create_index(
        "ix_processes_status", "industrial_processes", ["status"], unique=False
    )

    # ── industrial_process_versions ──
    op.create_table(
        "industrial_process_versions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "industrial_process_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            index=True,
        ),
        sa.Column("version_number", sa.Integer(), nullable=False, index=True),
        sa.Column("process_code", sa.String(length=64), nullable=False),
        sa.Column("process_name", sa.String(length=255), nullable=False),
        sa.Column("process_category", sa.String(length=64), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("industrial_sector", sa.String(length=100), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("process_version", sa.String(length=64), nullable=False),
        sa.Column("evidence_reference", sa.String(length=255), nullable=True),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "superseded_by_user_id", postgresql.UUID(as_uuid=True), nullable=True
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["industrial_process_id"],
            ["industrial_processes.id"],
            name="fk_process_versions_process_id_industrial_processes",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["superseded_by_user_id"],
            ["users.id"],
            name="fk_process_versions_superseded_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_industrial_process_versions"),
    )

    # ── resource_flows ──
    op.create_table(
        "resource_flows",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "source_facility_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "source_process_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "source_material_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "destination_facility_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "destination_process_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "destination_application_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "material_profile_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        sa.Column("batch_reference", sa.String(length=128), nullable=True),
        sa.Column("flow_type", sa.String(length=64), nullable=False, index=True),
        sa.Column("quantity", sa.Float(), nullable=True),
        sa.Column("quantity_unit", sa.String(length=64), nullable=True),
        sa.Column("reporting_period", sa.String(length=64), nullable=True),
        sa.Column(
            "flow_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'PROPOSED'"),
        ),
        sa.Column("evidence_reference", sa.String(length=255), nullable=True),
        sa.Column(
            "verification_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'UNVERIFIED'"),
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "flow_type IN ('MATERIAL_INPUT','PRODUCT_OUTPUT','WASTE_OUTPUT',"
            "'BYPRODUCT_OUTPUT','RECOVERED_RESOURCE','POTENTIAL_RESOURCE_FLOW',"
            "'ACTUAL_RESOURCE_TRANSFER')",
            name="ck_resource_flows_flow_type",
        ),
        sa.CheckConstraint(
            "flow_status IN ('PROPOSED','UNDER_REVIEW','VERIFIED','REJECTED',"
            "'EXPIRED','RETIRED')",
            name="ck_resource_flows_flow_status",
        ),
        sa.CheckConstraint(
            "(quantity IS NULL) OR (quantity_unit IS NOT NULL)",
            name="ck_resource_flows_quantity_requires_unit",
        ),
        sa.ForeignKeyConstraint(
            ["source_facility_id"],
            ["facilities.id"],
            name="fk_resource_flows_source_facility_id_facilities",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_process_id"],
            ["industrial_processes.id"],
            name="fk_resource_flows_source_process_id_processes",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["destination_facility_id"],
            ["facilities.id"],
            name="fk_resource_flows_dest_facility_id_facilities",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["destination_process_id"],
            ["industrial_processes.id"],
            name="fk_resource_flows_dest_process_id_processes",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["destination_application_id"],
            ["industrial_applications.id"],
            name="fk_resource_flows_dest_app_id_applications",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["material_profile_id"],
            ["material_profiles.id"],
            name="fk_resource_flows_material_profile_id_profiles",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_resource_flows_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_resource_flows"),
    )
    op.create_index(
        "ix_resource_flows_flow_status", "resource_flows", ["flow_status"], unique=False
    )
    op.create_index(
        "ix_resource_flows_reporting_period",
        "resource_flows",
        ["reporting_period"],
        unique=False,
    )
    op.create_index(
        "ix_resource_flows_organisation",
        "resource_flows",
        ["organisation_id"],
        unique=False,
    )

    # ── industrial_symbiosis_pathways ──
    op.create_table(
        "industrial_symbiosis_pathways",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("pathway_name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "starting_node_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "ending_node_id", postgresql.UUID(as_uuid=True), nullable=False, index=True
        ),
        sa.Column(
            "pathway_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'PROPOSED'"),
        ),
        sa.Column(
            "pathway_version",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'1.0'"),
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            index=True,
        ),
        sa.Column("evidence_references", sa.Text(), nullable=True),
        sa.Column("reviewed_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(trim(pathway_name)) > 0",
            name="ck_pathways_pathway_name_not_blank",
        ),
        sa.CheckConstraint(
            "pathway_status IN ('PROPOSED','UNDER_REVIEW','PARTIALLY_VERIFIED',"
            "'VERIFIED','REJECTED','RETIRED')",
            name="ck_pathways_pathway_status",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_pathways_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by_user_id"],
            ["users.id"],
            name="fk_pathways_reviewed_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_industrial_symbiosis_pathways"),
    )
    op.create_index(
        "ix_pathways_status",
        "industrial_symbiosis_pathways",
        ["pathway_status"],
        unique=False,
    )

    # ── pathway_stages ──
    op.create_table(
        "pathway_stages",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "pathway_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            index=True,
        ),
        sa.Column("stage_order", sa.Integer(), nullable=False, index=True),
        sa.Column("stage_type", sa.String(length=64), nullable=False),
        sa.Column("node_id", postgresql.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column(
            "relationship_id", postgresql.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("evidence_reference", sa.String(length=255), nullable=True),
        sa.Column(
            "status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'PROPOSED'"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "stage_type IN ('MATERIAL_GENERATION','COLLECTION','STORAGE',"
            "'TREATMENT','PROCESSING','RECOVERY','TRANSFORMATION',"
            "'QUALITY_ASSESSMENT','POTENTIAL_RECEIVING_APPLICATION')",
            name="ck_pathway_stages_stage_type",
        ),
        sa.ForeignKeyConstraint(
            ["pathway_id"],
            ["industrial_symbiosis_pathways.id"],
            name="fk_pathway_stages_pathway_id_industrial_symbiosis_pathways",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_pathway_stages"),
    )
    op.create_index(
        "ix_pathway_stages_pathway_order",
        "pathway_stages",
        ["pathway_id", "stage_order"],
        unique=True,
    )

    # ── graph_review_events ──
    op.create_table(
        "graph_review_events",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "actor_user_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column(
            "entity_id", postgresql.UUID(as_uuid=True), nullable=False, index=True
        ),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=_utc_now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "action IN ('CREATED','UPDATED','VERIFIED','REJECTED','RETIRED')",
            name="ck_graph_review_events_action",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_graph_review_events_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name="fk_graph_review_events_actor_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_graph_review_events"),
    )
    op.create_index(
        "ix_graph_review_events_entity",
        "graph_review_events",
        ["entity_type", "entity_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_graph_review_events_entity", table_name="graph_review_events")
    op.drop_table("graph_review_events")
    op.drop_index("ix_pathway_stages_pathway_order", table_name="pathway_stages")
    op.drop_table("pathway_stages")
    op.drop_index("ix_pathways_status", table_name="industrial_symbiosis_pathways")
    op.drop_table("industrial_symbiosis_pathways")
    op.drop_index("ix_resource_flows_organisation", table_name="resource_flows")
    op.drop_index("ix_resource_flows_reporting_period", table_name="resource_flows")
    op.drop_index("ix_resource_flows_flow_status", table_name="resource_flows")
    op.drop_table("resource_flows")
    op.drop_table("industrial_process_versions")
    op.drop_table("industrial_processes")
    op.drop_index("ix_facilities_sector", table_name="facilities")
    op.drop_index("ix_facilities_type", table_name="facilities")
    op.drop_index("ix_facilities_status", table_name="facilities")
    op.drop_table("facilities")
    op.drop_index("ix_gr_evidence_org", table_name="graph_relationship_evidence")
    op.drop_index(
        "ix_gr_evidence_evidence_record", table_name="graph_relationship_evidence"
    )
    op.drop_table("graph_relationship_evidence")
    op.drop_index("ix_graph_relationships_org_status", table_name="graph_relationships")
    op.drop_index(
        "ix_graph_relationships_source_type", table_name="graph_relationships"
    )
    op.drop_table("graph_relationships")
    op.drop_index("ix_graph_nodes_canonical_id", table_name="graph_nodes")
    op.drop_index("ix_graph_nodes_type_status", table_name="graph_nodes")
    op.drop_index("ix_graph_nodes_org_status", table_name="graph_nodes")
    op.drop_index("ix_graph_nodes_entity", table_name="graph_nodes")
    op.drop_table("graph_nodes")
