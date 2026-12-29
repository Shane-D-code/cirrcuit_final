export type DocumentFormat = 'PDF' | 'DOCX' | 'XLSX' | 'CSV';

export type DocumentStatus = 'ACTIVE' | 'ARCHIVED' | 'DELETED';

export type ProcessingStatus =
  | 'UPLOADED'
  | 'QUEUED'
  | 'PROCESSING'
  | 'COMPLETED'
  | 'PARTIAL'
  | 'FAILED';

export type ExtractionStatus = 'EXTRACTED' | 'AMBIGUOUS' | 'UNVERIFIED' | 'REJECTED';

export type IngestionJobStatus =
  | 'QUEUED'
  | 'RUNNING'
  | 'RETRY_WAIT'
  | 'COMPLETED'
  | 'PARTIAL'
  | 'FAILED'
  | 'CANCEL_REQUESTED'
  | 'CANCELLED';

export const TERMINAL_JOB_STATUSES: IngestionJobStatus[] = [
  'COMPLETED',
  'PARTIAL',
  'FAILED',
  'CANCELLED',
];

export const TERMINAL_PROCESSING_STATUSES: ProcessingStatus[] = [
  'COMPLETED',
  'PARTIAL',
  'FAILED',
];

export interface IngestionDocument {
  id: string;
  organisation_id: string;
  uploaded_by: string;
  uploaded_by_name?: string | null;
  original_filename: string;
  mime_type: string;
  detected_format: DocumentFormat;
  file_extension: string;
  file_size_bytes: number;
  sha256_checksum: string;
  status: DocumentStatus;
  processing_status: ProcessingStatus;
  upload_source: string;
  document_category?: string | null;
  description?: string | null;
  source_reference?: string | null;
  created_at: string;
  updated_at: string;
  deleted_at?: string | null;
  latest_job?: IngestionJob | null;
}

