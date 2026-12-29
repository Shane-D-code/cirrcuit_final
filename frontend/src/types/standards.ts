export type GovernanceState =
  | 'DRAFT'
  | 'UNDER_REVIEW'
  | 'VERIFIED'
  | 'PUBLISHED'
  | 'SUPERSEDED'
  | 'WITHDRAWN';

export type VerificationStatus = 'unverified' | 'verified';

export interface Standard {
  id: string;
  standard_id: string;
  title: string;
  publisher: string | null;
  jurisdiction: string | null;
  industry: string | null;
  material_category: string | null;
  application_category: string | null;
  source_reference: string | null;
  verification_status: VerificationStatus;
  status: GovernanceState;
  is_global_reference: boolean;
  organisation_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface StandardCreateInput {
  standard_id: string;
  title: string;
  publisher?: string | null;
  jurisdiction?: string | null;
  industry?: string | null;
  material_category?: string | null;
  application_category?: string | null;
  source_reference?: string | null;
  verification_status?: VerificationStatus;
  status?: GovernanceState;
  is_global_reference?: boolean;
  organisation_id?: string | null;
}

export interface StandardUpdateInput {
  title?: string | null;
  publisher?: string | null;
  jurisdiction?: string | null;
  industry?: string | null;
  material_category?: string | null;
  application_category?: string | null;
  source_reference?: string | null;
  verification_status?: VerificationStatus;
  status?: GovernanceState;
  is_global_reference?: boolean;
  organisation_id?: string | null;
}

export interface StandardEdition {
  id: string;
  standard_id: string;
  edition: string;
  publication_date: string | null;
  effective_date: string | null;
  withdrawal_date: string | null;
  status: GovernanceState;
  supersedes_edition_id: string | null;
  source_reference: string | null;
  created_at: string;
  updated_at: string;
}

export interface StandardEditionCreateInput {
  edition: string;
  publication_date?: string | null;
  effective_date?: string | null;
  withdrawal_date?: string | null;
  status?: GovernanceState;
  supersedes_edition_id?: string | null;
  source_reference?: string | null;
}

export interface StandardEditionUpdateInput {
  edition?: string | null;
  publication_date?: string | null;
  effective_date?: string | null;
  withdrawal_date?: string | null;
  status?: GovernanceState;
  supersedes_edition_id?: string | null;
  source_reference?: string | null;
}

export interface StandardClause {
  id: string;
  edition_id: string;
  clause_number: string;
  subclause_number: string | null;
  clause_title: string | null;
  requirement_id: string | null;
  requirement_description: string | null;
  applicable_material: string | null;
  applicable_application: string | null;
  required_property_id: string | null;
  unit: string | null;
  min_value: number | null;
  max_value: number | null;
  test_method: string | null;
  test_conditions: string | null;
  applicability: string | null;
  source_reference: string | null;
  verification_status: VerificationStatus;
  created_at: string;
  updated_at: string;
}

export interface StandardClauseCreateInput {
  clause_number: string;
  subclause_number?: string | null;
  clause_title?: string | null;
  requirement_id?: string | null;
  requirement_description?: string | null;
  applicable_material?: string | null;
  applicable_application?: string | null;
  required_property_id?: string | null;
  unit?: string | null;
  min_value?: number | null;
  max_value?: number | null;
  test_method?: string | null;
  test_conditions?: string | null;
  applicability?: string | null;
  source_reference?: string | null;
  verification_status?: VerificationStatus;
}

export interface StandardClauseUpdateInput {
  clause_number?: string | null;
  subclause_number?: string | null;
  clause_title?: string | null;
  requirement_id?: string | null;
  requirement_description?: string | null;
  applicable_material?: string | null;
  applicable_application?: string | null;
  required_property_id?: string | null;
  unit?: string | null;
  min_value?: number | null;
  max_value?: number | null;
  test_method?: string | null;
  test_conditions?: string | null;
  applicability?: string | null;
  source_reference?: string | null;
  verification_status?: VerificationStatus;
}

export interface StandardReviewAction {
  status: GovernanceState;
  review_notes?: string | null;
}

export interface StandardsListParams {
  search?: string | null;
  status?: string | null;
  verification_status?: string | null;
  industry?: string | null;
  material_category?: string | null;
  application_category?: string | null;
  limit?: number;
  offset?: number;
}

export const GOVERNANCE_STATES: GovernanceState[] = [
  'DRAFT',
  'UNDER_REVIEW',
  'VERIFIED',
  'PUBLISHED',
  'SUPERSEDED',
  'WITHDRAWN',
];

export const VERIFICATION_STATUSES: VerificationStatus[] = [
  'unverified',
  'verified',
];

export const GOVERNANCE_STATE_LABELS: Record<GovernanceState, string> = {
  DRAFT: 'Draft',
  UNDER_REVIEW: 'Under review',
  VERIFIED: 'Verified',
  PUBLISHED: 'Published',
  SUPERSEDED: 'Superseded',
  WITHDRAWN: 'Withdrawn',
};

export const GOVERNANCE_STATE_TONES: Record<
  GovernanceState,
  'neutral' | 'cyan' | 'emerald' | 'amber' | 'danger'
> = {
  DRAFT: 'neutral',
  UNDER_REVIEW: 'cyan',
  VERIFIED: 'emerald',
  PUBLISHED: 'emerald',
  SUPERSEDED: 'neutral',
  WITHDRAWN: 'danger',
};
