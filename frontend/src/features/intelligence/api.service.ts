import { apiClient } from '@/services/api';

// ---------------------------------------------------------------------------
// Material Quality Intelligence (9B)
// ---------------------------------------------------------------------------

export interface QualityProfile {
  material_id: string;
  verified_properties: Array<{
    property_name: string;
    value: number | null;
    unit: string | null;
    observation_count: number;
    mean: number | null;
    std_dev: number | null;
    min: number | null;
    max: number | null;
  }>;
  predicted_properties: Array<{
    property_name: string;
    predicted_value: number | null;
    unit: string | null;
    confidence: number | null;
    data_sufficient: boolean;
  }>;
  supplier_reported: Array<{
    property_name: string;
    value: number | null;
    unit: string | null;
    source: string | null;
  }>;
  overall_quality_score: number | null;
  data_sufficient: boolean;
}

export interface QualityHistoryEntry {
  observed_at: string;
  property_name: string;
  value: number | null;
  unit: string | null;
  validation_outcome: string | null;
}

export interface QualityConsistency {
  property_name: string;
  observation_count: number;
  mean: number | null;
  std_dev: number | null;
  coefficient_of_variation: number | null;
  min: number | null;
  max: number | null;
  consistent: boolean;
}

export interface Anomaly {
  anomaly_id: string;
  material_profile_id: string;
  material_concept_id: string | null;
  observation_id: string | null;
  property_name: string;
  observed_value: number | null;
  unit: string | null;
  expected_min: number | null;
  expected_max: number | null;
  severity: 'low' | 'medium' | 'high' | 'critical';
  detection_method: string;
  anomaly_score: number | null;
  explanation: string | null;
  review_status: string;
  review_notes: string | null;
  detection_timestamp: string | null;
  model_version: string | null;
  created_at: string;
}

export interface AnomalyReviewInput {
  review_status: 'CONFIRMED' | 'DISMISSED' | 'NEEDS_LAB_TEST';
  review_notes?: string | null;
}

export interface PropertyPrediction {
  prediction_id: string;
  target_property: string;
  predicted_value: number | null;
  unit: string | null;
  confidence: number | null;
  uncertainty: number | null;
  status: string;
  prediction_timestamp: string | null;
  model_version: string | null;
}

export interface PredictionReviewInput {
  review_status: 'APPROVED' | 'REJECTED' | 'NEEDS_LAB_TEST';
  reviewer_notes?: string | null;
}