export interface IngestionDocumentList {
  items: IngestionDocument[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface DocumentUploadResponse {
  document_id: string;
  filename: string;
  detected_format: DocumentFormat;
  size: number;
  checksum: string;
  upload_status: ProcessingStatus;
  processing_job_id: string;
  processing_status: ProcessingStatus;
}

export interface IngestionJob {
  id: string;
  organisation_id: string;
  document_id: string;
  job_type: string;
  status: IngestionJobStatus;
  progress_percentage: number;
  current_stage: string | null;
  attempt_count: number;
  max_attempts: number;
  error_code: string | null;
  error_message: string | null;
  duration_ms: number | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  updated_at: string;
}

export interface IngestionJobList {
  items: IngestionJob[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ProcessingEvent {
  id: string;
  organisation_id: string;
  document_id: string;
  job_id: string | null;
  event_type: string;
  stage: string | null;
  message: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface IngestionUploadMetadata {
  document_category?: string | null;
  description?: string | null;
  source_reference?: string | null;
}

export interface IngestionFileProgress {
  file: File;
  status: 'idle' | 'uploading' | 'completed' | 'failed' | 'duplicate';
  progress: number;
  error?: string;
  documentId?: string;
  jobId?: string;
  response?: DocumentUploadResponse;
}

export const UPLOAD_ACCEPT = '.pdf,.docx,.xlsx,.csv';

export const MAX_FILE_SIZES: Record<DocumentFormat, number> = {
  PDF: 25 * 1024 * 1024,
  DOCX: 20 * 1024 * 1024,
  XLSX: 20 * 1024 * 1024,
  CSV: 10 * 1024 * 1024,
};

export const FORMAT_LABELS: Record<DocumentFormat, string> = {
  PDF: 'PDF report',
  DOCX: 'Word document',
  XLSX: 'Excel spreadsheet',
  CSV: 'CSV dataset',
};

export interface IngestionDocumentUpdateInput {
  document_category?: string | null;
  description?: string | null;
  source_reference?: string | null;
}

export function formatForFile(file: File): DocumentFormat | null {
  const extension = file.name.slice(file.name.lastIndexOf('.')).toLowerCase();
  switch (extension) {
    case '.pdf':
      return 'PDF';
    case '.docx':
      return 'DOCX';
    case '.xlsx':
      return 'XLSX';
    case '.csv':
      return 'CSV';
    default:
      return null;
  }
}

export interface ExtractedMaterial {
  id: string;
  name: string;
  canonical_name?: string | null;
  category_candidate?: string | null;
  source_text: string;
  page_number?: number | null;
  confidence: number;
  properties: ExtractedProperty[];
}

export interface ExtractedProperty {
  id: string;
  property_name: string;
  canonical_property?: string | null;
  raw_value: string;
  numeric_value?: number | null;
  raw_unit?: string | null;
  canonical_unit?: string | null;
  normalised_value?: number | null;
  measurement_basis?: string | null;
  source_text: string;
  page_number?: number | null;
  table_identifier?: string | null;
  confidence: number;
  /** ML validation checks: grounding / unit / physical, each 'passed' | 'failed' | 'not checked'. */
  check_results?: Record<string, unknown> | null;
  model_revision?: string | null;
}

export interface EvidenceRecord {
  id: string;
  document_id: string;
  evidence_type: string;
  page_number?: number | null;
  section_heading?: string | null;
  table_identifier?: string | null;
  cell_reference?: string | null;
  source_text?: string | null;
  extraction_method?: string | null;
  extraction_confidence?: number | null;
  created_at: string;
}

export interface ExtractionResult {
  id: string;
  document_id: string;
  status: ExtractionStatus;
  review_status?: string | null;
  extractor_version: string;
  extraction_version: string;
  started_at?: string | null;
  completed_at?: string | null;
  duration_ms?: number | null;
  summary: Record<string, unknown>;
  materials: ExtractedMaterial[];
  properties: ExtractedProperty[];
  full_text: string;
  has_scanned_pages: boolean;
  warnings: string[];
  errors: string[];
  created_at: string;
}

export interface ExtractionStartResponse {
  extraction_result_id: string;
  job_id: string | null;
  status: string;
  message: string;
}

export interface JobStage {
  id: string;
  job_id: string;
  stage_name: string;
  status: 'QUEUED' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED' | 'RETRY_WAIT';
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number | null;
  attempt_number: number;
  error_classification: string | null;
  error_code: string | null;
  message: string | null;
  created_at: string;
}

export interface JobStageList {
  items: JobStage[];
  total: number;
}

export interface QualityFinding {
  id: string;
  extraction_result_id: string;
  organisation_id: string;
  document_id: string;
  finding_code: string;
  severity: 'INFO' | 'WARNING' | 'ERROR';
  description: string;
  related_evidence_ids: string[];
  related_property_ids: string[];
  blocks_downstream_use: boolean;
  created_at: string;
}

export interface QualityFindingList {
  items: QualityFinding[];
  total: number;
}

export interface ExtractionVersion {
  id: string;
  extraction_result_id: string;
  organisation_id: string;
  document_id: string;
  job_id: string | null;
  pipeline_version: string;
  extractor_versions: Record<string, unknown>;
  ocr_engine: string | null;
  ocr_engine_version: string | null;
  config_fingerprint: string | null;
  triggered_by: string | null;
  triggered_by_user_id: string | null;
  creation_timestamp: string;
  is_active: boolean;
  extraction_status: string;
  created_at: string;
}

export interface ExtractionVersionCompare {
  from_version: ExtractionVersion;
  to_version: ExtractionVersion;
  materials_added: string[];
  materials_removed: string[];
  properties_added: string[];
  properties_removed: string[];
  properties_changed: Array<{ material: string; property: string }>;
}

export interface ExtractionVersionList {
  items: ExtractionVersion[];
  total: number;
}

export interface JobRetryResponse {
  job_id: string;
  status: string;
  message: string;
}

export interface JobCancelResponse {
  job_id: string;
  status: string;
  message: string;
}

export type QualityFindingOutcome =
  | 'PASS'
  | 'PASS_WITH_WARNINGS'
  | 'NEEDS_REVIEW'
  | 'FAIL';

export interface ExtractionResult {
  id: string;
  document_id: string;
  status: ExtractionStatus;
  extractor_version: string;
  extraction_version: string;
  started_at?: string | null;
  completed_at?: string | null;
  duration_ms?: number | null;
  summary: Record<string, unknown>;
  materials: ExtractedMaterial[];
  properties: ExtractedProperty[];
  full_text: string;
  has_scanned_pages: boolean;
  warnings: string[];
  errors: string[];
  created_at: string;
}

