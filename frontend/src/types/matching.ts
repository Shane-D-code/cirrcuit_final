// Phase 4 frontend types for the explainable matching API.
// Mirrors the backend response schemas in backend/app/schemas/matching.py.
// All monetary and quantity values arrive as strings (decimal-as-string) and all
// timestamps as ISO-8601 strings.

export type MatchPerspective = "BUYER" | "SELLER";
export type MatchRunStatus = "COMPLETED" | "EXPIRED" | "INVALIDATED";
export type MatchDecisionType = "SAVED" | "DISMISSED" | "QUOTE_REQUESTED";
export type EligibilityStatus = "ELIGIBLE" | "INELIGIBLE" | "REVIEW_REQUIRED";

export interface CostAssumptionsInput {
  currency: string;
  freight_rate_per_tonne_km: string;
  handling_cost_per_tonne: string;
  tax_rate_percent: string;
  supplier_contribution_per_tonne: string;
  supplier_contribution_confirmed?: boolean;
}

export interface MatchRunCreate {
  perspective: MatchPerspective;
  demand_listing_id?: string;
  supply_listing_id?: string;
  cost_assumption_profile_id?: string;
  cost_assumptions?: CostAssumptionsInput;
  max_distance_km?: number;
  config_version?: string;
  trigger?: "MANUAL" | "REEVALUATION";
  supersedes_run_id?: string;
}

export interface MatchRunInvalidateRequest {
  reason: string;
}

export interface MatchDecisionCreate {
  decision: MatchDecisionType;
  notes?: string;
  quote_reference?: string;
}

export interface MatchDecisionRead {
  id: string;
  organisation_id: string;
  match_result_id: string;
  actor_user_id: string | null;
  decision: MatchDecisionType;
  notes: string | null;
  quote_reference: string | null;
  created_at: string;
}

export interface MatchRunRead {
  id: string;
  organisation_id: string;
  requested_by_user_id: string | null;
  demand_listing_id: string | null;
  supply_listing_id: string | null;
  perspective: MatchPerspective;
  match_version: string;
  scoring_config_id: string;
  scoring_config_version: string;
  status: MatchRunStatus;
  trigger: string;
  supersedes_run_id: string | null;
  candidates_evaluated: number;
  eligible_count: number;
  ineligible_count: number;
  review_required_count: number;
  input_fingerprint: string;
  assessment_fingerprint: string | null;
  cost_assumptions: Record<string, unknown> | null;
  filters: Record<string, unknown> | null;
  expires_at: string | null;
  invalidated_at: string | null;
  invalidation_reason: string | null;
  created_at: string;
  updated_at: string;
  results: MatchResultRead[];
}

export interface MatchResultRead {
  id: string;
  match_run_id: string;
  organisation_id: string;
  supply_listing_id: string;
  demand_listing_id: string;
  material_profile_id: string;
  material_concept_id: string;
  suitability_assessment_id: string | null;
  assessment_version: string;
  assessed_at: string | null;
  eligibility_status: EligibilityStatus;
  rank: number | null;
  ranking_score: string | null;
  ranking_components: RankingComponents | null;
  positive_reasons: string[];
  negative_reasons: string[];
  missing_information: string[];
  eligibility_checks: EligibilityCheck[];
  suitability_summary: SuitabilitySummary;
  delivered_cost: DeliveredCost | null;
  distance_estimate: DistanceEstimate | null;
  evidence_inspector: EvidenceInspectorEntry[];
  material_profile_snapshot: Record<string, unknown>;
  supply_listing_snapshot: Record<string, unknown>;
  demand_listing_snapshot: Record<string, unknown>;
  source_fingerprint: string;
  generated_at: string;
  invalidated_at: string | null;
  invalidation_reason: string | null;
  current_decision: MatchDecisionType | null;
  decisions: MatchDecisionRead[];
}

export interface RankingComponent {
  label: string;
  normalised_score: number | null;
  weight: number;
  effective_weight: number;
  weighted_points: number | null;
  explanation: string;
}

export interface RankingComponents {
  config_version: string;
  aggregation: string;
  unavailable_components: string[];
  components: Record<string, RankingComponent>;
  score: number;
}

export interface EligibilityCheck {
  code: string;
  status: string;
  passed: boolean;
  reason: string;
}