export const qualityService = {
  async getQualityProfile(materialId: string): Promise<QualityProfile> {
    const response = await apiClient.get<QualityProfile>(
      `/materials/${materialId}/quality-profile`,
    );
    return response.data;
  },

  async getQualityHistory(materialId: string): Promise<QualityHistoryEntry[]> {
    const response = await apiClient.get<QualityHistoryEntry[]>(
      `/materials/${materialId}/quality-history`,
    );
    return response.data;
  },

  async getQualityConsistency(materialId: string): Promise<QualityConsistency[]> {
    const response = await apiClient.get<QualityConsistency[]>(
      `/materials/${materialId}/quality-consistency`,
    );
    return response.data;
  },

  async detectAnomalies(materialId: string, propertyName: string, persist = false): Promise<unknown> {
    const response = await apiClient.post<unknown>(
      `/materials/${materialId}/detect-anomalies`,
      {},
      { params: { property_name: propertyName, persist } },
    );
    return response.data;
  },

  async listAnomalies(
    materialId: string,
    params?: { severity?: string; review_status?: string; limit?: number; offset?: number },
  ): Promise<Anomaly[]> {
    const response = await apiClient.get<Anomaly[]>(
      `/materials/${materialId}/anomalies`,
      { params },
    );
    return response.data;
  },

  async reviewAnomaly(anomalyId: string, input: AnomalyReviewInput): Promise<Pick<Anomaly, 'anomaly_id' | 'review_status' | 'review_notes'>> {
    const response = await apiClient.post<Pick<Anomaly, 'anomaly_id' | 'review_status' | 'review_notes'>>(
      `/materials/anomalies/${anomalyId}/review`,
      undefined,
      { params: input },
    );
    return response.data;
  },

  async predictProperties(materialId: string, targetProperty: string): Promise<PropertyPrediction> {
    const response = await apiClient.post<PropertyPrediction>(
      `/materials/${materialId}/predict-properties`,
      undefined,
      { params: { target_property: targetProperty } },
    );
    return response.data;
  },

  async trainPropertyPredictor(materialId: string, targetProperty: string): Promise<{
    target_property: string;
    train_samples: number;
    test_samples: number;
    metrics: Record<string, number>;
    beats_baseline: boolean | null;
    split_strategy: string | null;
    warning: string | null;
  }> {
    const response = await apiClient.post<{
      target_property: string;
      train_samples: number;
      test_samples: number;
      metrics: Record<string, number>;
      beats_baseline: boolean | null;
      split_strategy: string | null;
      warning: string | null;
    }>(
      `/materials/${materialId}/predict-properties/train`,
      undefined,
      { params: { target_property: targetProperty } },
    );
    return response.data;
  },

  async listPredictions(materialId: string): Promise<PropertyPrediction[]> {
    const response = await apiClient.get<PropertyPrediction[]>(
      `/materials/${materialId}/predictions`,
    );
    return response.data;
  },

  async reviewPrediction(predictionId: string, input: PredictionReviewInput): Promise<{ review_status: string; review_notes: string | null }> {
    const response = await apiClient.post<{ review_status: string; review_notes: string | null }>(
      `/materials/predictions/${predictionId}/review`,
      undefined,
      { params: { review_status: input.review_status, review_notes: input.reviewer_notes } },
    );
    return response.data;
  },
};

// ---------------------------------------------------------------------------
// Supply & Demand Forecasting (9C)
// ---------------------------------------------------------------------------

export interface ForecastRecord {
  forecast_id: string;
  forecast_type: string;
  material_category: string;
  geographic_scope: string | null;
  horizon_days: number;
  granularity: string;
  model_type: string;
  model_version: string | null;
  forecast_start: string | null;
  forecast_end: string | null;
  data_sufficient: boolean;
  status: string;
  generated_at: string | null;
  expires_at: string | null;
  warning: string | null;
}

export interface ForecastAccuracy {
  accuracy_id: string;
  window_start: string | null;
  window_end: string | null;
  mae: number | null;
  rmse: number | null;
  mape: number | null;
  wmape: number | null;
  bias: number | null;
  interval_coverage: number | null;
  test_samples: number;
  created_at: string | null;
}

export interface SupplyDemandGap {
  material_category: string;
  geographic_scope: string | null;
  supply_quantity: number;
  demand_quantity: number;
  balance: number;
  gap_type: string;
  description: string;
  supply_listing_count: number;
  demand_listing_count: number;
  is_observed: boolean;
  is_predicted: boolean;
  confidence: number;
  methodology: string;
}

