import { apiClient } from '@/services/api';
import type {
  DocumentUploadResponse,
  IngestionDocument,
  IngestionDocumentList,
  IngestionJob,
  IngestionJobList,
  IngestionUploadMetadata,
  ProcessingEvent,
  ExtractionResult,
  ExtractionStartResponse,
  ExtractedMaterial,
  ExtractedProperty,
  EvidenceRecord,
  JobStageList,
  JobRetryResponse,
  JobCancelResponse,
  ExtractionVersionCompare,
  QualityFindingList,
  IngestionDocumentUpdateInput,
} from '@/types/ingestion';
import { getApiError } from '@/utils/apiError';

const DOCUMENTS_PATH = '/ingestion/documents';
const JOBS_PATH = '/ingestion/jobs';

export const ingestionService = {
  async uploadDocument(
    file: File,
    metadata: IngestionUploadMetadata = {},
    onProgress?: (progress: number) => void
  ): Promise<DocumentUploadResponse> {
    const formData = new FormData();
    formData.append('file', file);
    if (metadata.document_category != null) {
      formData.append('document_category', metadata.document_category);
    }
    if (metadata.description != null) {
      formData.append('description', metadata.description);
    }
    if (metadata.source_reference != null) {
      formData.append('source_reference', metadata.source_reference);
    }

    const response = await apiClient.post<DocumentUploadResponse>(
      DOCUMENTS_PATH,
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        onUploadProgress: (progressEvent) => {
          if (!onProgress || !progressEvent.total) {
            return;
          }
          onProgress(
            Math.round((progressEvent.loaded * 100) / progressEvent.total)
          );
        },
      }
    );
    return response.data;
  },

  async listEvidence(params?: {
    document_id?: string;
    review_status?: string;
    search?: string;
    limit?: number;
    offset?: number;
  }): Promise<{
    items: Array<{
      id: string;
      document_id: string;
      document_filename: string;
      extraction_result_id: string;
      evidence_type: string;
      page_number: number | null;
      table_identifier: string | null;
      source_text: string;
      extraction_method: string;
      extraction_confidence: number | null;
      material_name: string | null;
      property_name: string | null;
      canonical_property: string | null;
      raw_value: string | null;
      raw_unit: string | null;
      observation_id: string | null;
      observation_status: string | null;
      profile_id: string | null;
      created_at: string | null;
    }>;
    total: number;
    limit: number;
    offset: number;
  }> {
    const response = await apiClient.get('/ingestion/evidence', { params });
    return response.data;
  },

  async listDocuments(params?: {
    page?: number;
    page_size?: number;
    search?: string | null;
    format?: DocumentUploadResponse['detected_format'] | null;
    status?: string | null;
    processing_status?: string | null;
    date_from?: string | null;
    date_to?: string | null;
    sort_by?: string;
    sort_order?: string;
  }): Promise<IngestionDocumentList> {
    const response = await apiClient.get<IngestionDocumentList>(DOCUMENTS_PATH, {
      params,
    });
    return response.data;
  },

  async getDocument(documentId: string): Promise<IngestionDocument> {
    const response = await apiClient.get<IngestionDocument>(
      `${DOCUMENTS_PATH}/${documentId}`
    );
    return response.data;
  },

  async downloadDocument(documentId: string): Promise<Blob> {
    const response = await apiClient.get(
      `${DOCUMENTS_PATH}/${documentId}/download`,
      {
        responseType: 'blob',
      }
    );
    return response.data as Blob;
  },

  async archiveDocument(documentId: string): Promise<IngestionDocument> {
    const response = await apiClient.post<IngestionDocument>(
      `${DOCUMENTS_PATH}/${documentId}/archive`
    );
    return response.data;
  },

  async deleteDocument(documentId: string): Promise<void> {
    await apiClient.delete(`${DOCUMENTS_PATH}/${documentId}`);
  },

  async listJobs(params?: {
    page?: number;
    page_size?: number;
    document_id?: string | null;
    status?: string | null;
    job_type?: string | null;
  }): Promise<IngestionJobList> {
    const response = await apiClient.get<IngestionJobList>(JOBS_PATH, {
      params,
    });
    return response.data;
  },

  async getJob(jobId: string): Promise<IngestionJob> {
    const response = await apiClient.get<IngestionJob>(`${JOBS_PATH}/${jobId}`);
    return response.data;
  },

  async listDocumentJobs(
    documentId: string,
    params?: { page?: number; page_size?: number; status?: string | null }
  ): Promise<IngestionJobList> {
    const response = await apiClient.get<IngestionJobList>(
      `${DOCUMENTS_PATH}/${documentId}/jobs`,
      { params }
    );
    return response.data;
  },

  async listDocumentEvents(
    documentId: string,
    params?: { limit?: number; offset?: number }
  ): Promise<ProcessingEvent[]> {
    const response = await apiClient.get<ProcessingEvent[]>(
      `${DOCUMENTS_PATH}/${documentId}/events`,
      { params }
    );
    return response.data;
  },

  createDownloadUrl(documentId: string): string {
    const url = `${apiClient.defaults.baseURL}${DOCUMENTS_PATH}/${documentId}/download`;
    return url;
  },

  async updateDocumentMetadata(
    documentId: string,
    payload: IngestionDocumentUpdateInput,
  ): Promise<IngestionDocument> {
    const response = await apiClient.patch<IngestionDocument>(
      `${DOCUMENTS_PATH}/${documentId}`,
      payload,
    );
    return response.data;
  },

  async startExtraction(
    documentId: string,
    forceOcr: boolean = false
  ): Promise<ExtractionStartResponse> {
    const response = await apiClient.post<ExtractionStartResponse>(
      `${DOCUMENTS_PATH}/${documentId}/extract`,
      {},
      { params: { force_ocr: forceOcr } }
    );
    return response.data;
  },

  async getExtraction(documentId: string): Promise<ExtractionResult> {
    const response = await apiClient.get<ExtractionResult>(
      `${DOCUMENTS_PATH}/${documentId}/extraction`
    );
    return response.data;
  },

  async getExtractionHistory(documentId: string): Promise<ExtractionResult[]> {
    const response = await apiClient.get<ExtractionResult[]>(
      `${DOCUMENTS_PATH}/${documentId}/extraction/history`
    );
    return response.data;
  },

  async getMaterials(documentId: string): Promise<ExtractedMaterial[]> {
    const response = await apiClient.get<ExtractedMaterial[]>(
      `${DOCUMENTS_PATH}/${documentId}/materials`
    );
    return response.data;
  },

  async getProperties(documentId: string): Promise<ExtractedProperty[]> {
    const response = await apiClient.get<ExtractedProperty[]>(
      `${DOCUMENTS_PATH}/${documentId}/properties`
    );
    return response.data;
  },

  async verifyExtraction(
    extractionResultId: string,
    input: { decision_reason?: string | null; corrected_data?: Record<string, unknown> | null }
  ): Promise<{ extraction_result_id: string; review_status: string; status: string; decision: string }> {
    const response = await apiClient.post(
      `/ml-intelligence/extraction-results/${extractionResultId}/review`,
      { decision: 'approved', ...input }
    );
    return response.data;
  },

  async rejectExtraction(
    extractionResultId: string,
    input: { decision_reason?: string | null; corrected_data?: Record<string, unknown> | null }
  ): Promise<{ extraction_result_id: string; review_status: string; status: string; decision: string }> {
    const response = await apiClient.post(
      `/ml-intelligence/extraction-results/${extractionResultId}/review`,
      { decision: 'rejected', ...input }
    );
    return response.data;
  },

  async getEvidence(evidenceId: string): Promise<EvidenceRecord> {
    const response = await apiClient.get<EvidenceRecord>(
      `${DOCUMENTS_PATH}/evidence/${evidenceId}`
    );
    return response.data;
  },

  async getDocumentStages(documentId: string): Promise<JobStageList> {
    const response = await apiClient.get<JobStageList>(
      `${DOCUMENTS_PATH}/${documentId}/stages`
    );
    return response.data;
  },

  async getJobStages(jobId: string): Promise<JobStageList> {
    const response = await apiClient.get<JobStageList>(`${JOBS_PATH}/${jobId}/stages`);
    return response.data;
  },

  async retryJob(jobId: string): Promise<JobRetryResponse> {
    const response = await apiClient.post<JobRetryResponse>(
      `${JOBS_PATH}/${jobId}/retry`
    );
    return response.data;
  },

  async cancelJob(jobId: string): Promise<JobCancelResponse> {
    const response = await apiClient.post<JobCancelResponse>(
      `${JOBS_PATH}/${jobId}/cancel`
    );
    return response.data;
  },

  async reprocessDocument(documentId: string): Promise<JobRetryResponse> {
    const response = await apiClient.post<JobRetryResponse>(
      `${DOCUMENTS_PATH}/${documentId}/reprocess`
    );
    return response.data;
  },

  async compareExtractionVersions(
    documentId: string,
    fromVersion: string,
    toVersion: string
  ): Promise<ExtractionVersionCompare> {
    const response = await apiClient.get<ExtractionVersionCompare>(
      `${DOCUMENTS_PATH}/${documentId}/extraction/compare`,
      {
        params: { from: fromVersion, to: toVersion },
      }
    );
    return response.data;
  },

  async getQualityFindings(documentId: string): Promise<QualityFindingList> {
    const response = await apiClient.get<QualityFindingList>(
      `${DOCUMENTS_PATH}/${documentId}/quality-findings`
    );
    return response.data;
  },
};

export type IngestionServiceError = ReturnType<typeof getApiError>;