export interface SuitabilitySummary {
  engine: string;
  application_id: string | null;
  application_name: string | null;
  assessment_id: string | null;
  assessment_version: string;
  assessed_at: string | null;
  existing_assessment_status: string | null;
  existing_assessment_outcome: string | null;
  overall_outcome: string | null;
  overall_score: number | null;
  requirements: Array<{
    requirement_id: string;
    requirement_code: string | null;
    preferred_name: string | null;
    is_mandatory: boolean;
    outcome: string;
    comparability_grade: string | null;
    observation_id: string | null;
    evidence_record_id: string | null;
    measured_value: string | number | null;
    measured_unit: string | null;
    rationale: string;
    uncertainty_notes: string[] | null;
    further_testing_required: string | null;
  }>;
  demand_property_requirements: Array<{
    index: number;
    property: string | null;
    is_mandatory: boolean;
    min_value: number | null;
    max_value: number | null;
    unit: string | null;
    outcome: string;
    comparability_grade: string | null;
    rationale: string;
    measured_value: string | number | null;
    measured_unit: string | null;
    observation_id: string | null;
    evidence_record_id: string | null;
  }>;
  standards_inspection: Array<{
    requirement_id: string;
    clause_id: string;
    clause_number: string | null;
    standard_id: string | null;
    standard_code: string | null;
    edition_id: string | null;
    edition: string | null;
    edition_status: string | null;
    effective_date: string | null;
    withdrawal_date: string | null;
    status: string;
    reason: string;
  }>;
}

export interface DeliveredCostComponentStatus {
  [key: string]: "CONFIRMED" | "ESTIMATED" | "UNESTIMATED";
}

export interface DeliveredCost {
  status: string;
  confidence: string;
  currency: string;
  material_cost: string | null;
  freight: string | null;
  handling: string | null;
  taxes: string | null;
  supplier_contribution: string | null;
  delivered_cost_total: string | null;
  component_status: DeliveredCostComponentStatus;
  confirmed_components: string[];
  estimated_components: string[];
  price_basis: string;
  unit_price_per_tonne: string | null;
  total_price: string | null;
  quantity: string;
  quantity_unit: string;
  quantity_tonnes: string | null;
  distance_km: number | null;
  distance_method: string | null;
  distance_label: string | null;
  estimate_timestamp: string;
  assumption_profile_id: string | null;
  assumptions_snapshot: Record<string, unknown> | null;
  formula: string;
}

export interface DistanceEstimate {
  distance_km: number | null;
  method: string;
  is_freight_route_distance: boolean;
  road_distance_km: null;
  travel_time_minutes: null;
  label: string;
  from_facility_id: string | null;
  from_coordinates: { latitude: number; longitude: number } | null;
  to_delivery_location_id: string | null;
  to_coordinates: { latitude: number; longitude: number } | null;
}

export interface EvidenceInspectorEntry {
  source: string;
  access_status: string;
  document_id?: string | null;
  evidence_record_id?: string | null;
  observation_id?: string | null;
  requirement_id?: string | null;
  grant_id?: string | null;
  source_text?: string | null;
  page_number?: number | null;
  section_heading?: string | null;
  extraction_confidence?: number | null;
  [key: string]: unknown;
}

export interface DeliveryLocationRead {
  id: string;
  organisation_id: string;
  name: string;
  address: string | null;
  city: string | null;
  state: string | null;
  country: string | null;
  latitude: number | null;
  longitude: number | null;
  has_coordinates: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface DeliveryLocationCreate {
  name: string;
  address?: string;
  city?: string;
  state?: string;
  country?: string;
  latitude?: number;
  longitude?: number;
}

export interface CostAssumptionProfileRead {
  id: string;
  organisation_id: string;
  name: string;
  currency: string;
  freight_rate_per_tonne_km: string;
  handling_cost_per_tonne: string;
  tax_rate_percent: string;
  supplier_contribution_per_tonne: string;
  notes: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ScoringConfigRead {
  id: string;
  config_version: string;
  description: string;
  weights: Record<string, number>;
  assumptions: Record<string, unknown>;
  is_active: boolean;
  created_by_user_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface NearbySupplyItem {
  supply_listing: Record<string, unknown>;
  distance_km: number;
  distance_estimate: DistanceEstimate;
}

export interface ReEvaluationCheckItem {
  run_id: string;
  stored_fingerprint: string;
  current_fingerprint: string;
  reasons: string[];
  is_stale: boolean;
}