export const forecastingService = {
  async listForecasts(params?: {
    forecast_type?: string;
    material_category?: string;
    geographic_scope?: string;
    status?: string;
    limit?: number;
    offset?: number;
  }): Promise<ForecastRecord[]> {
    const response = await apiClient.get<ForecastRecord[]>(
      '/forecasts',
      { params },
    );
    return response.data;
  },

  async getForecast(forecastId: string): Promise<ForecastRecord> {
    const response = await apiClient.get<ForecastRecord>(
      `/forecasts/${forecastId}`,
    );
    return response.data;
  },

  async getForecastAccuracy(forecastId: string): Promise<ForecastAccuracy[]> {
    const response = await apiClient.get<ForecastAccuracy[]>(
      `/forecasts/${forecastId}/accuracy`,
    );
    return response.data;
  },

  async getSupplyDemandGap(params?: {
    material_category?: string;
    geographic_scope?: string;
  }): Promise<SupplyDemandGap> {
    const response = await apiClient.get<SupplyDemandGap>(
      '/forecasts/supply-demand-gap',
      { params },
    );
    return response.data;
  },

  async generateForecast(params: {
    material_category: string;
    listing_type?: string;
    horizon_days: number;
    model_type?: string;
  }): Promise<ForecastRecord> {
    const response = await apiClient.post<ForecastRecord>(
      '/forecasts/generate',
      params,
      { params: { persist: true } },
    );
    return response.data;
  },

  async markStale(): Promise<{ marked_stale: number }> {
    const response = await apiClient.post<{ marked_stale: number }>(
      '/forecasts/mark-stale',
      {},
    );
    return response.data;
  },
};

// ---------------------------------------------------------------------------
// Resource Recovery Intelligence (9D)
// ---------------------------------------------------------------------------

export interface RecoveryOpportunity {
  opportunity_id: string;
  source_facility_id: string | null;
  material_profile_id: string;
  material_concept_id: string | null;
  target_application_id: string | null;
  target_application_name: string | null;
  target_industry: string | null;
  opportunity_status: string;
  technical_assessment: string | null;
  evidence_status: string | null;
  regulatory_assessment: string | null;
  processing_requirements: unknown;
  estimated_quantity: number | null;
  quantity_unit: string | null;
  geographic_scope: string | null;
  confidence_score: number | null;
  limitations: string | null;
  review_notes: string | null;
  reviewer_user_id: string | null;
  reviewed_at: string | null;
  created_at: string | null;
}

export interface ProcessingRequirement {
  requirement_id: string;
  material_category: string | null;
  target_application: string | null;
  processing_category: string;
  technical_rationale: string | null;
  applicable_property_conditions: Record<string, unknown> | null;
  source: string | null;
  review_status: string;
  limitations: string | null;
  created_at: string | null;
}

export const recoveryService = {
  async listOpportunities(params?: {
    material_profile_id?: string;
    opportunity_status?: string;
    limit?: number;
    offset?: number;
  }): Promise<RecoveryOpportunity[]> {
    const response = await apiClient.get<RecoveryOpportunity[]>(
      '/recommendations/opportunities',
      { params },
    );
    return response.data;
  },

  async getOpportunity(opportunityId: string): Promise<RecoveryOpportunity> {
    const response = await apiClient.get<RecoveryOpportunity>(
      `/recommendations/opportunities/${opportunityId}`,
    );
    return response.data;
  },

  async recommendMaterialToApplication(params: {
    material_profile_id: string;
    max_recommendations?: number;
    persist?: boolean;
  }): Promise<{
    material_profile_id: string;
    material_name: string;
    total_recommendations: number;
    deterministic_recommendations: number;
    exploratory_recommendations: number;
    recommendations: Array<Record<string, unknown>>;
    similar_materials_count: number;
    methodology: string;
    ai_overrides_regulatory: boolean;
  }> {
    const { persist = false, ...body } = params;
    const response = await apiClient.post<{
      material_profile_id: string;
      material_name: string;
      total_recommendations: number;
      deterministic_recommendations: number;
      exploratory_recommendations: number;
      recommendations: Array<Record<string, unknown>>;
      similar_materials_count: number;
      methodology: string;
      ai_overrides_regulatory: boolean;
    }>(
      '/recommendations/material-to-application',
      body,
      { params: { persist } },
    );
    return response.data;
  },

  async listAlternativeApplications(materialName: string): Promise<Array<{
    application_id: string;
    application_name: string;
    suitability_score: number | null;
    outcome: string;
  }>> {
    const response = await apiClient.get<Array<{
      application_id: string;
      application_name: string;
      suitability_score: number | null;
      outcome: string;
    }>>(
      '/recommendations/alternative-applications',
      { params: { material_name: materialName } },
    );
    return response.data;
  },

  async reviewOpportunity(opportunityId: string, input: {
    review_status: string;
    outcome?: string | null;
    review_notes?: string | null;
  }): Promise<Pick<RecoveryOpportunity, 'opportunity_id' | 'opportunity_status' | 'review_notes'>> {
    const response = await apiClient.post<Pick<RecoveryOpportunity, 'opportunity_id' | 'opportunity_status' | 'review_notes'>>(
      `/recommendations/opportunities/${opportunityId}/review`,
      undefined,
      { params: input },
    );
    return response.data;
  },

  async listProcessingRequirements(params?: {
    material_category?: string;
    processing_category?: string;
    review_status?: string;
    limit?: number;
    offset?: number;
  }): Promise<ProcessingRequirement[]> {
    const response = await apiClient.get<ProcessingRequirement[]>(
      '/recommendations/processing-requirements',
      { params },
    );
    return response.data;
  },

  async createProcessingRequirement(input: {
    processing_category: string;
    technical_rationale?: string;
    source?: string;
    target_application?: string;
    material_category?: string;
    limitations?: string;
    review_status?: string;
  }): Promise<ProcessingRequirement> {
    const response = await apiClient.post<ProcessingRequirement>(
      '/recommendations/processing-requirements',
      undefined,
      { params: input },
    );
    return response.data;
  },
};

