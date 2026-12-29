export type ApplicationScope = 'GLOBAL' | 'ORGANISATION';
export type RequirementType =
  | 'CHEMICAL_COMPOSITION'
  | 'PARTICLE_SIZE'
  | 'MOISTURE'
  | 'DENSITY'
  | 'STRENGTH'
  | 'LEACHABILITY'
  | 'CONTAMINANT_CONCENTRATION'
  | 'PHYSICAL_STABILITY'
  | 'FUNCTIONAL_PERFORMANCE'
  | 'OTHER';

export type SuitabilityOutcome =
  | 'SATISFIED'
  | 'PARTIALLY_SATISFIED'
  | 'NOT_SATISFIED'
  | 'EVIDENCE_MISSING'
  | 'REQUIRES_TECHNICAL_REVIEW';

export type ComparabilityGrade =
  | 'DIRECT'
  | 'AFTER_CONVERSION'
  | 'CONDITIONAL'
  | 'INCOMPARABLE'
  | 'UNKNOWN';

export type AssessmentStatus = 'DRAFT' | 'COMPLETED' | 'REQUIRES_REVIEW';

export interface IndustrialApplication {
  id: string;
  application_code: string;
  preferred_name: string;
  description: string | null;
  industrial_sector: string | null;
  scope: ApplicationScope;
  organisation_id: string | null;
  is_active: boolean;
  ontology_version: string;
  created_at: string;
  updated_at: string;
}

export interface IndustrialApplicationCreateInput {
  application_code: string;
  preferred_name: string;
  description?: string | null;
  industrial_sector?: string | null;
  scope?: ApplicationScope;
  organisation_id?: string | null;
  ontology_version?: string;
  is_active?: boolean;
}

export interface IndustrialApplicationUpdateInput {
  preferred_name?: string;
  description?: string | null;
  industrial_sector?: string | null;
  scope?: ApplicationScope;
  ontology_version?: string;
  is_active?: boolean;
}

