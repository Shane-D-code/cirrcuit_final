import { apiClient } from '@/services/api';
import type {
  AssessmentReport,
  AssessmentReportCreateInput,
  AssessmentReportListResponse,
  AssessmentReportUpdateInput,
  AssessmentSnapshot,
  AssessmentSnapshotCreateInput,
  AssessmentSnapshotListResponse,
} from '@/types/report';

const BASE = '/reports';

export const reportsService = {
  async generateReport(
    payload: AssessmentReportCreateInput,
  ): Promise<AssessmentReport> {
    const response = await apiClient.post<AssessmentReport>(BASE, payload);
    return response.data;
  },

  async listReports(
    params?: {
      material_profile_id?: string | null;
      application_id?: string | null;
      status?: string | null;
      page?: number;
      page_size?: number;
    },
  ): Promise<AssessmentReportListResponse> {
    const response = await apiClient.get<AssessmentReportListResponse>(BASE, {
      params,
    });
    return response.data;
  },

  async getReport(reportId: string): Promise<AssessmentReport> {
    const response = await apiClient.get<AssessmentReport>(`${BASE}/${reportId}`);
    return response.data;
  },

  async updateReport(
    reportId: string,
    payload: AssessmentReportUpdateInput,
  ): Promise<AssessmentReport> {
    const response = await apiClient.patch<AssessmentReport>(
      `${BASE}/${reportId}`,
      payload,
    );
    return response.data;
  },

  async downloadReport(reportId: string): Promise<Blob> {
    const response = await apiClient.get(`${BASE}/${reportId}/download`, {
      responseType: 'blob',
    });
    return response.data as Blob;
  },

  // ── Assessment snapshots ──────────────────────────────────────────────

  async createSnapshot(
    payload: AssessmentSnapshotCreateInput,
  ): Promise<AssessmentSnapshot> {
    const response = await apiClient.post<AssessmentSnapshot>(
      `${BASE}/snapshots`,
      payload,
    );
    return response.data;
  },

  async listSnapshots(
    params?: {
      suitability_assessment_id?: string | null;
      page?: number;
      page_size?: number;
    },
  ): Promise<AssessmentSnapshotListResponse> {
    const response = await apiClient.get<AssessmentSnapshotListResponse>(
      `${BASE}/snapshots`,
      { params },
    );
    return response.data;
  },

  async getSnapshot(snapshotId: string): Promise<AssessmentSnapshot> {
    const response = await apiClient.get<AssessmentSnapshot>(
      `${BASE}/snapshots/${snapshotId}`,
    );
    return response.data;
  },
};
