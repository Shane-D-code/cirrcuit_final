export type ProfileType =
  | 'GLOBAL_REFERENCE'
  | 'ORGANISATION'
  | 'FACILITY'
  | 'BATCH'
  | 'HISTORICAL';

export type ProfileStatus = 'ACTIVE' | 'ARCHIVED' | 'SUPERSEDED';

export type ObservationStatus =
  | 'VERIFIED'
  | 'UNVERIFIED'
  | 'PENDING_REVIEW'
  | 'REJECTED'
  | 'SUPERSEDED';

export interface MaterialProfileSummary {
  id: string;
  material_concept_id: string;
  profile_type: ProfileType;
  profile_name: string;
  profile_status: ProfileStatus;
  organisation_id: string | null;
  observation_count: number | null;
}

export interface MaterialProfileRead extends MaterialProfileSummary {
  description: string | null;
  geographic_scope: string | null;
  industrial_sector: string | null;
  facility_reference: string | null;
  source_classification: string | null;
  created_at: string;
  updated_at: string;
  observation_count: number | null;
}

export interface MaterialProfileListResponse {
  items: MaterialProfileSummary[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface MaterialProfileCreateInput {
  material_concept_id: string;
  profile_type: ProfileType;
  profile_name: string;
  description?: string | null;
  geographic_scope?: string | null;
  industrial_sector?: string | null;
  facility_reference?: string | null;
  source_classification?: string | null;
  organisation_id?: string | null;
}

export interface MaterialProfileUpdateInput {
  profile_name?: string;
  description?: string | null;
  geographic_scope?: string | null;
  industrial_sector?: string | null;
  facility_reference?: string | null;
  source_classification?: string | null;
  profile_status?: ProfileStatus;
}

export interface MeasurementConditionRead {
  id: string;
  temperature_celsius: number | null;
  pressure_pa: number | null;
  moisture_basis: string | null;
  dry_wet_basis: string | null;
  sample_preparation: string | null;
  particle_size_fraction: string | null;
  test_method: string | null;
  testing_standard: string | null;
  instrument_or_laboratory: string | null;
  measurement_duration_minutes: number | null;
  environmental_conditions: string | null;
  created_at: string;
  updated_at: string;
}

export interface MeasurementConditionCreateInput {
  temperature_celsius?: number | null;
  pressure_pa?: number | null;
  moisture_basis?: string | null;
  dry_wet_basis?: string | null;
  sample_preparation?: string | null;
  particle_size_fraction?: string | null;
  test_method?: string | null;
  testing_standard?: string | null;
  instrument_or_laboratory?: string | null;
  measurement_duration_minutes?: number | null;
  environmental_conditions?: string | null;
}

export interface MaterialPropertyObservationRead {
  id: string;
  material_profile_id: string;
  material_concept_id: string;
  property_definition_id: string;
  property_name: string;
  canonical_property: string | null;
  raw_value: string;
  numeric_value: number | null;
  text_value: string | null;
  boolean_value: boolean | null;
  raw_unit: string | null;
  canonical_unit: string | null;
  normalised_value: number | null;
  measurement_basis: string | null;
  measurement_method: string | null;
  test_standard: string | null;
  sample_identifier: string | null;
  sample_date: string | null;
  measurement_date: string | null;
  observed_at: string;
  source_type: string | null;
  evidence_record_id: string | null;
  extraction_version_id: string | null;
  organisation_id: string;
  facility_reference: string | null;
  observation_status: ObservationStatus;
  confidence_score: number | null;
  measurement_condition_id: string | null;
  measurement_condition: MeasurementConditionRead | null;
  is_superseded: boolean;
  superseded_by_version_id: string | null;
  validation_outcome?: string | null;
  validation_messages?: string[];
  validation_warnings?: string[];
  dimension_compatibility?: string | null;
  source_reliability_classification?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ObservationCreateInput {
  material_profile_id: string;
  material_concept_id: string;
  property_definition_id: string;
  property_name: string;
  raw_value: string;
  canonical_property?: string | null;
  numeric_value?: number | null;
  text_value?: string | null;
  boolean_value?: boolean | null;
  raw_unit?: string | null;
  canonical_unit?: string | null;
  normalised_value?: number | null;
  measurement_basis?: string | null;
  measurement_method?: string | null;
  test_standard?: string | null;
  sample_identifier?: string | null;
  sample_date?: string | null;
  measurement_date?: string | null;
  observed_at?: string | null;
  source_type?: string | null;
  evidence_record_id?: string | null;
  extraction_version_id?: string | null;
  facility_reference?: string | null;
  observation_status?: ObservationStatus;
  confidence_score?: number | null;
  measurement_condition_id?: string | null;
}

export interface ObservationVersionRead {
  id: string;
  observation_id: string;
  version_number: number;
  raw_value: string;
  numeric_value: number | null;
  raw_unit: string | null;
  canonical_unit: string | null;
  measurement_basis: string | null;
  measurement_method: string | null;
  test_standard: string | null;
  sample_identifier: string | null;
  sample_date: string | null;
  measurement_date: string | null;
  observed_at: string;
  source_type: string | null;
  evidence_id: string | null;
  extraction_version_id: string | null;
  organisation_id: string;
  facility_reference: string | null;
  review_status: ObservationStatus;
  confidence_score: number | null;
  correction_reason: string | null;
  corrected_by_user_id: string | null;
  created_at: string;
}

export interface SupersedeObservationInput {
  correction_reason?: string;
  new_observation_data?: Partial<ObservationCreateInput>;
}

export type ComparabilityOutcome =
  | 'DIRECTLY_COMPARABLE'
  | 'COMPARABLE_AFTER_CONVERSION'
  | 'CONDITIONALLY_COMPARABLE'
  | 'NOT_COMPARABLE'
  | 'INSUFFICIENT_INFORMATION';

export interface CompareObservationsInput {
  obs_a_id: string;
  obs_b_id: string;
  allow_unit_conversion?: boolean;
  require_same_basis?: boolean;
  allow_different_conditions?: boolean;
  minimum_confidence?: number;
}

export interface ComparisonResponse {
  observation_id_a: string;
  observation_id_b: string;
  result: ComparabilityOutcome;
  reason: string;
  property_a: string;
  property_b: string;
  unit_a: string | null;
  unit_b: string | null;
  dimension_compat: string;
  conversion_factor: number | null;
  conditions_match: boolean;
  notes: string[];
}

export interface ProfileStatistics {
  property: string | null;
  properties?: string[];
  property_definition_id?: string | null;
  unit: string | null;
  units?: string[];
  measurement_basis: string | null;
  count: number;
  observation_count: number;
  excluded_count: number;
  min: number | null;
  max: number | null;
  mean: number | null;
  median: number | null;
  std_dev: number | null;
  q1: number | null;
  q3: number | null;
  iqr: number | null;
  percentiles: Record<string, number | null>;
  insufficient_statistics?: string[];
  sample_exclusion_reason: string | null;
  exclusion_reasons: string[];
  exclusion_breakdown?: Record<string, number>;
  conversion_factors?: Array<{
    from_unit: string;
    to_unit: string;
    factor: number;
  }>;
  applicable_filters: {
    organisation: string | null;
    measurement_basis: string | null;
    selected_measurement_basis?: string | null;
    property_definition_id?: string | null;
    status?: string | null;
    start_date?: string | null;
    end_date?: string | null;
    facility_reference?: string | null;
  };
  time_window:
    | string
    | {
        start: string | null;
        end: string | null;
      };
  statistical_method: string;
  statistical_method_detail?: string;
  note?: string | null;
}

export interface ProfileStatisticsParams {
  status_filter?: string;
  status?: string;
  start_date?: string;
  end_date?: string;
  organisation_id?: string;
  facility_reference?: string;
  measurement_basis?: string;
  property_definition_id?: string;
}

export interface ProfileCompleteness {
  completeness_score: number;
  max_score: number;
  profile_type: string;
  total_observations: number;
  verified_observations: number;
  verification_rate: number;
  observations_with_measurement_conditions: number;
  observations_with_evidence_linkage: number;
  observations_with_extraction_version: number;
  observations_with_provenance?: number;
  completeness_factors: Record<string, unknown>;
  dimensions: {
    chemical_composition: boolean;
    physical_properties: boolean;
    functional_properties: boolean;
    operational_characteristics: boolean;
    measurement_methods: boolean;
    provenance: boolean;
    measurement_conditions: boolean;
  };
}

export interface MaterialConcept {
  id: string;
  canonical_code: string;
  preferred_name: string;
  description: string | null;
  material_type: string | null;
  resource_classification: string | null;
  physical_form: string | null;
  canonical_unit_category: string | null;
  ontology_version: string;
  lifecycle_status: string;
  created_at: string;
  updated_at: string;
}

export interface MaterialConceptCreateInput {
  canonical_code: string;
  preferred_name: string;
  description?: string | null;
  material_type?: string | null;
  resource_classification?: string | null;
  physical_form?: string | null;
  canonical_unit_category?: string | null;
  ontology_version?: string;
  lifecycle_status?: string;
}

export interface PropertyDefinition {
  id: string;
  property_code: string;
  preferred_name: string;
  description: string | null;
  property_category: string;
  data_type: string;
  canonical_unit: string | null;
  measurement_dimension: string;
  measurement_method: string | null;
  is_quantitative: boolean;
  is_condition_dependent: boolean;
  is_identity_defining: boolean;
  applicable_material_types: string[];
  valid_measurement_units: string[] | null;
  min_value: number | null;
  max_value: number | null;
  ontology_version: string;
  created_at: string;
  updated_at: string;
}

export interface PropertyDefinitionCreateInput {
  property_code: string;
  preferred_name: string;
  description?: string | null;
  property_category?: string;
  data_type?: string;
  canonical_unit?: string | null;
  measurement_dimension?: string;
  measurement_method?: string | null;
  is_quantitative?: boolean;
  is_condition_dependent?: boolean;
  is_identity_defining?: boolean;
  applicable_material_types?: string[];
  valid_measurement_units?: string[] | null;
  min_value?: number | null;
  max_value?: number | null;
  ontology_version?: string;
}

export interface MaterialAlias {
  id: string;
  material_concept_id: string;
  alias_name: string;
  alias_type: string;
  description: string | null;
  source_reference: string | null;
  organisation_id: string | null;
  is_verified: boolean;
  verified_by_user_id: string | null;
  verified_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface MaterialAliasCreateInput {
  material_concept_id: string;
  alias_name: string;
  alias_type?: string;
  description?: string | null;
  source_reference?: string | null;
  organisation_id?: string | null;
}

export interface MaterialAliasUpdateInput {
  alias_name?: string;
  alias_type?: string;
  description?: string | null;
  source_reference?: string | null;
  is_verified?: boolean;
}

export interface MaterialAliasListResponse {
  items: MaterialAlias[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}