export interface ApplicationRequirement {
  id: string;
  application_id: string;
  requirement_code: string;
  preferred_name: string;
  description: string | null;
  requirement_type: RequirementType;
  property_definition_id: string | null;
  standard_clause_id: string | null;
  required_value: string | null;
  required_unit: string | null;
  min_value: number | null;
  max_value: number | null;
  is_mandatory: boolean;
  test_method: string | null;
  test_standard: string | null;
  measurement_basis: string | null;
  conditions_description: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface ApplicationRequirementCreateInput {
  requirement_code: string;
  preferred_name: string;
  description?: string | null;
  requirement_type?: RequirementType;
  property_definition_id?: string | null;
  standard_clause_id?: string | null;
  required_value?: string | null;
  required_unit?: string | null;
  min_value?: number | null;
  max_value?: number | null;
  is_mandatory?: boolean;
  test_method?: string | null;
  test_standard?: string | null;
  measurement_basis?: string | null;
  conditions_description?: string | null;
  notes?: string | null;
}

export interface ApplicationRequirementUpdateInput {
  preferred_name?: string;
  description?: string | null;
  requirement_type?: RequirementType;
  property_definition_id?: string | null;
  standard_clause_id?: string | null;
  required_value?: string | null;
  required_unit?: string | null;
  min_value?: number | null;
  max_value?: number | null;
  is_mandatory?: boolean;
  test_method?: string | null;
  test_standard?: string | null;
  measurement_basis?: string | null;
  conditions_description?: string | null;
  notes?: string | null;
}

export interface ApplicationRequirementAssessment {
  id: string;
  suitability_id: string;
  requirement_id: string;
  requirement_code: string | null;
  requirement_name: string | null;
  requirement_type: string | null;
  // Structured link to the governed standard clause (standard -> edition -> clause).
  standard_clause_id: string | null;
  standard_id: string | null;
  standard_edition: string | null;
  standard_clause: string | null;
  outcome: SuitabilityOutcome;
  comparability_grade: ComparabilityGrade | null;
  observation_id: string | null;
  evidence_record_id: string | null;
  measured_value: string | null;
  measured_unit: string | null;
  conversion_factor: number | null;
  conditions_match: boolean | null;
  conditions_description: string | null;
  rationale: string | null;
  uncertainty_notes: string | null;
  further_testing_required: string | null;
  review_status: string;
  reviewed_by_user_id: string | null;
  reviewed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface MaterialApplicationSuitability {
  id: string;
  material_profile_id: string;
  application_id: string;
  organisation_id: string;
  assessment_status: AssessmentStatus;
  overall_outcome: SuitabilityOutcome | null;
  overall_score: number | null;
  summary: string | null;
  recommendation: string | null;
  further_testing_required: string | null;
  assessed_at: string;
  assessed_by_user_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface SuitabilityAssessmentRequest {
  material_profile_id: string;
  application_id: string;
}

export interface SuitabilityAssessmentResponse {
  assessment: MaterialApplicationSuitability;
  requirement_assessments: ApplicationRequirementAssessment[];
}

export interface SuitabilityAssessmentUpdateInput {
  assessment_status: AssessmentStatus;
}

export const SUITABILITY_OUTCOME_LABELS: Record<SuitabilityOutcome, string> = {
  SATISFIED: 'Satisfied',
  PARTIALLY_SATISFIED: 'Partially satisfied',
  NOT_SATISFIED: 'Not satisfied',
  EVIDENCE_MISSING: 'Evidence missing',
  REQUIRES_TECHNICAL_REVIEW: 'Requires technical review',
};

export const SUITABILITY_OUTCOME_TONES: Record<SuitabilityOutcome, 'emerald' | 'cyan' | 'amber' | 'danger' | 'neutral'> = {
  SATISFIED: 'emerald',
  PARTIALLY_SATISFIED: 'amber',
  NOT_SATISFIED: 'danger',
  EVIDENCE_MISSING: 'neutral',
  REQUIRES_TECHNICAL_REVIEW: 'cyan',
};

export const COMPARABILITY_GRADE_LABELS: Record<ComparabilityGrade, string> = {
  DIRECT: 'Direct',
  AFTER_CONVERSION: 'After conversion',
  CONDITIONAL: 'Conditional',
  INCOMPARABLE: 'Incomparable',
  UNKNOWN: 'Unknown',
};

export interface ApplicationRequirementVersion {
  id: string;
  requirement_id: string;
  version_number: number;
  snapshot_data: Record<string, unknown> | null;
  changed_by_user_id: string | null;
  change_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface ApplicationRequirementVersionListResponse {
  items: ApplicationRequirementVersion[];
  total: number;
}

export interface RequirementVersionCreateRequest {
  change_reason?: string;
}

export interface MultiApplicationComparisonRequest {
  material_profile_id: string;
  application_ids: string[];
}

export interface MultiApplicationComparisonApplicationResult {
  assessment: MaterialApplicationSuitability;
  requirement_assessments: ApplicationRequirementAssessment[];
}

export interface MultiApplicationComparisonResponse {
  material_profile_id: string;
  results: MultiApplicationComparisonApplicationResult[];
}

export type AssessmentPassFailStatus =
  | 'PASS'
  | 'FAIL'
  | 'INCOMPLETE'
  | 'REQUIRES_REVIEW'
  | 'NOT_APPLICABLE';

export function outcomeToPassFailStatus(
  outcome: SuitabilityOutcome | null,
  isMandatory: boolean
): AssessmentPassFailStatus {
  if (!outcome) return 'INCOMPLETE';
  switch (outcome) {
    case 'SATISFIED':
      return 'PASS';
    case 'PARTIALLY_SATISFIED':
      return isMandatory ? 'REQUIRES_REVIEW' : 'PASS';
    case 'NOT_SATISFIED':
      return 'FAIL';
    case 'EVIDENCE_MISSING':
      return 'INCOMPLETE';
    case 'REQUIRES_TECHNICAL_REVIEW':
      return 'REQUIRES_REVIEW';
  }
}
