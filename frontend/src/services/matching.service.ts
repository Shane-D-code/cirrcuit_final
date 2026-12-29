import { apiClient } from '@/services/api';
import type {
  CostAssumptionProfileRead,
  CostAssumptionsInput,
  DeliveryLocationCreate,
  DeliveryLocationRead,
  MatchDecisionCreate,
  MatchDecisionRead,
  MatchRunCreate,
  MatchRunInvalidateRequest,
  MatchRunRead,
  MatchResultRead,
  NearbySupplyItem,
  ReEvaluationCheckItem,
  ScoringConfigRead,
} from '@/types/matching';

export const matchingService = {
  // ---------------------------------------------------------------------------
  // Module H: delivery locations & nearby discovery
  // ---------------------------------------------------------------------------

  async listDeliveryLocations(): Promise<DeliveryLocationRead[]> {
    const response = await apiClient.get<DeliveryLocationRead[]>(
      "/matches/delivery-locations"
    );
    return response.data;
  },

  async createDeliveryLocation(
    payload: DeliveryLocationCreate
  ): Promise<DeliveryLocationRead> {
    const response = await apiClient.post<DeliveryLocationRead>(
      "/matches/delivery-locations",
      payload
    );
    return response.data;
  },

  async updateDeliveryLocation(
    locationId: string,
    payload: Partial<DeliveryLocationCreate>
  ): Promise<DeliveryLocationRead> {
    const response = await apiClient.patch<DeliveryLocationRead>(
      `/matches/delivery-locations/${locationId}`,
      payload
    );
    return response.data;
  },

  async nearbySupply(
    deliveryLocationId: string,
    radiusKm: number,
    limit = 50
  ): Promise<NearbySupplyItem[]> {
    const response = await apiClient.get<NearbySupplyItem[]>(
      "/matches/nearby-supply",
      {
        params: {
          delivery_location_id: deliveryLocationId,
          radius_km: radiusKm,
          limit,
        },
      }
    );
    return response.data;
  },

  // ---------------------------------------------------------------------------
  // Module D: cost assumption profiles
  // ---------------------------------------------------------------------------

  async listCostAssumptionProfiles(): Promise<CostAssumptionProfileRead[]> {
    const response = await apiClient.get<CostAssumptionProfileRead[]>(
      "/matches/cost-assumption-profiles"
    );
    return response.data;
  },

  async createCostAssumptionProfile(
    payload: CostAssumptionsInput & { name: string; notes?: string }
  ): Promise<CostAssumptionProfileRead> {
    const response = await apiClient.post<CostAssumptionProfileRead>(
      "/matches/cost-assumption-profiles",
      payload
    );
    return response.data;
  },

  // ---------------------------------------------------------------------------
  // Module C: scoring configuration
  // ---------------------------------------------------------------------------

  async listScoringConfigs(): Promise<ScoringConfigRead[]> {
    const response = await apiClient.get<ScoringConfigRead[]>("/matches/scoring-configs");
    return response.data;
  },

  async createScoringConfig(payload: {
    config_version: string;
    description: string;
    weights: Record<string, number>;
    assumptions: Record<string, unknown>;
  }): Promise<ScoringConfigRead> {
    const response = await apiClient.post<ScoringConfigRead>(
      "/matches/scoring-configs",
      payload
    );
    return response.data;
  },

  // ---------------------------------------------------------------------------
  // Modules A-F: match runs
  // ---------------------------------------------------------------------------

  async runMatch(payload: MatchRunCreate): Promise<MatchRunRead> {
    const response = await apiClient.post<MatchRunRead>("/matches/run", payload);
    return response.data;
  },

  async listRuns(params?: {
    status?: string;
    perspective?: string;
    limit?: number;
  }): Promise<MatchRunRead[]> {
    const response = await apiClient.get<MatchRunRead[]>("/matches/runs", { params });
    return response.data;
  },

  async getRun(runId: string): Promise<MatchRunRead> {
    const response = await apiClient.get<MatchRunRead>(`/matches/runs/${runId}`);
    return response.data;
  },

  async invalidateRun(runId: string, reason: string): Promise<MatchRunRead> {
    const response = await apiClient.post<MatchRunRead>(
      `/matches/runs/${runId}/invalidate`,
      { reason } as MatchRunInvalidateRequest
    );
    return response.data;
  },

  async reEvaluationCheck(): Promise<ReEvaluationCheckItem[]> {
    const response = await apiClient.get<ReEvaluationCheckItem[]>(
      "/matches/re-evaluation-check"
    );
    return response.data;
  },

  async reEvaluateStaleRuns(): Promise<MatchRunRead[]> {
    const response = await apiClient.post<MatchRunRead[]>("/matches/re-evaluate");
    return response.data;
  },

  async recommendedMatches(params?: {
    run_id?: string;
    min_score?: number;
    limit?: number;
  }): Promise<MatchResultRead[]> {
    const response = await apiClient.get<MatchResultRead[]>("/matches/recommended", {
      params,
    });
    return response.data;
  },

  async compareMatches(resultIds: string[]): Promise<{
    results: MatchResultRead[];
    compared_attributes: string[];
  }> {
    const response = await apiClient.get<{
      results: MatchResultRead[];
      compared_attributes: string[];
    }>("/matches/compare", { params: { result_ids: resultIds } });
    return response.data;
  },

  async getResult(resultId: string): Promise<MatchResultRead> {
    const response = await apiClient.get<MatchResultRead>(
      `/matches/results/${resultId}`
    );
    return response.data;
  },

  async decideOnMatch(
    resultId: string,
    payload: MatchDecisionCreate
  ): Promise<MatchDecisionRead> {
    const response = await apiClient.post<MatchDecisionRead>(
      `/matches/results/${resultId}/decisions`,
      payload
    );
    return response.data;
  },

  async listDecisions(resultId: string): Promise<MatchDecisionRead[]> {
    const response = await apiClient.get<MatchDecisionRead[]>(
      `/matches/results/${resultId}/decisions`
    );
    return response.data;
  },
};
