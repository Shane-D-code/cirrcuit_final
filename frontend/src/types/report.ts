export type ReportStatus = 'PENDING' | 'GENERATED' | 'FAILED';

export interface AssessmentReport {
  id: string;
  material_profile_id: string;
  application_id: string;
  suitability_assessment_id: string | null;
  organisation_id: string;
  report_version: number;
  title: string;
  status: ReportStatus;
  storage_key: string | null;
  sha256_checksum: string | null;
  input_snapshot: Record<string, unknown> | null;
  generated_at: string | null;
  generated_by_user_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface AssessmentReportCreateInput {
  material_profile_id: string;
  application_id: string;
  title?: string | null;
}

export interface AssessmentReportUpdateInput {
  title?: string | null;
}

export interface AssessmentReportListResponse {
  items: AssessmentReport[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export const REPORT_STATUS_LABELS: Record<ReportStatus, string> = {
  PENDING: 'Pending',
  GENERATED: 'Generated',
  FAILED: 'Failed',
};

export const REPORT_STATUS_TONES: Record<ReportStatus, 'neutral' | 'emerald' | 'danger'> = {
  PENDING: 'neutral',
  GENERATED: 'emerald',
  FAILED: 'danger',
};

export interface AssessmentSnapshot {
  id: string;
  suitability_assessment_id: string;
  organisation_id: string;
  snapshot_name: string;
  snapshot_version: number;
  snapshot_data: Record<string, unknown> | null;
  created_by_user_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface AssessmentSnapshotCreateInput {
  suitability_assessment_id: string;
  snapshot_name: string;
}

export interface AssessmentSnapshotListResponse {
  items: AssessmentSnapshot[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}
