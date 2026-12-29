# CIRCUIT RC2 — RLS Table Classification & Inventory

Complete inventory of all 136 tables in the `public` schema, classified for Row-Level Security (RLS) and `FORCE ROW LEVEL SECURITY`.

## Classification Summary

- **A. TENANT_OWNED (115 tables)**: Directly scoped by `organisation_id` (or `buyer_organisation_id` / `actor_organisation_id`) or inherited via foreign key to a tenant-owned parent. Enforces RLS + `FORCE ROW LEVEL SECURITY`.
- **B. GLOBAL_REFERENCE (7 tables)**: Shared reference/taxonomy/configuration tables with no tenant PII (`match_scoring_configs`, `material_families`, `measurement_dimensions`, `unit_definitions`, `unit_conversion_rules`, `notification_templates`, `regulatory_sources`). Read-only (`SELECT`) for `circuit_app`; write restricted to `circuit_migrator`.
- **C. SYSTEM_INTERNAL (2 tables)**: PostgreSQL/PostGIS/Alembic internal tables (`alembic_version`, `spatial_ref_sys`). Excluded from tenant RLS; `alembic_version` is inaccessible to `circuit_app`.
- **E. SECURITY_CRITICAL (12 tables)**: Identity, auth, session, MFA, CSRF, audit, grants, and malware-scan tables. Enforces strict RLS + `FORCE ROW LEVEL SECURITY` with zero `IS NULL` bypasses.

## Complete Table Inventory (136 Tables)

