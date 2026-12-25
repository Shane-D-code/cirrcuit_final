import { apiClient } from '@/services/api';
import type {
  CompareObservationsInput,
  ComparisonResponse,
  MaterialConcept,
  MaterialConceptCreateInput,
  MaterialProfileCreateInput,
  MaterialProfileListResponse,
  MaterialProfileRead,
  MaterialProfileUpdateInput,
  MaterialPropertyObservationRead,
  MeasurementConditionCreateInput,
  MeasurementConditionRead,
  ObservationCreateInput,
  ObservationStatus,
  ObservationVersionRead,
  ProfileCompleteness,
  ProfileStatistics,
  ProfileStatisticsParams,
  PropertyDefinition,
  PropertyDefinitionCreateInput,
  SupersedeObservationInput,
} from '@/types/material-intelligence';

const BASE = '/material-intelligence';

export interface ListProfilesParams {
  profile_type?: string;
  organisation_id?: string;
  material_concept_id?: string;
  page?: number;
  page_size?: number;
}

export const materialIntelligenceService = {
  async listProfiles(
    params?: ListProfilesParams,
  ): Promise<MaterialProfileListResponse> {
    const response = await apiClient.get<MaterialProfileListResponse>(
      `${BASE}/profiles`,
      { params },
    );
    return response.data;
  },

  async getProfile(profileId: string): Promise<MaterialProfileRead> {
    const response = await apiClient.get<MaterialProfileRead>(
      `${BASE}/profiles/${profileId}`,
    );
    return response.data;
  },

  async createProfile(
    payload: MaterialProfileCreateInput,
  ): Promise<MaterialProfileRead> {
    const response = await apiClient.post<MaterialProfileRead>(
      `${BASE}/profiles`,
      payload,
    );
    return response.data;
  },

  async updateProfile(
    profileId: string,
    payload: MaterialProfileUpdateInput,
  ): Promise<MaterialProfileRead> {
    const response = await apiClient.patch<MaterialProfileRead>(
      `${BASE}/profiles/${profileId}`,
      payload,
    );
    return response.data;
  },

  async listObservations(
    profileId: string,
    params?: { status?: ObservationStatus },
  ): Promise<MaterialPropertyObservationRead[]> {
    const response = await apiClient.get<
      MaterialPropertyObservationRead[] | { items: MaterialPropertyObservationRead[] }
    >(`${BASE}/profiles/${profileId}/observations`, { params });
    const data = response.data;
    return Array.isArray(data) ? data : (data.items ?? []);
  },

  async createObservation(
    profileId: string,
    payload: ObservationCreateInput,
  ): Promise<MaterialPropertyObservationRead> {
    const response = await apiClient.post<MaterialPropertyObservationRead>(
      `${BASE}/profiles/${profileId}/observations`,
      payload,
    );
    return response.data;
  },

  async getObservation(
    observationId: string,
  ): Promise<MaterialPropertyObservationRead> {
    const response = await apiClient.get<MaterialPropertyObservationRead>(
      `${BASE}/observations/${observationId}`,
    );
    return response.data;
  },

  async reviewObservation(
    observationId: string,
    confirmed?: boolean,
  ): Promise<MaterialPropertyObservationRead> {
    const params =
      confirmed === undefined ? undefined : { confirmed: String(confirmed) };
    const response = await apiClient.post<MaterialPropertyObservationRead>(
      `${BASE}/observations/${observationId}/review`,
      undefined,
      { params },
    );
    return response.data;
  },

  async supersedeObservation(
    observationId: string,
    payload: SupersedeObservationInput,
  ): Promise<MaterialPropertyObservationRead> {
    const response = await apiClient.post<MaterialPropertyObservationRead>(
      `${BASE}/observations/${observationId}/supersede`,
      payload,
    );
    return response.data;
  },

  async getObservationVersions(
    observationId: string,
  ): Promise<ObservationVersionRead[]> {
    const response = await apiClient.get<ObservationVersionRead[]>(
      `${BASE}/observations/${observationId}/versions`,
    );
    return response.data;
  },

  async createMeasurementCondition(
    observationId: string,
    payload: MeasurementConditionCreateInput,
  ): Promise<MeasurementConditionRead> {
    const response = await apiClient.post<MeasurementConditionRead>(
      `${BASE}/observations/${observationId}/conditions`,
      payload,
    );
    return response.data;
  },

  async compareObservations(
    payload: CompareObservationsInput,
  ): Promise<ComparisonResponse> {
    const response = await apiClient.post<ComparisonResponse>(
      `${BASE}/observations/compare`,
      payload,
    );
    return response.data;
  },

  async getStatistics(
    profileId: string,
    params?: ProfileStatisticsParams,
  ): Promise<ProfileStatistics> {
    const response = await apiClient.get<ProfileStatistics>(
      `${BASE}/profiles/${profileId}/statistics`,
      { params },
    );
    return response.data;
  },

  async getCompleteness(profileId: string): Promise<ProfileCompleteness> {
    const response = await apiClient.get<ProfileCompleteness>(
      `${BASE}/profiles/${profileId}/completeness`,
    );
    return response.data;
  },

  async listMaterialConcepts(search?: string): Promise<MaterialConcept[]> {
    const response = await apiClient.get<MaterialConcept[]>(
      `${BASE}/material-concepts`,
      { params: search ? { search } : undefined },
    );
    return response.data;
  },

  async createMaterialConcept(
    payload: MaterialConceptCreateInput,
  ): Promise<MaterialConcept> {
    const response = await apiClient.post<MaterialConcept>(
      `${BASE}/material-concepts`,
      payload,
    );
    return response.data;
  },

  async listPropertyDefinitions(search?: string): Promise<PropertyDefinition[]> {
    const response = await apiClient.get<PropertyDefinition[]>(
      `${BASE}/property-definitions`,
      { params: search ? { search } : undefined },
    );
    return response.data;
  },

  async createPropertyDefinition(
    payload: PropertyDefinitionCreateInput,
  ): Promise<PropertyDefinition> {
    const response = await apiClient.post<PropertyDefinition>(
      `${BASE}/property-definitions`,
      payload,
    );
    return response.data;
  },
};
