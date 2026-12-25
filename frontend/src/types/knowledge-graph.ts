export type GraphNodeType =
  | 'ORGANISATION'
  | 'FACILITY'
  | 'INDUSTRIAL_SECTOR'
  | 'INDUSTRIAL_PROCESS'
  | 'MATERIAL_CONCEPT'
  | 'MATERIAL_CATEGORY'
  | 'RAW_MATERIAL'
  | 'INTERMEDIATE_MATERIAL'
  | 'FINISHED_PRODUCT'
  | 'WASTE_STREAM'
  | 'BYPRODUCT'
  | 'RECOVERED_RESOURCE'
  | 'INDUSTRIAL_APPLICATION'
  | 'APPLICATION_CATEGORY'
  | 'MATERIAL_PROFILE'
  | 'MATERIAL_PROPERTY_OBSERVATION'
  | 'EVIDENCE_RECORD'
  | 'APPLICATION_ASSESSMENT'
  | 'PATHWAY'
  | 'PATHWAY_STAGE'
  | 'RESOURCE_FLOW'
  | 'USER'
  | 'GLOBAL_REFERENCE';

export type GraphNodeStatus =
  | 'ACTIVE'
  | 'INACTIVE'
  | 'PROPOSED'
  | 'UNDER_REVIEW'
  | 'RETIRED';

export type GraphRelationshipType =
  | 'OWNS'
  | 'OPERATES'
  | 'LOCATED_AT'
  | 'PART_OF'
  | 'MANAGES'
  | 'OPERATES_PROCESS'
  | 'USES_INPUT'
  | 'GENERATES_OUTPUT'
  | 'GENERATES_BYPRODUCT'
  | 'GENERATES_WASTE'
  | 'TREATS'
  | 'PROCESSES'
  | 'TRANSFORMS'
  | 'RECOVERS'
  | 'DERIVED_FROM'
  | 'CONTAINS'
  | 'PRODUCES'
  | 'REPLACES'
  | 'RECOVERED_FROM'
  | 'CLASSIFIED_AS'
  | 'POTENTIALLY_USED_IN'
  | 'EVALUATED_FOR'
  | 'MEETS_CHECKED_REQUIREMENTS_FOR'
  | 'DOES_NOT_MEET_CHECKED_REQUIREMENTS_FOR'
  | 'REQUIRES_FURTHER_TESTING_FOR'
  | 'SUPPORTED_BY'
  | 'VERIFIED_BY'
  | 'ASSESSED_USING'
  | 'POTENTIAL_RESOURCE_SOURCE_FOR'
  | 'POTENTIAL_RESOURCE_RECEIVER_FOR'
  | 'TRANSFERRED_TO'
  | 'TRANSFORMED_FOR';

export type GraphRelationshipStatus =
  | 'PROPOSED'
  | 'UNDER_REVIEW'
  | 'VERIFIED'
  | 'REJECTED'
  | 'EXPIRED'
  | 'RETIRED';

export type ResourceFlowType =
  | 'MATERIAL_INPUT'
  | 'PRODUCT_OUTPUT'
  | 'WASTE_OUTPUT'
  | 'BYPRODUCT_OUTPUT'
  | 'RECOVERED_RESOURCE'
  | 'POTENTIAL_RESOURCE_FLOW'
  | 'ACTUAL_RESOURCE_TRANSFER';

export type PathwayStatus =
  | 'PROPOSED'
  | 'UNDER_REVIEW'
  | 'PARTIALLY_VERIFIED'
  | 'VERIFIED'
  | 'REJECTED'
  | 'RETIRED';

export interface GraphNodeListItem {
  id: string;
  entity_type: GraphNodeType;
  entity_id: string;
  display_name: string;
  node_status: GraphNodeStatus;
  source_type: string | null;
  organisation_id: string | null;
  is_global_reference: boolean;
}

export interface GraphNodeRead extends GraphNodeListItem {
  display_name: string;
  canonical_identifier: string | null;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface GraphRelationshipRead {
  id: string;
  source_node_id: string;
  target_node_id: string;
  relationship_type: GraphRelationshipType;
  relationship_description: string | null;
  relationship_status: GraphRelationshipStatus;
  organisation_id: string;
  source_reference: string | null;
  evidence_reference: string | null;
  verification_status: string;
  confidence_metadata: Record<string, unknown>;
  valid_from: string | null;
  valid_until: string | null;
  created_at: string;
  updated_at: string;
}

export interface FacilityRead {
  id: string;
  organisation_id: string;
  name: string;
  facility_type: string | null;
  industrial_sector: string | null;
  address: string | null;
  country: string | null;
  state: string | null;
  city: string | null;
  latitude: number | null;
  longitude: number | null;
  status: string;
  description: string | null;
  verification_status: string;
  data_source: string;
  created_at: string;
  updated_at: string;
}

export interface IndustrialProcessRead {
  id: string;
  organisation_id: string;
  process_code: string;
  process_name: string;
  process_category: string | null;
  description: string | null;
  industrial_sector: string | null;
  facility_id: string;
  status: string;
  process_version: string;
  evidence_reference: string | null;
  created_at: string;
  updated_at: string;
}

export interface ResourceFlowRead {
  id: string;
  source_facility_id: string | null;
  source_process_id: string | null;
  source_material_id: string | null;
  destination_facility_id: string | null;
  destination_process_id: string | null;
  destination_application_id: string | null;
  material_profile_id: string | null;
  batch_reference: string | null;
  flow_type: ResourceFlowType;
  quantity: number | null;
  quantity_unit: string | null;
  reporting_period: string | null;
  flow_status: string;
  evidence_reference: string | null;
  verification_status: string;
  organisation_id: string;
  created_at: string;
  updated_at: string;
}

export interface PathwayStageRead {
  id: string;
  pathway_id: string;
  stage_order: number;
  stage_type: string;
  node_id: string | null;
  relationship_id: string | null;
  description: string | null;
  evidence_reference: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface IndustrialSymbiosisPathwayRead {
  id: string;
  organisation_id: string;
  pathway_name: string;
  description: string | null;
  starting_node_id: string;
  ending_node_id: string;
  pathway_status: PathwayStatus;
  pathway_version: string;
  evidence_references: string | null;
  reviewed_by_user_id: string | null;
  reviewed_at: string | null;
  review_notes: string | null;
  created_at: string;
  updated_at: string;
  stages: PathwayStageRead[];
}

export interface TraversalResultNode extends GraphNodeListItem {
  node_id: string;
  depth: number;
}

export interface TraversalResultRelationship extends GraphRelationshipRead {
  depth: number;
}

export interface TraversalResult {
  starting_node: TraversalResultNode;
  nodes: TraversalResultNode[];
  relationships: TraversalResultRelationship[];
  max_depth: number;
  node_count: number;
  relationship_count: number;
}

export interface KnowledgeGraphFilters {
  entity_type?: GraphNodeType;
  node_status?: GraphNodeStatus;
  relationship_type?: GraphRelationshipType;
  relationship_status?: GraphRelationshipStatus;
  verification_status?: string;
  source_type?: string;
  search?: string;
  organisation_id?: string;
}

export interface PaginationParams {
  page?: number;
  page_size?: number;
}