// ---------------------------------------------------------------------------
// Predictive Exchange Intelligence (9E)
// ---------------------------------------------------------------------------

export interface ExchangeOpportunity {
  opportunity_id: string;
  opportunity_type: string;
  material_concept_id: string | null;
  supply_listing_id: string | null;
  demand_listing_id: string | null;
  title: string;
  description: string | null;
  explanation: string | null;
  deterministic_score: number | null;
  predictive_score: number | null;
  combined_score: number | null;
  confidence_score: number | null;
  geographic_scope: string | null;
  estimated_quantity: number | null;
  quantity_unit: string | null;
  estimated_delivered_cost: number | null;
  cost_currency: string | null;
  opportunity_status: string;
  regulatory_readiness: string | null;
  fulfilment_feasibility: string | null;
  model_version: string | null;
  created_at: string | null;
}

export interface ConversionPrediction {
  listing_id: string;
  conversion_probability: number | null;
  data_sufficient: boolean;
  model_version: string | null;
  explanation: string | null;
}

export interface FulfilmentRiskAssessment {
  assessment_id: string;
  order_id: string | null;
  shipment_id: string | null;
  risk_type: string;
  risk_level: string;
  risk_score: number;
  confidence_score: number | null;
  risk_factors: string[] | null;
  explanation: string | null;
  recommended_actions: string[] | null;
  model_version: string | null;
  data_sufficient: boolean;
  warning: string | null;
  assessment_timestamp: string | null;
}

export interface CostEstimate {
  estimate_id: string;
  supply_listing_id: string | null;
  demand_listing_id: string | null;
  origin_location: string | null;
  destination_location: string | null;
  distance_km: number | null;
  quantity_tonnes: number;
  estimated_freight_cost: number | null;
  estimated_handling_cost: number | null;
  estimated_total_cost: number | null;
  cost_currency: string | null;
  cost_breakdown: Record<string, unknown>;
  model_version: string | null;
  confidence_score: number | null;
  data_sufficient: boolean;
  warning: string | null;
  created_at: string | null;
}

export interface PredictiveAlert {
  alert_id: string;
  alert_type: string;
  title: string;
  description: string | null;
  explanation: string | null;
  severity: string;
  related_entity_type: string | null;
  related_entity_id: string | null;
  alert_status: string;
  sent_at: string | null;
  acknowledged_at: string | null;
  dismissed_at: string | null;
  data_sufficient: boolean;
  model_version: string | null;
  created_at: string | null;
}

