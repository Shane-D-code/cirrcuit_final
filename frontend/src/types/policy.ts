export type PolicyDocumentType =
  | 'ACT'
  | 'RULE'
  | 'GAZETTE_NOTIFICATION'
  | 'AMENDMENT'
  | 'GOVERNMENT_ORDER'
  | 'DIRECTION'
  | 'CIRCULAR'
  | 'REGULATORY_GUIDELINE'
  | 'TECHNICAL_STANDARD'
  | 'DRAFT_NOTIFICATION'
  | 'CONSENT_PERMIT_REQUIREMENT'
  | 'OFFICIAL_ADMINISTRATIVE_PUBLICATION';

export type VerificationStatus = 'unverified' | 'verified';

export type ReviewStatus =
  | 'pending'
  | 'completed'
  | 'review_required'
  | 'approved'
  | 'rejected'
  | 'superseded'
  | 'withdrawn';

export type ClauseType =
  | 'OBLIGATION'
  | 'PROHIBITION'
  | 'PERMISSION'
  | 'EXCEPTION'
  | 'EXEMPTION'
  | 'DEFINITION'
  | 'CONDITION';

export type ReviewDecision = 'approved' | 'rejected' | 'review_required';

export interface RegulatoryAuthority {
  id: string;
  name: string;
  jurisdiction: string | null;
  authority_type: string | null;
  source_tier: string | null;
  verification_status: VerificationStatus;
  contact_metadata: Record<string, unknown>;
  organisation_id: string | null;
  is_global_reference: boolean;
  created_at: string;
  updated_at: string;
}

export interface RegulatoryAuthorityCreateInput {
  name: string;
  jurisdiction?: string | null;
  authority_type?: string | null;
  source_tier?: string | null;
  verification_status?: VerificationStatus;
  contact_metadata?: Record<string, unknown>;
  organisation_id?: string | null;
}

export interface RegulatoryAuthorityUpdateInput {
  name?: string;
  jurisdiction?: string | null;
  authority_type?: string | null;
  source_tier?: string | null;
  verification_status?: VerificationStatus;
  contact_metadata?: Record<string, unknown> | null;
  organisation_id?: string | null;
}

