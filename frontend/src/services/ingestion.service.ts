import { apiClient } from '@/services/api';
import type {
  DocumentUploadResponse,
  IngestionDocument,
  IngestionDocumentList,
  IngestionJob,
  IngestionJobList,
  IngestionUploadMetadata,
  ProcessingEvent,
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
};

export type IngestionServiceError = ReturnType<typeof getApiError>;