export const predictiveService = {
  async rankMatches(params: {
    candidate_matches: Array<Record<string, unknown>>;
    use_ml_ranking?: boolean;
  }): Promise<{
    total_candidates: number;
    eligible_count: number;
    ineligible_count: number;
    ml_ranking_applied: boolean;
    ranked_matches: Array<Record<string, unknown>>;
    ineligible_matches: Array<Record<string, unknown>>;
    methodology: string;
    ml_overrides_eligibility: boolean;
  }> {
    const response = await apiClient.post<{
      total_candidates: number;
      eligible_count: number;
      ineligible_count: number;
      ml_ranking_applied: boolean;
      ranked_matches: Array<Record<string, unknown>>;
      ineligible_matches: Array<Record<string, unknown>>;
      methodology: string;
      ml_overrides_eligibility: boolean;
    }>(
      '/exchange/matches/rank',
      params,
    );
    return response.data;
  },

  async listOpportunities(params?: {
    opportunity_type?: string;
    opportunity_status?: string;
    material_concept_id?: string;
    limit?: number;
    offset?: number;
  }): Promise<ExchangeOpportunity[]> {
    const response = await apiClient.get<ExchangeOpportunity[]>(
      '/exchange/opportunities/list',
      { params },
    );
    return response.data;
  },

  async getOpportunity(opportunityId: string): Promise<ExchangeOpportunity> {
    const response = await apiClient.get<ExchangeOpportunity>(
      `/exchange/opportunities/${opportunityId}`,
    );
    return response.data;
  },

  async getConversionPrediction(listingId: string): Promise<ConversionPrediction> {
    const response = await apiClient.get<ConversionPrediction>(
      `/exchange/listings/${listingId}/conversion-prediction`,
    );
    return response.data;
  },

  async getFulfilmentRisk(params: {
    entityType: 'order' | 'shipment';
    entityId: string;
  }): Promise<FulfilmentRiskAssessment> {
    const response = await apiClient.get<FulfilmentRiskAssessment>(
      `/exchange/${params.entityType}s/${params.entityId}/fulfilment-risk`,
    );
    return response.data;
  },

  async getCostEstimate(params: {
    origin_location: string;
    destination_location: string;
    quantity_tonnes: number;
  }): Promise<CostEstimate> {
    const response = await apiClient.get<CostEstimate>(
      '/exchange/cost-estimate',
      { params },
    );
    return response.data;
  },

  async listAlerts(params?: {
    alert_type?: string;
    severity?: string;
    alert_status?: string;
    limit?: number;
    offset?: number;
  }): Promise<PredictiveAlert[]> {
    const response = await apiClient.get<PredictiveAlert[]>(
      '/exchange/alerts',
      { params },
    );
    return response.data;
  },

  async createAlert(input: {
    alert_type: string;
    title: string;
    description?: string;
    explanation?: string;
    severity: string;
    related_entity_type?: string;
    related_entity_id?: string;
  }): Promise<PredictiveAlert> {
    const response = await apiClient.post<PredictiveAlert>(
      '/exchange/alerts',
      undefined,
      { params: input },
    );
    return response.data;
  },
};

// ---------------------------------------------------------------------------
// Model & Data Governance (9A + 8C)
// ---------------------------------------------------------------------------

export interface ModelRegistryEntry {
  model_id: string;
  organisation_id: string | null;
  model_name: string;
  model_version: string;
  model_type: string;
  description: string | null;
  deployment_status: string;
  approval_status: string;
  revision: string | null;
  licence: string;
  known_limitations: string | null;
  enabled: boolean;
  metrics: Record<string, unknown>;
  dataset_version_id: string | null;
}

export interface DatasetVersion {
  id: string;
  name: string;
  version: string;
  record_count: number;
  created_at: string;
}

