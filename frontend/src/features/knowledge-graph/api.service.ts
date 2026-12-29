import { apiClient } from '@/services/api';
import type {
  FacilityRead,
  GraphNodeListItem,
  GraphNodeRead,
  GraphNodeType,
  GraphRelationshipRead,
  IndustrialProcessRead,
  KnowledgeGraphFilters,
  PaginationParams,
  PathwayStageRead,
  ResourceFlowRead,
  TraversalResult,
} from '@/types/knowledge-graph';

const BASE = '/knowledge-graph';

export interface CreateNodeInput {
  entity_type: GraphNodeType;
  entity_id: string;
  display_name: string;
  canonical_identifier?: string;
  node_status?: string;
  source_type?: string;
  description?: string;
  organisation_id?: string;
}

export interface CreateRelationshipInput {
  source_node_id: string;
  target_node_id: string;
  relationship_type: string;
  relationship_description?: string;
  evidence_record_id?: string;
  verification_status?: string;
  confidence_metadata?: Record<string, unknown>;
  valid_from?: string;
  valid_until?: string;
}

export interface VerifyRelationshipInput {
  evidence_record_id?: string;
}

export interface TraverseInput {
  start_node_id: string;
  direction?: 'outgoing' | 'incoming' | 'both';
  max_depth?: number;
  node_types?: string[];
  relationship_types?: string[];
  relationship_statuses?: string[];
  verification_statuses?: string[];
}

export interface CreateFacilityInput {
  name: string;
  facility_type?: string;
  industrial_sector?: string;
  address?: string;
  country?: string;
  state?: string;
  city?: string;
  latitude?: number;
  longitude?: number;
  description?: string;
  verification_status?: string;
  data_source?: string;
  status?: string;
}

export interface CreateProcessInput {
  facility_id: string;
  process_code: string;
  process_name: string;
  process_category?: string;
  description?: string;
  industrial_sector?: string;
  status?: string;
  process_version?: string;
  evidence_reference?: string;
}

export interface CreateResourceFlowInput {
  source_facility_id?: string;
  source_process_id?: string;
  source_material_id?: string;
  destination_facility_id?: string;
  destination_process_id?: string;
  destination_application_id?: string;
  material_profile_id?: string;
  batch_reference?: string;
  flow_type: string;
  quantity?: number;
  quantity_unit?: string;
  reporting_period?: string;
  flow_status?: string;
  evidence_reference?: string;
  verification_status?: string;
}

export interface CreatePathwayInput {
  pathway_name: string;
  starting_node_id: string;
  ending_node_id: string;
  description?: string;
  pathway_status?: string;
  pathway_version?: string;
  evidence_references?: string;
  stages?: Array<{
    stage_order: number;
    stage_type: string;
    node_id?: string;
    relationship_id?: string;
    description?: string;
    evidence_reference?: string;
    status?: string;
  }>;
}

export interface ReviewPathwayInput {
  pathway_status: string;
  review_notes?: string;
}

