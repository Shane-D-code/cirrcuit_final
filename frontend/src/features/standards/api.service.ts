import { apiClient } from '@/services/api';
import type {
  Standard,
  StandardCreateInput,
  StandardUpdateInput,
  StandardEdition,
  StandardEditionCreateInput,
  StandardEditionUpdateInput,
  StandardClause,
  StandardClauseCreateInput,
  StandardClauseUpdateInput,
  StandardReviewAction,
  StandardsListParams,
} from '@/types/standards';

const BASE = '/standards';

export const standardsService = {
  // ── Standards ────────────────────────────────────────────────────────────

  async listStandards(
    params?: StandardsListParams,
  ): Promise<Standard[]> {
    const response = await apiClient.get<Standard[]>(BASE, { params });
    return response.data;
  },

  async createStandard(
    payload: StandardCreateInput,
  ): Promise<Standard> {
    const response = await apiClient.post<Standard>(BASE, payload);
    return response.data;
  },

  async getStandard(standardId: string): Promise<Standard> {
    const response = await apiClient.get<Standard>(`${BASE}/${standardId}`);
    return response.data;
  },

  async updateStandard(
    standardId: string,
    payload: StandardUpdateInput,
  ): Promise<Standard> {
    const response = await apiClient.patch<Standard>(
      `${BASE}/${standardId}`,
      payload,
    );
    return response.data;
  },

  async deleteStandard(standardId: string): Promise<void> {
    await apiClient.delete(`${BASE}/${standardId}`);
  },

  async reviewStandard(
    standardId: string,
    payload: StandardReviewAction,
  ): Promise<Standard> {
    const response = await apiClient.post<Standard>(
      `${BASE}/${standardId}/review`,
      payload,
    );
    return response.data;
  },

  // ── Editions ─────────────────────────────────────────────────────────────

  async listEditions(
    standardId: string,
    params?: { status?: string | null; limit?: number; offset?: number },
  ): Promise<StandardEdition[]> {
    const response = await apiClient.get<StandardEdition[]>(
      `${BASE}/${standardId}/editions`,
      { params },
    );
    return response.data;
  },

  async createEdition(
    standardId: string,
    payload: StandardEditionCreateInput,
  ): Promise<StandardEdition> {
    const response = await apiClient.post<StandardEdition>(
      `${BASE}/${standardId}/editions`,
      payload,
    );
    return response.data;
  },

  async getEdition(
    standardId: string,
    editionId: string,
  ): Promise<StandardEdition> {
    const response = await apiClient.get<StandardEdition>(
      `${BASE}/${standardId}/editions/${editionId}`,
    );
    return response.data;
  },

  async updateEdition(
    standardId: string,
    editionId: string,
    payload: StandardEditionUpdateInput,
  ): Promise<StandardEdition> {
    const response = await apiClient.patch<StandardEdition>(
      `${BASE}/${standardId}/editions/${editionId}`,
      payload,
    );
    return response.data;
  },

  async reviewEdition(
    standardId: string,
    editionId: string,
    payload: StandardReviewAction,
  ): Promise<StandardEdition> {
    const response = await apiClient.post<StandardEdition>(
      `${BASE}/${standardId}/editions/${editionId}/review`,
      payload,
    );
    return response.data;
  },

  // ── Clauses ──────────────────────────────────────────────────────────────

  async listClauses(
    standardId: string,
    editionId: string,
    params?: {
      verification_status?: string | null;
      limit?: number;
      offset?: number;
    },
  ): Promise<StandardClause[]> {
    const response = await apiClient.get<StandardClause[]>(
      `${BASE}/${standardId}/editions/${editionId}/clauses`,
      { params },
    );
    return response.data;
  },

  async createClause(
    standardId: string,
    editionId: string,
    payload: StandardClauseCreateInput,
  ): Promise<StandardClause> {
    const response = await apiClient.post<StandardClause>(
      `${BASE}/${standardId}/editions/${editionId}/clauses`,
      payload,
    );
    return response.data;
  },

  async getClause(clauseId: string): Promise<StandardClause> {
    const response = await apiClient.get<StandardClause>(
      `${BASE}/clauses/${clauseId}`,
    );
    return response.data;
  },

  async updateClause(
    standardId: string,
    editionId: string,
    clauseId: string,
    payload: StandardClauseUpdateInput,
  ): Promise<StandardClause> {
    const response = await apiClient.patch<StandardClause>(
      `${BASE}/${standardId}/editions/${editionId}/clauses/${clauseId}`,
      payload,
    );
    return response.data;
  },

  // ── Reference metadata ───────────────────────────────────────────────────

  async governanceStates(): Promise<string[]> {
    const response = await apiClient.get<string[]>(
      `${BASE}/reference/governance-states`,
    );
    return response.data;
  },

  async verificationStatuses(): Promise<string[]> {
    const response = await apiClient.get<string[]>(
      `${BASE}/reference/verification-statuses`,
    );
    return response.data;
  },
};