export interface EvaluationResult {
  evaluation_id: string;
  model_id: string;
  dataset_version_id: string | null;
  evaluation_config: Record<string, unknown>;
  metrics: Record<string, unknown>;
  approval_status: string;
  review_notes: string | null;
  created_at: string;
}

export interface PredictionRecord {
  id: string;
  prediction_type: string;
  model_id: string | null;
  model_version: string | null;
  dataset_version_id: string | null;
  input_references: Record<string, unknown> | null;
  prediction_output: Record<string, unknown>;
  confidence: number | null;
  uncertainty: number | null;
  explanation: string | null;
  prediction_timestamp: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface DataDriftRecord {
  id: string;
  organisation_id: string | null;
  model_id: string | null;
  dataset_version_id: string | null;
  feature_name: string;
  drift_metric: string;
  drift_score: number;
  drift_threshold: number;
  severity: string;
  resolved: boolean;
  detected_at: string;
  resolution_notes: string | null;
  created_at: string;
  updated_at: string;
}

export const governanceService = {
  async listModels(): Promise<ModelRegistryEntry[]> {
    const response = await apiClient.get<ModelRegistryEntry[]>('/ml-intelligence/models');
    return response.data;
  },

  async optInReferenceModel(modelId: string): Promise<{
    model_id: string;
    model_version: string;
    enabled: boolean;
  }> {
    const response = await apiClient.post(`/ml-intelligence/reference-models/${modelId}/opt-in`);
    return response.data;
  },

  async optOutReferenceModel(modelId: string): Promise<{
    model_id: string;
    enabled: boolean;
  }> {
    const response = await apiClient.delete(`/ml-intelligence/reference-models/${modelId}/opt-in`);
    return response.data;
  },

  async listDatasets(): Promise<DatasetVersion[]> {
    const response = await apiClient.get<DatasetVersion[]>('/ml-intelligence/datasets');
    return response.data;
  },

  async listEvaluations(params?: { model_id?: string }): Promise<EvaluationResult[]> {
    const response = await apiClient.get<EvaluationResult[]>('/policy/ml/evaluations', {
      params,
    });
    return response.data;
  },

  async listPredictionRecords(params?: { model_id?: string; page?: number; page_size?: number }): Promise<{ items: PredictionRecord[]; total: number }> {
    const limit = params?.page_size ?? 100;
    const offset = Math.max(0, ((params?.page ?? 1) - 1) * limit);
    const response = await apiClient.get<PredictionRecord[]>(
      '/prediction-records',
      { params: { model_id: params?.model_id, limit, offset } },
    );
    return { items: response.data, total: response.data.length };
  },

  async listDriftRecords(params?: { dataset_id?: string }): Promise<DataDriftRecord[]> {
    const response = await apiClient.get<DataDriftRecord[]>('/drift/records', { params });
    return response.data;
  },
};

// ---------------------------------------------------------------------------
// Material family classification (9D) - heavy inference runs in a worker
// ---------------------------------------------------------------------------

export interface ClassifyJob {
  job_id: string;
  status: string;
  attempt_count?: number;
  error_code?: string | null;
  error_message?: string | null;
  suggestion?: ClassificationSuggestion;
}

export interface ClassificationSuggestion {
  predicted_family: string | null;
  confidence: number | null;
  class_probabilities: Record<string, number>;
  model_revision: string | null;
  n_training_samples: number;
  n_training_sources: number;
  abstain_reason?: string | null;
}

export const mlService = {
  async classifyMaterial(
    features: Record<string, unknown>
  ): Promise<ClassifyJob> {
    const response = await apiClient.post<ClassifyJob>(
      '/ml-intelligence/classify',
      { features }
    );
    return response.data;
  },

  async getClassificationJob(jobId: string): Promise<ClassifyJob> {
    const response = await apiClient.get<ClassifyJob>(
      `/ml-intelligence/classify/jobs/${jobId}`
    );
    return response.data;
  },
};