export const knowledgeGraphService = {
  // ── Nodes ──
  async createNode(payload: CreateNodeInput): Promise<GraphNodeRead> {
    const response = await apiClient.post<GraphNodeRead>(`${BASE}/nodes`, payload);
    return response.data;
  },

  async listNodes(
    filters?: KnowledgeGraphFilters & PaginationParams,
  ): Promise<GraphNodeListItem[]> {
    const response = await apiClient.get<GraphNodeListItem[]>(`${BASE}/nodes`, {
      params: filters,
    });
    return response.data;
  },

  async getNode(nodeId: string): Promise<GraphNodeRead> {
    const response = await apiClient.get<GraphNodeRead>(`${BASE}/nodes/${nodeId}`);
    return response.data;
  },

  async updateNode(
    nodeId: string,
    payload: Partial<CreateNodeInput>,
  ): Promise<GraphNodeRead> {
    const response = await apiClient.patch<GraphNodeRead>(
      `${BASE}/nodes/${nodeId}`,
      payload,
    );
    return response.data;
  },

  // ── Relationships ──
  async createRelationship(
    payload: CreateRelationshipInput,
  ): Promise<GraphRelationshipRead> {
    const response = await apiClient.post<GraphRelationshipRead>(
      `${BASE}/relationships`,
      payload,
    );
    return response.data;
  },

  async listRelationships(
    filters?: KnowledgeGraphFilters & PaginationParams,
  ): Promise<GraphRelationshipRead[]> {
    const response = await apiClient.get<GraphRelationshipRead[]>(
      `${BASE}/relationships`,
      { params: filters },
    );
    return response.data;
  },

  async getRelationship(relationshipId: string): Promise<GraphRelationshipRead> {
    const response = await apiClient.get<GraphRelationshipRead>(
      `${BASE}/relationships/${relationshipId}`,
    );
    return response.data;
  },

  async updateRelationship(
    relationshipId: string,
    payload: Partial<CreateRelationshipInput>,
  ): Promise<GraphRelationshipRead> {
    const response = await apiClient.patch<GraphRelationshipRead>(
      `${BASE}/relationships/${relationshipId}`,
      payload,
    );
    return response.data;
  },

  async verifyRelationship(
    relationshipId: string,
    payload?: VerifyRelationshipInput,
  ): Promise<GraphRelationshipRead> {
    const response = await apiClient.post<GraphRelationshipRead>(
      `${BASE}/relationships/${relationshipId}/verify`,
      payload,
    );
    return response.data;
  },

  async rejectRelationship(relationshipId: string): Promise<GraphRelationshipRead> {
    const response = await apiClient.post<GraphRelationshipRead>(
      `${BASE}/relationships/${relationshipId}/reject`,
    );
    return response.data;
  },

  // ── Facilities ──
  async createFacility(payload: CreateFacilityInput): Promise<FacilityRead> {
    const response = await apiClient.post<FacilityRead>(`${BASE}/facilities`, payload);
    return response.data;
  },

  async updateFacility(
    facilityId: string,
    payload: Partial<CreateFacilityInput>,
  ): Promise<FacilityRead> {
    const response = await apiClient.patch<FacilityRead>(
      `${BASE}/facilities/${facilityId}`,
      payload,
    );
    return response.data;
  },

  async listFacilities(
    filters?: KnowledgeGraphFilters & PaginationParams,
  ): Promise<FacilityRead[]> {
    const response = await apiClient.get<FacilityRead[]>(`${BASE}/facilities`, {
      params: filters,
    });
    return response.data;
  },

  async getFacility(facilityId: string): Promise<FacilityRead> {
    const response = await apiClient.get<FacilityRead>(
      `${BASE}/facilities/${facilityId}`,
    );
    return response.data;
  },

  async getFacilityGraph(
    facilityId: string,
    maxDepth: number,
  ): Promise<TraversalResult> {
    const response = await apiClient.get<TraversalResult>(
      `${BASE}/facilities/${facilityId}/graph`,
      { params: { max_depth: maxDepth } },
    );
    return response.data;
  },

  // ── Processes ──
  async createProcess(payload: CreateProcessInput): Promise<IndustrialProcessRead> {
    const response = await apiClient.post<IndustrialProcessRead>(
      `${BASE}/processes`,
      payload,
    );
    return response.data;
  },

  async listProcesses(
    filters?: KnowledgeGraphFilters & PaginationParams,
  ): Promise<IndustrialProcessRead[]> {
    const response = await apiClient.get<IndustrialProcessRead[]>(
      `${BASE}/processes`,
      { params: filters },
    );
    return response.data;
  },

  async getProcess(processId: string): Promise<IndustrialProcessRead> {
    const response = await apiClient.get<IndustrialProcessRead>(
      `${BASE}/processes/${processId}`,
    );
    return response.data;
  },

  async getProcessInputsOutputs(processId: string): Promise<{
    process_id: string;
    inputs: Array<{
      relationship_id: string;
      target_node_id: string;
      relationship_type: string;
      relationship_status: string;
      verification_status: string;
    }>;
    outputs: Array<{
      relationship_id: string;
      target_node_id: string;
      relationship_type: string;
      relationship_status: string;
      verification_status: string;
    }>;
  }> {
    const response = await apiClient.get(
      `${BASE}/processes/${processId}/inputs-outputs`,
    );
    return response.data;
  },

  // ── Resource flows ──
  async createResourceFlow(
    payload: CreateResourceFlowInput,
  ): Promise<ResourceFlowRead> {
    const response = await apiClient.post<ResourceFlowRead>(
      `${BASE}/resource-flows`,
      payload,
    );
    return response.data;
  },

  async listResourceFlows(
    filters?: KnowledgeGraphFilters & PaginationParams,
  ): Promise<ResourceFlowRead[]> {
    const response = await apiClient.get<ResourceFlowRead[]>(
      `${BASE}/resource-flows`,
      { params: filters },
    );
    return response.data;
  },

  async getResourceFlow(flowId: string): Promise<ResourceFlowRead> {
    const response = await apiClient.get<ResourceFlowRead>(
      `${BASE}/resource-flows/${flowId}`,
    );
    return response.data;
  },

  // ── Traversal ──
  async traverse(input: TraverseInput): Promise<TraversalResult> {
    const response = await apiClient.post<TraversalResult>(
      `${BASE}/traverse`,
      input,
    );
    return response.data;
  },

  async getNodeConnections(
    nodeId: string,
    params?: {
      direction?: 'outgoing' | 'incoming' | 'both';
      relationship_type?: string;
      relationship_status?: string;
      limit?: number;
      offset?: number;
    },
  ): Promise<GraphRelationshipRead[]> {
    const response = await apiClient.get<GraphRelationshipRead[]>(
      `${BASE}/nodes/${nodeId}/connections`,
      { params },
    );
    return response.data;
  },

  async getNodeEvidence(nodeId: string): Promise<Array<GraphRelationshipRead>> {
    const response = await apiClient.get<Array<GraphRelationshipRead>>(
      `${BASE}/nodes/${nodeId}/evidence`,
    );
    return response.data;
  },

  // ── Pathways ──
  async createPathway(payload: CreatePathwayInput): Promise<{
    id: string;
    pathway_name: string;
    stages: PathwayStageRead[];
  }> {
    const response = await apiClient.post(`${BASE}/pathways`, payload);
    return response.data;
  },

  async listPathways(
    filters?: KnowledgeGraphFilters & PaginationParams,
  ): Promise<Array<IndustrialProcessRead & { stages: PathwayStageRead[] }>> {
    const response = await apiClient.get(`${BASE}/pathways`, {
      params: filters,
    });
    return response.data;
  },

  async getPathway(pathwayId: string): Promise<{
    id: string;
    pathway_name: string;
    stages: PathwayStageRead[];
  }> {
    const response = await apiClient.get(`${BASE}/pathways/${pathwayId}`);
    return response.data;
  },

  async reviewPathway(
    pathwayId: string,
    payload: ReviewPathwayInput,
  ): Promise<{ id: string; pathway_name: string }> {
    const response = await apiClient.post(
      `${BASE}/pathways/${pathwayId}/review`,
      payload,
    );
    return response.data;
  },

  // ── Reference metadata ──
  async nodeTypes(): Promise<Array<{ value: string; label: string }>> {
    const response = await apiClient.get(`${BASE}/reference/node-types`);
    return response.data;
  },

  async relationshipTypes(): Promise<Array<{ value: string; label: string }>> {
    const response = await apiClient.get(`${BASE}/reference/relationship-types`);
    return response.data;
  },

  async flowTypes(): Promise<Array<{
    value: string;
    label: string;
    is_potential: boolean;
  }>> {
    const response = await apiClient.get(`${BASE}/reference/flow-types`);
    return response.data;
  },
};