export interface RegulatorySource {
  id: string;
  authority_id: string;
  name: string;
  url: string;
  access_terms: string | null;
  rate_limit_guidance: string | null;
  reliability_score: number | null;
  last_monitored_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface RegulatorySourceCreateInput {
  authority_id: string;
  name: string;
  url: string;
  access_terms?: string | null;
  rate_limit_guidance?: string | null;
  reliability_score?: number | null;
}

export interface RegulatorySourceUpdateInput {
  name?: string;
  url?: string;
  access_terms?: string | null;
  rate_limit_guidance?: string | null;
  reliability_score?: number | null;
}

export interface PolicyDocument {
  id: string;
  document_id: string;
  title: string;
  issuing_authority_id: string | null;
  document_type: PolicyDocumentType;
  jurisdiction: string | null;
  publication_date: string | null;
  effective_date: string | null;
  source_url: string | null;
  sha256_checksum: string | null;
  storage_key: string | null;
  verification_status: VerificationStatus;
  review_status: ReviewStatus;
  supersedes_document_id: string | null;
  organisation_id: string | null;
  is_global_reference: boolean;
  created_at: string;
  updated_at: string;
}

export interface PolicyDocumentCreateInput {
  document_id: string;
  title: string;
  issuing_authority_id?: string | null;
  document_type: PolicyDocumentType;
  jurisdiction?: string | null;
  publication_date?: string | null;
  effective_date?: string | null;
  source_url?: string | null;
  sha256_checksum?: string | null;
  storage_key?: string | null;
  verification_status?: VerificationStatus;
  review_status?: ReviewStatus;
  supersedes_document_id?: string | null;
  organisation_id?: string | null;
}

export interface PolicyDocumentUpdateInput {
  title?: string;
  issuing_authority_id?: string | null;
  document_type?: PolicyDocumentType;
  jurisdiction?: string | null;
  publication_date?: string | null;
  effective_date?: string | null;
  source_url?: string | null;
  sha256_checksum?: string | null;
  storage_key?: string | null;
  verification_status?: VerificationStatus;
  review_status?: ReviewStatus;
  supersedes_document_id?: string | null;
}

export interface PolicyDocumentVersion {
  id: string;
  document_id: string;
  version_number: number;
  snapshot_data: Record<string, unknown>;
  effective_period_start: string | null;
  effective_period_end: string | null;
  change_summary: string | null;
  created_at: string;
}

export interface PolicyDocumentVersionInput {
  snapshot_data?: Record<string, unknown>;
  version_number?: number;
  effective_period_start?: string | null;
  effective_period_end?: string | null;
  change_summary?: string | null;
}

export interface PolicyAmendment {
  id: string;
  amends_document_id: string;
  amended_document_id: string;
  amendment_type: string;
  changed_clauses_summary: string | null;
  legal_significance: string | null;
  reviewer_user_id: string | null;
  created_at: string;
}

export interface PolicyAmendmentInput {
  amended_document_id: string;
  amendment_type: string;
  changed_clauses_summary?: string | null;
  legal_significance?: string | null;
}

export interface PolicyClause {
  id: string;
  document_id: string;
  document_version_id: string | null;
  clause_reference: string;
  clause_title: string | null;
  clause_type: ClauseType;
  clause_text: string;
  page_number: number | null;
  section_heading: string | null;
  bounding_box: Record<string, unknown> | null;
  extraction_confidence: number | null;
  verification_status: VerificationStatus;
  review_status: ReviewStatus;
  supersedes_clause_id: string | null;
  organisation_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface PolicyClauseCreateInput {
  document_id: string;
  document_version_id?: string | null;
  clause_reference: string;
  clause_title?: string | null;
  clause_type: ClauseType;
  clause_text: string;
  page_number?: number | null;
  section_heading?: string | null;
  bounding_box?: Record<string, unknown> | null;
  extraction_confidence?: number | null;
  verification_status?: VerificationStatus;
  review_status?: ReviewStatus;
  supersedes_clause_id?: string | null;
  organisation_id?: string | null;
}

export interface PolicyClauseUpdateInput {
  clause_title?: string | null;
  clause_type?: ClauseType;
  clause_text?: string;
  page_number?: number | null;
  section_heading?: string | null;
  bounding_box?: Record<string, unknown> | null;
  extraction_confidence?: number | null;
  verification_status?: VerificationStatus;
  review_status?: ReviewStatus;
  supersedes_clause_id?: string | null;
}

export interface PolicyExtraction {
  id: string;
  document_id: string;
  extraction_result_id: string | null;
  extraction_version_id: string | null;
  extractor_version: string;
  extraction_version: string;
  review_status: ReviewStatus;
  candidate_data: Record<string, unknown>;
  confidence_score: number | null;
  provenance: Record<string, unknown>;
  reviewer_user_id: string | null;
  review_decision_at: string | null;
  correction_reason: string | null;
  corrected_data: Record<string, unknown> | null;
  organisation_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface PolicyExtractionCreateInput {
  document_id: string;
  extraction_result_id?: string | null;
  extraction_version_id?: string | null;
  extractor_version: string;
  extraction_version: string;
  review_status?: ReviewStatus;
  candidate_data?: Record<string, unknown>;
  confidence_score?: number | null;
  provenance?: Record<string, unknown>;
  organisation_id?: string | null;
}

export interface PolicyExtractionUpdateInput {
  candidate_data?: Record<string, unknown>;
  confidence_score?: number | null;
  provenance?: Record<string, unknown> | null;
  review_status?: ReviewStatus;
}

export type PolicyExtractionRead = PolicyExtraction;

export interface ExtractionReview {
  id: string;
  extraction_id: string;
  reviewer_user_id: string;
  decision: ReviewDecision;
  decision_reason: string | null;
  original_data_snapshot: Record<string, unknown>;
  corrected_data: Record<string, unknown> | null;
  created_at: string;
}

export interface ExtractionReviewCreateInput {
  decision: ReviewDecision;
  decision_reason?: string | null;
  corrected_data?: Record<string, unknown> | null;
}

export interface PolicyListParams {
  search?: string | null;
  document_type?: PolicyDocumentType | null;
  jurisdiction?: string | null;
  verification_status?: string | null;
  review_status?: string | null;
  issuing_authority_id?: string | null;
  effective_from?: string | null;
  effective_to?: string | null;
  limit?: number;
  offset?: number;
}

// ─────────────────────────────────────────────────────────────────────────────
// Milestone 8B: Policy Obligations
// ─────────────────────────────────────────────────────────────────────────────

export type ObligationCategory =
  | 'STORAGE'
  | 'DISPOSAL'
  | 'TRANSPORT'
  | 'REPORTING'
  | 'PERMIT'
  | 'MONITORING'
  | 'RECORD_KEEPING'
  | 'TRAINING'
  | 'OTHER';

export type SeverityClassification = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';

export type ObligationVerificationState = 'unverified' | 'verified';

export type ObligationApprovalState =
  | 'DRAFT'
  | 'EXTRACTION_PENDING'
  | 'UNDER_REVIEW'
  | 'APPROVED'
  | 'ACTIVE'
  | 'SUPERSEDED'
  | 'WITHDRAWN'
  | 'EXPIRED'
  | 'REJECTED';

export interface PolicyObligation {
  id: string;
  obligation_id: string;
  title: string;
  description: string | null;
  obligation_category: ObligationCategory;
  source_clause_id: string | null;
  source_document_id: string | null;
  source_document_version_id: string | null;
  source_authority_id: string | null;
  responsible_entity_type_id: string | null;
  applicable_organisation_type: string | null;
  applicable_facility_type: string | null;
  industrial_activity_id: string | null;
  material_category_id: string | null;
  intended_application: string | null;
  geographic_jurisdiction_id: string | null;
  required_evidence_type_ids: string[];
  effective_date: string | null;
  expiry_date: string | null;
  supersedes_obligation_id: string | null;
  severity_classification: SeverityClassification;
  verification_state: ObligationVerificationState;
  approval_state: ObligationApprovalState;
  version: number;
  organisation_id: string | null;
  is_global_reference: boolean;
  is_active: boolean;
  is_approved: boolean;
  created_at: string;
  updated_at: string;
}

export interface PolicyObligationCreateInput {
  obligation_id: string;
  title: string;
  description?: string | null;
  obligation_category: ObligationCategory;
  source_clause_id?: string | null;
  source_document_id?: string | null;
  source_document_version_id?: string | null;
  source_authority_id?: string | null;
  responsible_entity_type_id?: string | null;
  applicable_organisation_type?: string | null;
  applicable_facility_type?: string | null;
  industrial_activity_id?: string | null;
  material_category_id?: string | null;
  intended_application?: string | null;
  geographic_jurisdiction_id?: string | null;
  required_evidence_type_ids?: string[];
  effective_date?: string | null;
  expiry_date?: string | null;
  supersedes_obligation_id?: string | null;
  severity_classification?: SeverityClassification;
  verification_state?: ObligationVerificationState;
  approval_state?: ObligationApprovalState;
  version?: number;
  organisation_id?: string | null;
}

export interface PolicyObligationUpdateInput {
  title?: string;
  description?: string | null;
  obligation_category?: ObligationCategory;
  source_clause_id?: string | null;
  source_document_id?: string | null;
  source_document_version_id?: string | null;
  source_authority_id?: string | null;
  responsible_entity_type_id?: string | null;
  applicable_organisation_type?: string | null;
  applicable_facility_type?: string | null;
  industrial_activity_id?: string | null;
  material_category_id?: string | null;
  intended_application?: string | null;
  geographic_jurisdiction_id?: string | null;
  required_evidence_type_ids?: string[];
  effective_date?: string | null;
  expiry_date?: string | null;
  supersedes_obligation_id?: string | null;
  severity_classification?: SeverityClassification;
  verification_state?: ObligationVerificationState;
  approval_state?: ObligationApprovalState;
  version?: number;
}

export interface ObligationTransitionRequest {
  new_state: ObligationApprovalState;
  reason?: string | null;
}

export interface ObligationReviewRequest {
  decision: ReviewDecision;
  decision_reason?: string | null;
  new_state?: ObligationApprovalState | null;
  corrected_data?: Record<string, unknown> | null;
}

export interface ObligationReview {
  id: string;
  obligation_id: string;
  reviewer_user_id: string;
  decision: ReviewDecision;
  decision_reason: string | null;
  previous_state: string | null;
  new_state: string | null;
  original_data_snapshot: Record<string, unknown>;
  corrected_data: Record<string, unknown> | null;
  created_at: string;
}

// ─────────────────────────────────────────────────────────────────────────────
// Milestone 8B: Applicability Rules
// ─────────────────────────────────────────────────────────────────────────────

export type RuleLogic = 'AND' | 'OR';
export type GroupLogic = 'AND' | 'OR';

export type ApplicabilityConditionType =
  | 'organisation_type'
  | 'organisation_verification'
  | 'facility_type'
  | 'facility_location'
  | 'industrial_activity'
  | 'material_category'
  | 'intended_application'
  | 'quantity_threshold'
  | 'regulatory_jurisdiction'
  | 'permit_status'
  | 'effective_date'
  | 'exemption';

export type ApplicabilityOperator =
  | 'equals'
  | 'not_equals'
  | 'in'
  | 'not_in'
  | 'greater_than'
  | 'greater_than_or_equal'
  | 'less_than'
  | 'less_than_or_equal'
  | 'contains'
  | 'not_contains'
  | 'is_null'
  | 'is_not_null';

export interface ApplicabilityCondition {
  id: string;
  rule_id: string;
  condition_group: number;
  group_logic: GroupLogic;
  condition_type: ApplicabilityConditionType;
  operator: ApplicabilityOperator;
  value: unknown[];
  negation: boolean;
  is_required: boolean;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

export interface ApplicabilityConditionCreateInput {
  condition_group?: number;
  group_logic?: GroupLogic;
  condition_type: ApplicabilityConditionType;
  operator: ApplicabilityOperator;
  value?: unknown[];
  negation?: boolean;
  is_required?: boolean;
  sort_order?: number;
}

export interface ApplicabilityRule {
  id: string;
  rule_id: string;
  title: string;
  description: string | null;
  obligation_id: string | null;
  source_clause_ids: string[];
  version: number;
  rule_logic: RuleLogic;
  effective_from: string | null;
  effective_to: string | null;
  is_active: boolean;
  review_status: ReviewStatus;
  approval_state: ObligationApprovalState;
  test_cases: Record<string, unknown>[];
  organisation_id: string | null;
  is_global_reference: boolean;
  conditions: ApplicabilityCondition[];
  created_at: string;
  updated_at: string;
}

export interface ApplicabilityRuleCreateInput {
  rule_id: string;
  title: string;
  description?: string | null;
  obligation_id?: string | null;
  source_clause_ids?: string[];
  rule_logic?: RuleLogic;
  effective_from?: string | null;
  effective_to?: string | null;
  is_active?: boolean;
  review_status?: ReviewStatus;
  approval_state?: ObligationApprovalState;
  test_cases?: Record<string, unknown>[];
  organisation_id?: string | null;
}

export interface ApplicabilityRuleUpdateInput {
  title?: string;
  description?: string | null;
  obligation_id?: string | null;
  source_clause_ids?: string[];
  rule_logic?: RuleLogic;
  effective_from?: string | null;
  effective_to?: string | null;
  is_active?: boolean;
  review_status?: ReviewStatus;
  approval_state?: ObligationApprovalState;
  test_cases?: Record<string, unknown>[];
}

export interface RuleReviewRequest {
  decision: ReviewDecision;
  decision_reason?: string | null;
  new_state?: ObligationApprovalState | null;
  corrected_data?: Record<string, unknown> | null;
}

export interface RuleReview {
  id: string;
  rule_id: string;
  reviewer_user_id: string;
  decision: ReviewDecision;
  decision_reason: string | null;
  previous_state: string | null;
  new_state: string | null;
  original_data_snapshot: Record<string, unknown>;
  corrected_data: Record<string, unknown> | null;
  created_at: string;
}

export interface ApplicabilityEvaluationContext {
  organisation_id: string;
  organisation_type?: string | null;
  organisation_verification_status?: string | null;
  facility_id?: string | null;
  facility_type?: string | null;
  facility_location_state?: string | null;
  facility_location_country?: string | null;
  industrial_activity?: string | null;
  material_category?: string | null;
  intended_application?: string | null;
  quantity?: number | null;
  regulatory_jurisdiction?: string | null;
  permit_statuses?: Record<string, unknown>[];
  effective_date?: string | null;
}

export interface ApplicabilityEvaluationResult {
  obligation_id: string;
  obligation_title: string | null;
  result: 'APPLICABLE' | 'NOT_APPLICABLE' | 'INDETERMINATE';
  explanation: string | null;
  rule_id: string | null;
  rule_version: number | null;
  conditions_evaluated: Record<string, unknown>[];
}

export interface ApplicabilityEvaluationResponse {
  results: ApplicabilityEvaluationResult[];
}

// ─────────────────────────────────────────────────────────────────────────────
// Milestone 8B: Compliance Profiles
// ─────────────────────────────────────────────────────────────────────────────

export interface OrganisationComplianceProfile {
  id: string;
  profile_id: string;
  name: string;
  description: string | null;
  geographic_jurisdiction_id: string | null;
  industrial_activity_ids: string[];
  material_category_ids: string[];
  intended_application_ids: string[];
  applicable_obligation_ids: string[];
  organisation_id: string;
  created_at: string;
  updated_at: string;
}

export interface OrganisationComplianceProfileCreateInput {
  profile_id: string;
  name: string;
  description?: string | null;
  geographic_jurisdiction_id?: string | null;
  industrial_activity_ids?: string[];
  material_category_ids?: string[];
  intended_application_ids?: string[];
  applicable_obligation_ids?: string[];
}

export interface OrganisationComplianceProfileUpdateInput {
  name?: string;
  description?: string | null;
  geographic_jurisdiction_id?: string | null;
  industrial_activity_ids?: string[];
  material_category_ids?: string[];
  intended_application_ids?: string[];
  applicable_obligation_ids?: string[];
}

export interface FacilityComplianceProfile {
  id: string;
  profile_id: string;
  name: string;
  description: string | null;
  facility_id: string;
  geographic_jurisdiction_id: string | null;
  industrial_activity_ids: string[];
  material_category_ids: string[];
  intended_application_ids: string[];
  applicable_obligation_ids: string[];
  permits: Record<string, unknown>[];
  capacity_quantity_attributes: Record<string, unknown>;
  organisation_id: string;
  created_at: string;
  updated_at: string;
}

export interface FacilityComplianceProfileCreateInput {
  profile_id: string;
  name: string;
  facility_id: string;
  description?: string | null;
  geographic_jurisdiction_id?: string | null;
  industrial_activity_ids?: string[];
  material_category_ids?: string[];
  intended_application_ids?: string[];
  applicable_obligation_ids?: string[];
  permits?: Record<string, unknown>[];
  capacity_quantity_attributes?: Record<string, unknown>;
}

export interface FacilityComplianceProfileUpdateInput {
  name?: string;
  description?: string | null;
  geographic_jurisdiction_id?: string | null;
  industrial_activity_ids?: string[];
  material_category_ids?: string[];
  intended_application_ids?: string[];
  applicable_obligation_ids?: string[];
  permits?: Record<string, unknown>[];
  capacity_quantity_attributes?: Record<string, unknown>;
}

// ─────────────────────────────────────────────────────────────────────────────
// Milestone 8B: Compliance Assessments
// ─────────────────────────────────────────────────────────────────────────────

export type ComplianceAssessmentStatus =
  | 'NOT_ASSESSED'
  | 'EVIDENCE_REQUIRED'
  | 'UNDER_REVIEW'
  | 'REQUIREMENTS_SATISFIED'
  | 'REQUIREMENTS_NOT_SATISFIED'
  | 'INDETERMINATE'
  | 'EXPIRED'
  | 'SUPERSEDED';

export interface ComplianceAssessment {
  id: string;
  assessment_id: string;
  facility_id: string | null;
  material_category_id: string | null;
  intended_application: string | null;
  geographic_jurisdiction_id: string | null;
  assessment_engine_version: string;
  status: ComplianceAssessmentStatus;
  applicable_obligation_ids: string[];
  non_applicable_obligation_ids: string[];
  non_applicable_explanations: Record<string, string>;
  missing_evidence_ids: string[];
  failed_requirement_ids: string[];
  evidence_reference_ids: string[];
  source_version_ids: string[];
  clause_version_ids: string[];
  obligation_version_ids: string[];
  rule_version_ids: string[];
  decision_explanation: string | null;
  assessed_at: string | null;
  assessed_by_user_id: string | null;
  organisation_id: string;
  is_terminal: boolean;
  created_at: string;
  updated_at: string;
}

export interface ComplianceAssessmentCreateInput {
  assessment_id: string;
  facility_id?: string | null;
  material_category_id?: string | null;
  intended_application?: string | null;
  geographic_jurisdiction_id?: string | null;
  status?: ComplianceAssessmentStatus;
  decision_explanation?: string | null;
}

export interface ComplianceAssessmentUpdateInput {
  status?: ComplianceAssessmentStatus;
  decision_explanation?: string | null;
  assessed_at?: string | null;
}

export type ComplianceFindingStatus =
  | 'NOT_ASSESSED'
  | 'EVIDENCE_REQUIRED'
  | 'UNDER_REVIEW'
  | 'REQUIREMENTS_SATISFIED'
  | 'REQUIREMENTS_NOT_SATISFIED'
  | 'INDETERMINATE';

export type ApplicabilityResult = 'APPLICABLE' | 'NOT_APPLICABLE' | 'INDETERMINATE';

export interface ComplianceFinding {
  id: string;
  assessment_id: string;
  obligation_id: string;
  obligation_version_id: string | null;
  clause_id: string | null;
  clause_version_id: string | null;
  source_document_id: string | null;
  source_document_version_id: string | null;
  applicability_result: ApplicabilityResult;
  applicability_explanation: string | null;
  required_evidence_type_ids: string[];
  submitted_evidence_ids: string[];
  verification_state: string;
  status: ComplianceFindingStatus;
  failure_reason: string | null;
  reviewer_comment: string | null;
  created_at: string;
  updated_at: string;
}

export type EvidenceVerificationState =
  | 'uploaded'
  | 'reviewed'
  | 'verified'
  | 'expired'
  | 'rejected';

export interface ComplianceEvidence {
  id: string;
  finding_id: string;
  evidence_record_id: string | null;
  verification_state: EvidenceVerificationState;
  expiry_date: string | null;
  rejection_reason: string | null;
  verified_by_user_id: string | null;
  verified_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ComplianceEvidenceCreateInput {
  evidence_record_id?: string | null;
  verification_state?: EvidenceVerificationState;
  expiry_date?: string | null;
  rejection_reason?: string | null;
}

export interface ComplianceEvidenceUpdateInput {
  verification_state?: EvidenceVerificationState;
  expiry_date?: string | null;
  rejection_reason?: string | null;
}

export interface ComplianceReview {
  id: string;
  assessment_id: string;
  reviewer_user_id: string;
  decision: ReviewDecision;
  decision_reason: string | null;
  previous_state: string | null;
  new_state: string | null;
  created_at: string;
}

export interface ComplianceReviewRequest {
  decision: ReviewDecision;
  decision_reason?: string | null;
  new_state?: ComplianceAssessmentStatus | null;
}

// ─────────────────────────────────────────────────────────────────────────────
// Milestone 8D: Regulatory Change Intelligence
// ─────────────────────────────────────────────────────────────────────────────

export type ChangeType =
  | 'new_document'
  | 'amendment'
  | 'supersession'
  | 'repeal'
  | 'changed_clause'
  | 'changed_threshold'
  | 'changed_effective_date'
  | 'changed_exemption'
  | 'changed_reference';

export type ImpactClassification =
  | 'CONFIRMED_IMPACT'
  | 'POTENTIAL_IMPACT'
  | 'REQUIRES_REVIEW'
  | 'NO_IDENTIFIED_IMPACT';

export interface PolicyChangeEvent {
  id: string;
  change_type: ChangeType;
  title: string;
  description: string | null;
  source_document_id: string | null;
  source_document_version_id: string | null;
  previous_document_version_id: string | null;
  affected_obligation_ids: string[];
  affected_rule_ids: string[];
  affected_profile_ids: string[];
  affected_organisation_ids: string[];
  affected_facility_ids: string[];
  affected_material_ids: string[];
  impact_classification: ImpactClassification;
  reassessment_required: boolean;
  reassessment_scheduled_at: string | null;
  review_status: string;
  reviewer_user_id: string | null;
  reviewer_decision: string | null;
  reviewer_notes: string | null;
  ai_suggested: boolean;
  organisation_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface PolicyChangeEventCreateInput {
  change_type: ChangeType;
  title: string;
  description?: string | null;
  source_document_id?: string | null;
  source_document_version_id?: string | null;
  previous_document_version_id?: string | null;
  affected_obligation_ids?: string[];
  affected_rule_ids?: string[];
  affected_profile_ids?: string[];
  affected_organisation_ids?: string[];
  affected_facility_ids?: string[];
  affected_material_ids?: string[];
  impact_classification?: ImpactClassification;
  reassessment_required?: boolean;
  ai_suggested?: boolean;
}

export interface ChangeEventReviewRequest {
  decision: ReviewDecision;
  decision_reason?: string | null;
  reviewer_notes?: string | null;
}

export interface ImpactClassificationRequest {
  change_type: ChangeType;
  affected_obligation_count?: number;
  affected_rule_count?: number;
  affected_profile_count?: number;
  affected_organisation_count?: number;
  ai_suggested?: boolean;
}

export interface ImpactClassificationResponse {
  classification: ImpactClassification;
  explanation: string;
}

export interface ReassessmentTriggerRequest {
  event_id: string;
}

export interface ReassessmentTriggerResponse {
  event_id: string;
  should_reassess: boolean;
  triggers: string[];
  impact_classification: ImpactClassification;
  review_status: string;
}
