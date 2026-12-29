import { apiClient } from '@/services/api';
import type {
  ApplicationRequirement,
  ApplicationRequirementAssessment,
  ApplicationRequirementCreateInput,
  ApplicationRequirementUpdateInput,
  ApplicationRequirementVersion,
  ApplicationRequirementVersionListResponse,
  RequirementVersionCreateRequest,
  IndustrialApplication,
  IndustrialApplicationCreateInput,
  IndustrialApplicationUpdateInput,
  MaterialApplicationSuitability,
  MultiApplicationComparisonRequest,
  MultiApplicationComparisonResponse,
  SuitabilityAssessmentRequest,
  SuitabilityAssessmentResponse,
  SuitabilityAssessmentUpdateInput,
} from '@/types/application-suitability';

const BASE = '/material-intelligence';

export const applicationSuitabilityService = {
  // ── Industrial Applications ──────────────────────────────────────────

  async listApplications(params?: {
    scope?: string;
    industrial_sector?: string;
    is_active?: boolean;
    search?: string;
    limit?: number;
  }): Promise<IndustrialApplication[]> {
    const response = await apiClient.get<IndustrialApplication[]>(
      `${BASE}/applications`,
      { params },
    );
    return response.data;
  },

  async createApplication(
    payload: IndustrialApplicationCreateInput,
  ): Promise<IndustrialApplication> {
    const response = await apiClient.post<IndustrialApplication>(
      `${BASE}/applications`,
      payload,
    );
    return response.data;
  },

  async getApplication(applicationId: string): Promise<IndustrialApplication> {
    const response = await apiClient.get<IndustrialApplication>(
      `${BASE}/applications/${applicationId}`,
    );
    return response.data;
  },

  async updateApplication(
    applicationId: string,
    payload: IndustrialApplicationUpdateInput,
  ): Promise<IndustrialApplication> {
    const response = await apiClient.patch<IndustrialApplication>(
      `${BASE}/applications/${applicationId}`,
      payload,
    );
    return response.data;
  },

  async deleteApplication(applicationId: string): Promise<void> {
    await apiClient.delete(`${BASE}/applications/${applicationId}`);
  },

  // ── Application Requirements ─────────────────────────────────────────

  async listRequirements(applicationId: string): Promise<ApplicationRequirement[]> {
    const response = await apiClient.get<ApplicationRequirement[]>(
      `${BASE}/applications/${applicationId}/requirements`,
    );
    return response.data;
  },

  async createRequirement(
    applicationId: string,
    payload: ApplicationRequirementCreateInput,
  ): Promise<ApplicationRequirement> {
    const response = await apiClient.post<ApplicationRequirement>(
      `${BASE}/applications/${applicationId}/requirements`,
      payload,
    );
    return response.data;
  },

  async getRequirement(
    applicationId: string,
    requirementId: string,
  ): Promise<ApplicationRequirement> {
    const response = await apiClient.get<ApplicationRequirement>(
      `${BASE}/applications/${applicationId}/requirements/${requirementId}`,
    );
    return response.data;
  },

  async updateRequirement(
    applicationId: string,
    requirementId: string,
    payload: ApplicationRequirementUpdateInput,
  ): Promise<ApplicationRequirement> {
    const response = await apiClient.patch<ApplicationRequirement>(
      `${BASE}/applications/${applicationId}/requirements/${requirementId}`,
      payload,
    );
    return response.data;
  },

  async deleteRequirement(
    applicationId: string,
    requirementId: string,
  ): Promise<void> {
    await apiClient.delete(
      `${BASE}/applications/${applicationId}/requirements/${requirementId}`,
    );
  },

  // ── Suitability Assessments ──────────────────────────────────────────

  async evaluateSuitability(
    payload: SuitabilityAssessmentRequest,
  ): Promise<SuitabilityAssessmentResponse> {
    const response = await apiClient.post<SuitabilityAssessmentResponse>(
      `${BASE}/suitability/evaluate`,
      payload,
    );
    return response.data;
  },

  async listSuitabilityAssessments(params?: {
    material_profile_id?: string;
    application_id?: string;
    status?: string;
    limit?: number;
  }): Promise<MaterialApplicationSuitability[]> {
    const response = await apiClient.get<MaterialApplicationSuitability[]>(
      `${BASE}/suitability`,
      { params },
    );
    return response.data;
  },

  async getSuitabilityAssessment(
    assessmentId: string,
  ): Promise<MaterialApplicationSuitability> {
    const response = await apiClient.get<MaterialApplicationSuitability>(
      `${BASE}/suitability/${assessmentId}`,
    );
    return response.data;
  },

  async updateSuitabilityStatus(
    assessmentId: string,
    payload: SuitabilityAssessmentUpdateInput,
  ): Promise<MaterialApplicationSuitability> {
    const response = await apiClient.patch<MaterialApplicationSuitability>(
      `${BASE}/suitability/${assessmentId}/status`,
      payload,
    );
    return response.data;
  },

  async listRequirementAssessments(
    assessmentId: string,
  ): Promise<ApplicationRequirementAssessment[]> {
    const response = await apiClient.get<ApplicationRequirementAssessment[]>(
      `${BASE}/suitability/${assessmentId}/requirements`,
    );
    return response.data;
  },

  // ── Multi-application comparison ─────────────────────────────────────

  async compareMultiApplication(
    payload: MultiApplicationComparisonRequest,
  ): Promise<MultiApplicationComparisonResponse> {
    const response = await apiClient.post<MultiApplicationComparisonResponse>(
      `${BASE}/suitability/compare-multi`,
      payload,
    );
    return response.data;
  },

  // ── Requirement Versions ──────────────────────────────────────────

  async listRequirementVersions(
    applicationId: string,
    requirementId: string,
  ): Promise<ApplicationRequirementVersionListResponse> {
    const response = await apiClient.get<ApplicationRequirementVersionListResponse>(
      `${BASE}/applications/${applicationId}/requirements/${requirementId}/versions`,
    );
    return response.data;
  },

  async getRequirementVersion(
    applicationId: string,
    requirementId: string,
    versionId: string,
  ): Promise<ApplicationRequirementVersion> {
    const response = await apiClient.get<ApplicationRequirementVersion>(
      `${BASE}/applications/${applicationId}/requirements/${requirementId}/versions/${versionId}`,
    );
    return response.data;
  },

  async createRequirementVersion(
    applicationId: string,
    requirementId: string,
    payload: RequirementVersionCreateRequest,
  ): Promise<ApplicationRequirementVersion> {
    const response = await apiClient.post<ApplicationRequirementVersion>(
      `${BASE}/applications/${applicationId}/requirements/${requirementId}/versions`,
      payload,
    );
    return response.data;
  },
};