| # | Table | Classification | Ownership / Parent | Nullable Org | Baseline RLS | Baseline FORCE | Policies | Owner | FKs |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `alembic_version` | SYSTEM_INTERNAL | `N/A (System)` | N/A | False | False | 0 | `circuit_user` | None |
| 2 | `anomaly_reviews` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | anomaly_id -> material_quality_anomalies.id; organisation_id -> organisations.id; reviewer_user_id -> users.id |
| 3 | `applicability_conditions` | TENANT_OWNED | `rule_id -> applicability_rules` | N/A | False | False | 0 | `circuit_user` | rule_id -> applicability_rules.id |
| 4 | `applicability_rule_reviews` | TENANT_OWNED | `rule_id -> applicability_rules` | N/A | False | False | 0 | `circuit_user` | reviewer_user_id -> users.id; rule_id -> applicability_rules.id |
| 5 | `applicability_rule_versions` | TENANT_OWNED | `rule_id -> applicability_rules` | N/A | False | False | 0 | `circuit_user` | created_by_user_id -> users.id; rule_id -> applicability_rules.id |
| 6 | `applicability_rules` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | obligation_id -> policy_obligations.id; organisation_id -> organisations.id |
| 7 | `application_requirement_assessments` | TENANT_OWNED | `suitability_id -> material_application_suitability` | N/A | False | False | 0 | `circuit_user` | evidence_record_id -> evidence_records.id; observation_id -> material_property_observations.id; requirement_id -> application_requirements.id ... |
| 8 | `application_requirement_versions` | TENANT_OWNED | `requirement_id -> application_requirements -> industrial_applications` | N/A | False | False | 0 | `circuit_user` | changed_by_user_id -> users.id; requirement_id -> application_requirements.id |
| 9 | `application_requirements` | TENANT_OWNED | `application_id -> industrial_applications` | N/A | False | False | 0 | `circuit_user` | application_id -> industrial_applications.id; property_definition_id -> material_property_definitions.id; standard_clause_id -> standard_clauses.id |
| 10 | `assessment_reports` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | application_id -> industrial_applications.id; generated_by_user_id -> users.id; material_profile_id -> material_profiles.id ... |
| 11 | `assessment_snapshots` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | created_by_user_id -> users.id; organisation_id -> organisations.id; suitability_assessment_id -> material_application_suitability.id |
| 12 | `audit_events` | SECURITY_CRITICAL | `organisation_id` | NO | True | False | 2 | `circuit_user` | actor_user_id -> users.id; organisation_id -> organisations.id |
| 13 | `buyer_receipts` | TENANT_OWNED | `buyer_organisation_id` | N/A | True | False | 4 | `circuit_user` | buyer_organisation_id -> organisations.id; dispute_id -> disputes.id; load_id -> loads.id ... |
| 14 | `compliance_assessments` | TENANT_OWNED | `organisation_id` | NO | True | False | 1 | `circuit_user` | assessed_by_user_id -> users.id; facility_id -> facilities.id; geographic_jurisdiction_id -> jurisdictions.id ... |
| 15 | `compliance_evidence` | TENANT_OWNED | `finding_id -> compliance_findings -> compliance_assessments` | N/A | False | False | 0 | `circuit_user` | evidence_record_id -> evidence_records.id; finding_id -> compliance_findings.id; verified_by_user_id -> users.id |
| 16 | `compliance_findings` | TENANT_OWNED | `assessment_id -> compliance_assessments` | N/A | False | False | 0 | `circuit_user` | assessment_id -> compliance_assessments.id; clause_id -> policy_clauses.id; clause_version_id -> policy_clause_versions.id ... |
| 17 | `compliance_reviews` | TENANT_OWNED | `assessment_id -> compliance_assessments` | N/A | False | False | 0 | `circuit_user` | assessment_id -> compliance_assessments.id; reviewer_user_id -> users.id |
| 18 | `conversion_predictions` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | dataset_version_id -> dataset_versions.id; organisation_id -> organisations.id |
| 19 | `cost_estimates` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | demand_listing_id -> demand_listings.id; organisation_id -> organisations.id; supply_listing_id -> supply_listings.id |
| 20 | `csrf_tokens` | SECURITY_CRITICAL | `user_id -> users` | N/A | False | False | 0 | `circuit_user` | user_id -> users.id |
| 21 | `custody_events` | TENANT_OWNED | `actor_organisation_id` | N/A | True | False | 4 | `circuit_user` | actor_organisation_id -> organisations.id; actor_user_id -> users.id; facility_id -> facilities.id ... |
| 22 | `data_drift_records` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | dataset_version_id -> dataset_versions.id; model_id -> model_registry.id; organisation_id -> organisations.id |
| 23 | `dataset_versions` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | organisation_id -> organisations.id |
| 24 | `delivery_locations` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | organisation_id -> organisations.id |
| 25 | `demand_listings` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | delivery_location_id -> delivery_locations.id; intended_application_id -> industrial_applications.id; material_concept_id -> material_concepts.id ... |
| 26 | `disputes` | TENANT_OWNED | `buyer_organisation_id` | N/A | True | False | 4 | `circuit_user` | buyer_organisation_id -> organisations.id; load_id -> loads.id; order_id -> orders.id ... |
| 27 | `document_processing_events` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | document_id -> industrial_documents.id; job_id -> ingestion_jobs.id; organisation_id -> organisations.id |
| 28 | `environmental_impacts` | TENANT_OWNED | `shipment_id -> shipments (or load_id -> loads)` | N/A | False | False | 0 | `circuit_user` | load_id -> loads.id; shipment_id -> shipments.id |
| 29 | `evaluation_results` | TENANT_OWNED | `model_id -> model_registry` | N/A | False | False | 0 | `circuit_user` | dataset_version_id -> dataset_versions.id; model_id -> model_registry.id; reviewed_by_user_id -> users.id |
| 30 | `evidence_access_grants` | SECURITY_CRITICAL | `grantee_organisation_id` | N/A | True | False | 4 | `circuit_user` | document_id -> industrial_documents.id; granted_by_user_id -> users.id; grantee_organisation_id -> organisations.id ... |
| 31 | `evidence_records` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | document_id -> industrial_documents.id; extraction_result_id -> extraction_results.id; organisation_id -> organisations.id |
| 32 | `exchange_opportunities` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | dataset_version_id -> dataset_versions.id; demand_listing_id -> demand_listings.id; match_result_id -> match_results.id ... |
| 33 | `extracted_materials` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | extraction_result_id -> extraction_results.id; organisation_id -> organisations.id; source_evidence_id -> evidence_records.id |
| 34 | `extracted_properties` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | evidence_id -> evidence_records.id; material_id -> extracted_materials.id; organisation_id -> organisations.id |
| 35 | `extraction_results` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | document_id -> industrial_documents.id; job_id -> ingestion_jobs.id; organisation_id -> organisations.id |
| 36 | `extraction_reviews` | TENANT_OWNED | `extraction_id -> policy_extractions` | N/A | False | False | 0 | `circuit_user` | extraction_id -> policy_extractions.id; reviewer_user_id -> users.id |
| 37 | `extraction_versions` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | document_id -> industrial_documents.id; extraction_result_id -> extraction_results.id; job_id -> ingestion_jobs.id ... |
| 38 | `facilities` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | organisation_id -> organisations.id |
| 39 | `facility_compliance_profiles` | TENANT_OWNED | `organisation_id` | NO | True | False | 1 | `circuit_user` | facility_id -> facilities.id; geographic_jurisdiction_id -> jurisdictions.id; organisation_id -> organisations.id |
| 40 | `forecast_accuracy` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | forecast_record_id -> forecast_records.id; organisation_id -> organisations.id |
| 41 | `forecast_records` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | dataset_version_id -> dataset_versions.id; model_id -> model_registry.id; organisation_id -> organisations.id |
| 42 | `fulfilment_risk_assessments` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | dataset_version_id -> dataset_versions.id; order_id -> orders.id; organisation_id -> organisations.id ... |
| 43 | `graph_nodes` | TENANT_OWNED | `organisation_id` | YES | False | False | 0 | `circuit_user` | organisation_id -> organisations.id |
| 44 | `graph_relationship_evidence` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | contributed_by_user_id -> users.id; evidence_record_id -> evidence_records.id; graph_relationship_id -> graph_relationships.id ... |
| 45 | `graph_relationships` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | organisation_id -> organisations.id; source_node_id -> graph_nodes.id; target_node_id -> graph_nodes.id |
| 46 | `graph_review_events` | TENANT_OWNED | `organisation_id` | YES | False | False | 0 | `circuit_user` | actor_user_id -> users.id; organisation_id -> organisations.id |
| 47 | `industrial_activities` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | organisation_id -> organisations.id |
| 48 | `industrial_applications` | TENANT_OWNED | `organisation_id` | YES | False | False | 0 | `circuit_user` | organisation_id -> organisations.id |
| 49 | `industrial_documents` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | organisation_id -> organisations.id; uploaded_by -> users.id |
| 50 | `industrial_process_versions` | TENANT_OWNED | `industrial_process_id -> industrial_processes` | N/A | False | False | 0 | `circuit_user` | industrial_process_id -> industrial_processes.id; superseded_by_user_id -> users.id |
| 51 | `industrial_processes` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | facility_id -> facilities.id; organisation_id -> organisations.id |
| 52 | `industrial_symbiosis_pathways` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | organisation_id -> organisations.id; reviewed_by_user_id -> users.id |
| 53 | `ingestion_jobs` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | document_id -> industrial_documents.id; organisation_id -> organisations.id |
| 54 | `job_stages` | TENANT_OWNED | `job_id -> ingestion_jobs` | N/A | False | False | 0 | `circuit_user` | job_id -> ingestion_jobs.id |
| 55 | `jurisdictions` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | organisation_id -> organisations.id |
| 56 | `listing_audit_events` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | actor_user_id -> users.id; organisation_id -> organisations.id |
| 57 | `loads` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | organisation_id -> organisations.id; proof_of_delivery_id -> industrial_documents.id; shipment_id -> shipments.id ... |
| 58 | `malware_scan_records` | SECURITY_CRITICAL | `organisation_id` | NO | False | False | 0 | `circuit_user` | document_id -> industrial_documents.id; organisation_id -> organisations.id |
| 59 | `match_cost_assumption_profiles` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | created_by_user_id -> users.id; organisation_id -> organisations.id |
| 60 | `match_decisions` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | actor_user_id -> users.id; match_result_id -> match_results.id; organisation_id -> organisations.id |
| 61 | `match_results` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | demand_listing_id -> demand_listings.id; match_run_id -> match_runs.id; material_concept_id -> material_concepts.id ... |
| 62 | `match_runs` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | demand_listing_id -> demand_listings.id; organisation_id -> organisations.id; requested_by_user_id -> users.id ... |
| 63 | `match_scoring_configs` | GLOBAL_REFERENCE | `Global Reference` | N/A | False | False | 0 | `circuit_user` | created_by_user_id -> users.id |
| 64 | `material_aliases` | TENANT_OWNED | `organisation_id` | YES | False | False | 0 | `circuit_user` | material_concept_id -> material_concepts.id; organisation_id -> organisations.id; verified_by_user_id -> users.id |
| 65 | `material_application_suitability` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | application_id -> industrial_applications.id; assessed_by_user_id -> users.id; material_profile_id -> material_profiles.id ... |
| 66 | `material_categories` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | organisation_id -> organisations.id |
| 67 | `material_concepts` | TENANT_OWNED | `organisation_id` | YES | False | False | 0 | `circuit_user` | None |
| 68 | `material_families` | GLOBAL_REFERENCE | `Global Reference` | N/A | False | False | 0 | `circuit_user` | None |
| 69 | `material_profiles` | TENANT_OWNED | `organisation_id` | YES | False | False | 0 | `circuit_user` | material_concept_id -> material_concepts.id; organisation_id -> organisations.id |
| 70 | `material_property_definitions` | TENANT_OWNED | `organisation_id` | YES | False | False | 0 | `circuit_user` | None |
| 71 | `material_property_observations` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | evidence_record_id -> evidence_records.id; extraction_version_id -> extraction_versions.id; material_concept_id -> material_concepts.id ... |
| 72 | `material_quality_anomalies` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | dataset_version_id -> dataset_versions.id; material_concept_id -> material_concepts.id; material_profile_id -> material_profiles.id ... |
| 73 | `material_relationships` | TENANT_OWNED | `source_material_id -> material_concepts` | N/A | False | False | 0 | `circuit_user` | source_document_id -> industrial_documents.id; source_material_id -> material_concepts.id; target_material_id -> material_concepts.id |
| 74 | `measurement_conditions` | TENANT_OWNED | `material_property_observation_id -> material_property_observations` | N/A | False | False | 0 | `circuit_user` | material_property_observation_id -> material_property_observations.id |
| 75 | `measurement_dimensions` | GLOBAL_REFERENCE | `Global Reference` | N/A | False | False | 0 | `circuit_user` | None |
| 76 | `mfa_secrets` | SECURITY_CRITICAL | `user_id -> users` | N/A | False | False | 0 | `circuit_user` | user_id -> users.id |
| 77 | `model_registry` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | dataset_version_id -> dataset_versions.id; organisation_id -> organisations.id |
| 78 | `notification_deliveries` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | notification_event_id -> notification_events.id; organisation_id -> organisations.id |
| 79 | `notification_events` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | actor_organisation_id -> organisations.id; actor_user_id -> users.id; organisation_id -> organisations.id |
| 80 | `notification_preferences` | SECURITY_CRITICAL | `user_id -> users` | N/A | False | False | 0 | `circuit_user` | user_id -> users.id |
| 81 | `notification_templates` | GLOBAL_REFERENCE | `Global Reference` | N/A | False | False | 0 | `circuit_user` | created_by_user_id -> users.id |
| 82 | `observation_reviews` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | observation_id -> material_property_observations.id; organisation_id -> organisations.id; reviewer_id -> users.id |
| 83 | `observation_versions` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | corrected_by_user_id -> users.id; evidence_id -> evidence_records.id; extraction_version_id -> extraction_versions.id ... |
| 84 | `offer_revisions` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | accepted_by_user_id -> users.id; organisation_id -> organisations.id; quote_request_id -> quote_requests.id ... |
| 85 | `order_status_history` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | actor_organisation_id -> organisations.id; actor_user_id -> users.id; order_id -> orders.id ... |
| 86 | `orders` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | buyer_organisation_id -> organisations.id; demand_listing_id -> demand_listings.id; material_profile_id -> material_profiles.id ... |
| 87 | `organisation_compliance_profiles` | TENANT_OWNED | `organisation_id` | NO | True | False | 1 | `circuit_user` | geographic_jurisdiction_id -> jurisdictions.id; organisation_id -> organisations.id |
| 88 | `organisation_invitations` | SECURITY_CRITICAL | `organisation_id` | NO | True | False | 4 | `circuit_user` | accepted_by_user_id -> users.id; invited_by_user_id -> users.id; organisation_id -> organisations.id |
| 89 | `organisation_memberships` | SECURITY_CRITICAL | `organisation_id` | NO | True | False | 4 | `circuit_user` | invited_by_user_id -> users.id; organisation_id -> organisations.id; user_id -> users.id |
| 90 | `organisations` | SECURITY_CRITICAL | `id` | N/A | True | False | 4 | `circuit_user` | reviewer_user_id -> users.id; submitted_by_user_id -> users.id |
| 91 | `outbox_events` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | organisation_id -> organisations.id |
| 92 | `pathway_stages` | TENANT_OWNED | `pathway_id -> industrial_symbiosis_pathways` | N/A | False | False | 0 | `circuit_user` | pathway_id -> industrial_symbiosis_pathways.id |
| 93 | `permits` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | facility_id -> facilities.id; organisation_id -> organisations.id; supporting_document_id -> industrial_documents.id |
| 94 | `policy_amendments` | TENANT_OWNED | `amended_document_id -> policy_documents` | N/A | False | False | 0 | `circuit_user` | amended_document_id -> policy_documents.id; amends_document_id -> policy_documents.id; reviewer_user_id -> users.id |
| 95 | `policy_change_events` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | organisation_id -> organisations.id; previous_document_version_id -> policy_document_versions.id; reviewer_user_id -> users.id ... |
| 96 | `policy_clause_versions` | TENANT_OWNED | `clause_id -> policy_clauses` | N/A | False | False | 0 | `circuit_user` | clause_id -> policy_clauses.id; created_by_user_id -> users.id |
| 97 | `policy_clauses` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | document_id -> policy_documents.id; document_version_id -> policy_document_versions.id; organisation_id -> organisations.id ... |
| 98 | `policy_document_versions` | TENANT_OWNED | `document_id -> policy_documents` | N/A | False | False | 0 | `circuit_user` | document_id -> policy_documents.id |
| 99 | `policy_documents` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | issuing_authority_id -> regulatory_authorities.id; organisation_id -> organisations.id; supersedes_document_id -> policy_documents.id |
| 100 | `policy_embeddings` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | clause_id -> policy_clauses.id; document_id -> policy_documents.id; document_version_id -> policy_document_versions.id ... |
| 101 | `policy_extractions` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | document_id -> policy_documents.id; extraction_result_id -> extraction_results.id; extraction_version_id -> extraction_versions.id ... |
| 102 | `policy_ingestion_history` | TENANT_OWNED | `document_id -> policy_documents` | N/A | False | False | 0 | `circuit_user` | document_id -> policy_documents.id |
| 103 | `policy_obligation_reviews` | TENANT_OWNED | `obligation_id -> policy_obligations` | N/A | False | False | 0 | `circuit_user` | obligation_id -> policy_obligations.id; reviewer_user_id -> users.id |
| 104 | `policy_obligation_versions` | TENANT_OWNED | `obligation_id -> policy_obligations` | N/A | False | False | 0 | `circuit_user` | created_by_user_id -> users.id; obligation_id -> policy_obligations.id |
| 105 | `policy_obligations` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | geographic_jurisdiction_id -> jurisdictions.id; industrial_activity_id -> industrial_activities.id; material_category_id -> material_categories.id ... |
| 106 | `prediction_records` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | dataset_version_id -> dataset_versions.id; human_feedback_user_id -> users.id; model_id -> model_registry.id ... |
| 107 | `predictive_alerts` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | acknowledged_by_user_id -> users.id; organisation_id -> organisations.id |
| 108 | `processing_requirements` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | organisation_id -> organisations.id |
| 109 | `quality_findings` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | document_id -> industrial_documents.id; extraction_result_id -> extraction_results.id; organisation_id -> organisations.id |
| 110 | `quality_reviews` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | organisation_id -> organisations.id; prediction_record_id -> prediction_records.id; reviewer_user_id -> users.id |
| 111 | `queued_jobs` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | organisation_id -> organisations.id |
| 112 | `quote_requests` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | demand_listing_id -> demand_listings.id; match_decision_id -> match_decisions.id; match_result_id -> match_results.id ... |
| 113 | `rate_cards` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | organisation_id -> organisations.id; transporter_id -> transporters.id |
| 114 | `recommendation_reviews` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | opportunity_id -> resource_recovery_opportunities.id; organisation_id -> organisations.id; reviewer_user_id -> users.id |
| 115 | `refresh_tokens` | SECURITY_CRITICAL | `user_id -> users` | N/A | False | False | 0 | `circuit_user` | replaced_by_id -> refresh_tokens.id; user_id -> users.id |
| 116 | `regulatory_authorities` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | organisation_id -> organisations.id |
| 117 | `regulatory_entity_types` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | organisation_id -> organisations.id |
| 118 | `regulatory_sources` | GLOBAL_REFERENCE | `Global Reference` | N/A | False | False | 0 | `circuit_user` | authority_id -> regulatory_authorities.id |
| 119 | `required_evidence_types` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | organisation_id -> organisations.id |
| 120 | `resource_flows` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | destination_application_id -> industrial_applications.id; destination_facility_id -> facilities.id; destination_process_id -> industrial_processes.id ... |
| 121 | `resource_recovery_opportunities` | TENANT_OWNED | `organisation_id` | YES | True | False | 1 | `circuit_user` | material_concept_id -> material_concepts.id; material_profile_id -> material_profiles.id; organisation_id -> organisations.id ... |
| 122 | `retrieval_queries` | TENANT_OWNED | `organisation_id` | NO | True | False | 1 | `circuit_user` | organisation_id -> organisations.id |
| 123 | `service_areas` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | organisation_id -> organisations.id; transporter_id -> transporters.id |
| 124 | `shipments` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | delivery_facility_id -> facilities.id; order_id -> orders.id; organisation_id -> organisations.id ... |
| 125 | `spatial_ref_sys` | SYSTEM_INTERNAL | `N/A (System)` | N/A | False | False | 0 | `circuit_user` | None |
| 126 | `standard_clauses` | TENANT_OWNED | `edition_id -> standard_editions -> standards` | N/A | False | False | 0 | `circuit_user` | edition_id -> standard_editions.id; required_property_id -> material_property_definitions.id |
| 127 | `standard_editions` | TENANT_OWNED | `standard_id -> standards` | N/A | False | False | 0 | `circuit_user` | standard_id -> standards.id; supersedes_edition_id -> standard_editions.id |
| 128 | `standards` | TENANT_OWNED | `organisation_id` | YES | False | False | 0 | `circuit_user` | organisation_id -> organisations.id |
| 129 | `supply_listings` | TENANT_OWNED | `organisation_id` | NO | True | False | 4 | `circuit_user` | facility_id -> facilities.id; material_concept_id -> material_concepts.id; material_profile_id -> material_profiles.id ... |
| 130 | `transporter_permits` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | organisation_id -> organisations.id; supporting_document_id -> industrial_documents.id; transporter_id -> transporters.id |
| 131 | `transporters` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | organisation_id -> organisations.id |
| 132 | `unit_conversion_rules` | GLOBAL_REFERENCE | `Global Reference` | N/A | False | False | 0 | `circuit_user` | from_unit_id -> unit_definitions.id; to_unit_id -> unit_definitions.id |
| 133 | `unit_definitions` | GLOBAL_REFERENCE | `Global Reference` | N/A | False | False | 0 | `circuit_user` | dimension_id -> measurement_dimensions.id |
| 134 | `user_sessions` | SECURITY_CRITICAL | `user_id -> users` | N/A | False | False | 0 | `circuit_user` | user_id -> users.id |
| 135 | `users` | SECURITY_CRITICAL | `organisation_id` | NO | True | False | 4 | `circuit_user` | organisation_id -> organisations.id |
| 136 | `vehicles` | TENANT_OWNED | `organisation_id` | NO | False | False | 0 | `circuit_user` | organisation_id -> organisations.id; transporter_id -> transporters.id |

## Counts by Classification

- **TENANT_OWNED**: 115
- **SECURITY_CRITICAL**: 12
- **GLOBAL_REFERENCE**: 7
- **SYSTEM_INTERNAL**: 2
- **Total**: 136
