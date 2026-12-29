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
  id: string;
  material_id: string;
  property_name: string;
  value: number | null;
  expected_min: number | null;
  expected_max: number | null;
  severity: 'low' | 'medium' | 'high' | 'critical';
  detection_method: string;
  explanation: string | null;
  review_status: 'DETECTED' | 'UNDER_REVIEW' | 'CONFIRMED' | 'DISMISSED' | 'NEEDS_LAB_TEST';
  created_at: string;
}

export interface AnomalyReviewInput {
  review_status: 'CONFIRMED' | 'DISMISSED' | 'NEEDS_LAB_TEST';
  reviewer_notes?: string | null;
}

export interface PropertyPrediction {
  id: string;
  material_id: string;
  property_name: string;
  predicted_value: number | null;
  unit: string | null;
  confidence: number | null;
  data_sufficient: boolean;
  model_version: string | null;
  created_at: string;
}

export interface PredictionReviewInput {
  review_status: 'APPROVED' | 'REJECTED' | 'NEEDS_LAB_TEST';
  reviewer_notes?: string | null;
}

export const qualityService = {
  async getQualityProfile(materialId: string): Promise<QualityProfile> {
    const response = await apiClient.get<QualityProfile>(
      `/ml/materials/${materialId}/quality-profile`,
    );
    return response.data;
  },

  async getQualityHistory(materialId: string): Promise<QualityHistoryEntry[]> {
    const response = await apiClient.get<QualityHistoryEntry[]>(
      `/ml/materials/${materialId}/quality-history`,
    );
    return response.data;
  },

  async getQualityConsistency(materialId: string): Promise<QualityConsistency[]> {
    const response = await apiClient.get<QualityConsistency[]>(
      `/ml/materials/${materialId}/quality-consistency`,
    );
    return response.data;
  },

  async detectAnomalies(materialId: string, persist = false): Promise<Anomaly[]> {
    const response = await apiClient.post<Anomaly[]>(
      `/ml/materials/${materialId}/detect-anomalies`,
      {},
      { params: { persist: String(persist) } },
    );
    return response.data;
  },

  async listAnomalies(
    materialId?: string,
    params?: { severity?: string; review_status?: string; page?: number; page_size?: number },
  ): Promise<{ items: Anomaly[]; total: number }> {
    const response = await apiClient.get<{ items: Anomaly[]; total: number }>(
      materialId ? `/ml/materials/${materialId}/anomalies` : '/anomalies',
      { params },
    );
    return response.data;
  },

  async reviewAnomaly(anomalyId: string, input: AnomalyReviewInput): Promise<Anomaly> {
    const response = await apiClient.post<Anomaly>(
      `/anomalies/${anomalyId}/review`,
      input,
    );
    return response.data;
  },

  async predictProperties(materialId: string): Promise<PropertyPrediction[]> {
    const response = await apiClient.post<PropertyPrediction[]>(
      `/ml/materials/${materialId}/predict-properties`,
      {},
    );
    return response.data;
  },

  async trainPropertyPredictor(materialId: string): Promise<{ model_version: string }> {
    const response = await apiClient.post<{ model_version: string }>(
      `/ml/materials/${materialId}/predict-properties/train`,
      {},
    );
    return response.data;
  },

  async listPredictions(materialId?: string): Promise<PropertyPrediction[]> {
    const response = await apiClient.get<PropertyPrediction[]>(
      materialId ? `/ml/materials/${materialId}/predictions` : '/predictions',
    );
    return response.data;
  },

  async reviewPrediction(predictionId: string, input: PredictionReviewInput): Promise<PropertyPrediction> {
    const response = await apiClient.post<PropertyPrediction>(
      `/predictions/${predictionId}/review`,
      input,
    );
    return response.data;
  },
};

// ---------------------------------------------------------------------------
// Supply & Demand Forecasting (9C)
// ---------------------------------------------------------------------------

export interface ForecastRecord {
  id: string;
  metric_type: 'supply' | 'demand';
  material_concept_id: string;
  horizon_days: number;
  geographic_scope: string | null;
  status: 'CURRENT' | 'STALE' | 'INSUFFICIENT_DATA' | 'DEGRADED' | 'FAILED';
  forecast_values: Array<{ period: string; value: number | null; unit: string }>;
  confidence_interval: Array<{ period: string; lower: number | null; upper: number | null }> | null;
  data_sufficient: boolean;
  created_at: string;
  updated_at: string | null;
}

export interface ForecastAccuracy {
  forecast_id: string;
  mae: number | null;
  rmse: number | null;
  mape: number | null;
  wmape: number | null;
  bias: number | null;
  evaluated_at: string;
}

export interface SupplyDemandGap {
  material_concept_id: string;
  geographic_scope: string | null;
  supply_total: number | null;
  demand_total: number | null;
  gap: number | null;
  unit: string | null;
  as_of: string;
}

export const forecastingService = {
  async listForecasts(params?: {
    metric_type?: 'supply' | 'demand';
    status?: string;
    page?: number;
    page_size?: number;
  }): Promise<{ items: ForecastRecord[]; total: number }> {
    const response = await apiClient.get<{ items: ForecastRecord[]; total: number }>(
      '/ml/forecasts',
      { params },
    );
    return response.data;
  },

  async getForecast(forecastId: string): Promise<ForecastRecord> {
    const response = await apiClient.get<ForecastRecord>(
      `/ml/forecasts/${forecastId}`,
    );
    return response.data;
  },

  async getForecastAccuracy(forecastId: string): Promise<ForecastAccuracy> {
    const response = await apiClient.get<ForecastAccuracy>(
      `/ml/forecasts/${forecastId}/accuracy`,
    );
    return response.data;
  },

  async getSupplyDemandGap(params?: {
    material_concept_id?: string;
    geographic_scope?: string;
  }): Promise<SupplyDemandGap> {
    const response = await apiClient.get<SupplyDemandGap>(
      '/ml/forecasts/supply-demand-gap',
      { params },
    );
    return response.data;
  },

  async generateForecast(params: {
    metric_type: 'supply' | 'demand';
    material_concept_id: string;
    horizon_days: number;
    geographic_scope?: string;
    persist?: boolean;
  }): Promise<ForecastRecord> {
    const response = await apiClient.post<ForecastRecord>(
      '/ml/forecasts/generate',
      params,
    );
    return response.data;
  },

  async markStale(): Promise<{ marked_count: number }> {
    const response = await apiClient.post<{ marked_count: number }>(
      '/ml/forecasts/mark-stale',
      {},
    );
    return response.data;
  },
};

// ---------------------------------------------------------------------------
// Resource Recovery Intelligence (9D)
// ---------------------------------------------------------------------------

export interface RecoveryOpportunity {
  id: string;
  material_id: string;
  material_profile_id: string;
  application_id: string;
  application_name: string;
  suitability_score: number | null;
  outcome:
    | 'POTENTIALLY_SUITABLE'
    | 'CONDITIONALLY_SUITABLE'
    | 'INSUFFICIENT_INFORMATION'
    | 'TECHNICALLY_UNSUITABLE'
    | 'REGULATORY_REVIEW_REQUIRED';
  technical_suitability: string | null;
  missing_properties: string[] | null;
  regulatory_requirements: string[] | null;
  evidence_references: string[] | null;
  processing_requirements: string[] | null;
  environmental_estimate: string | null;
  review_status: 'PENDING' | 'APPROVED' | 'REJECTED' | 'REQUIRES_REVIEW';
  created_at: string;
}

export interface ProcessingRequirement {
  id: string;
  material_id: string;
  application_id: string;
  requirement_type: string;
  description: string;
  is_required: boolean;
}

export const recoveryService = {
  async listOpportunities(params?: {
    material_id?: string;
    application_id?: string;
    outcome?: string;
    review_status?: string;
    page?: number;
    page_size?: number;
  }): Promise<{ items: RecoveryOpportunity[]; total: number }> {
    const response = await apiClient.get<{ items: RecoveryOpportunity[]; total: number }>(
      '/ml/recommendations/opportunities',
      { params },
    );
    return response.data;
  },

  async getOpportunity(opportunityId: string): Promise<RecoveryOpportunity> {
    const response = await apiClient.get<RecoveryOpportunity>(
      `/ml/recommendations/opportunities/${opportunityId}`,
    );
    return response.data;
  },

  async recommendMaterialToApplication(params: {
    material_id: string;
    application_id?: string;
    persist?: boolean;
  }): Promise<RecoveryOpportunity> {
    const response = await apiClient.post<RecoveryOpportunity>(
      '/ml/recommendations/material-to-application',
      params,
    );
    return response.data;
  },

  async listAlternativeApplications(materialId: string): Promise<Array<{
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
      '/ml/recommendations/alternative-applications',
      { params: { material_id: materialId } },
    );
    return response.data;
  },

  async reviewOpportunity(opportunityId: string, input: {
    review_status: 'APPROVED' | 'REJECTED' | 'REQUIRES_REVIEW';
    reviewer_notes?: string | null;
  }): Promise<RecoveryOpportunity> {
    const response = await apiClient.post<RecoveryOpportunity>(
      `/ml/recommendations/opportunities/${opportunityId}/review`,
      input,
    );
    return response.data;
  },

  async listProcessingRequirements(params?: {
    material_id?: string;
    application_id?: string;
  }): Promise<ProcessingRequirement[]> {
    const response = await apiClient.get<ProcessingRequirement[]>(
      '/ml/recommendations/processing-requirements',
      { params },
    );
    return response.data;
  },

  async createProcessingRequirement(input: {
    material_id: string;
    application_id: string;
    requirement_type: string;
    description: string;
    is_required?: boolean;
  }): Promise<ProcessingRequirement> {
    const response = await apiClient.post<ProcessingRequirement>(
      '/ml/recommendations/processing-requirements',
      input,
    );
    return response.data;
  },
};

// ---------------------------------------------------------------------------
// Predictive Exchange Intelligence (9E)
// ---------------------------------------------------------------------------

export interface ExchangeOpportunity {
  id: string;
  supply_listing_id: string;
  demand_listing_id: string;
  material_concept_id: string;
  deterministic_eligible: boolean;
  ranking_score: number | null;
  ranking_explanation: string | null;
  feature_contributions: Record<string, number> | null;
  model_version: string | null;
  dataset_version: string | null;
  data_sufficient: boolean;
  location: string | null;
  distance_km: number | null;
  delivered_cost_estimate: number | null;
  currency: string | null;
  fulfilment_risk: 'low' | 'medium' | 'high' | null;
  conversion_probability: number | null;
  regulatory_readiness: 'ready' | 'pending' | 'review_required' | null;
  created_at: string;
}

export interface ConversionPrediction {
  listing_id: string;
  conversion_probability: number | null;
  data_sufficient: boolean;
  model_version: string | null;
  explanation: string | null;
}

export interface FulfilmentRiskAssessment {
  entity_type: 'order' | 'shipment';
  entity_id: string;
  risk_level: 'low' | 'medium' | 'high';
  risk_factors: string[] | null;
  data_sufficient: boolean;
}

export interface CostEstimate {
  origin: string | null;
  destination: string | null;
  distance_km: number | null;
  rate_per_tonne_km: number | null;
  handling_cost_per_tonne: number | null;
  tax_rate_percent: number | null;
  delivered_cost_total: number | null;
  currency: string | null;
  confidence: 'CONFIRMED' | 'ESTIMATED' | null;
  data_sufficient: boolean;
}

export interface PredictiveAlert {
  id: string;
  alert_type: 'opportunity' | 'risk' | 'conversion' | 'fulfilment';
  title: string;
  message: string;
  severity: 'low' | 'medium' | 'high';
  related_entity_type: string | null;
  related_entity_id: string | null;
  acknowledged: boolean;
  created_at: string;
}

export const predictiveService = {
  async rankMatches(params: {
    supply_listing_id?: string;
    demand_listing_id?: string;
    perspective: 'BUYER' | 'SELLER';
  }): Promise<ExchangeOpportunity[]> {
    const response = await apiClient.post<ExchangeOpportunity[]>(
      '/ml/exchange/matches/rank',
      params,
    );
    return response.data;
  },

  async listOpportunities(params?: {
    material_concept_id?: string;
    location?: string;
    min_score?: number;
    page?: number;
    page_size?: number;
  }): Promise<{ items: ExchangeOpportunity[]; total: number }> {
    const response = await apiClient.get<{ items: ExchangeOpportunity[]; total: number }>(
      '/ml/exchange/opportunities/list',
      { params },
    );
    return response.data;
  },

  async getOpportunity(opportunityId: string): Promise<ExchangeOpportunity> {
    const response = await apiClient.get<ExchangeOpportunity>(
      `/ml/exchange/opportunities/${opportunityId}`,
    );
    return response.data;
  },

  async getConversionPrediction(listingId: string): Promise<ConversionPrediction> {
    const response = await apiClient.get<ConversionPrediction>(
      `/ml/exchange/listings/${listingId}/conversion-prediction`,
    );
    return response.data;
  },

  async getFulfilmentRisk(params: {
    entityType: 'order' | 'shipment';
    entityId: string;
  }): Promise<FulfilmentRiskAssessment> {
    const response = await apiClient.get<FulfilmentRiskAssessment>(
      `/ml/exchange/${params.entityType}s/${params.entityId}/fulfilment-risk`,
    );
    return response.data;
  },

  async getCostEstimate(params: {
    origin?: string;
    destination?: string;
    quantity_tonnes?: number;
  }): Promise<CostEstimate> {
    const response = await apiClient.get<CostEstimate>(
      '/ml/exchange/cost-estimate',
      { params },
    );
    return response.data;
  },

  async listAlerts(params?: {
    severity?: string;
    acknowledged?: boolean;
    page?: number;
    page_size?: number;
  }): Promise<{ items: PredictiveAlert[]; total: number }> {
    const response = await apiClient.get<{ items: PredictiveAlert[]; total: number }>(
      '/ml/exchange/alerts',
      { params },
    );
    return response.data;
  },

  async createAlert(input: {
    alert_type: 'opportunity' | 'risk' | 'conversion' | 'fulfilment';
    title: string;
    message: string;
    severity: 'low' | 'medium' | 'high';
    related_entity_type?: string;
    related_entity_id?: string;
  }): Promise<PredictiveAlert> {
    const response = await apiClient.post<PredictiveAlert>(
      '/ml/exchange/alerts',
      input,
    );
    return response.data;
  },
};

// ---------------------------------------------------------------------------
// Model & Data Governance (9A + 8C)
// ---------------------------------------------------------------------------

export interface ModelRegistryEntry {
  id: string;
  name: string;
  version: string;
  model_type: string;
  status: 'DEVELOPMENT' | 'EXPERIMENTAL' | 'APPROVED' | 'DEPLOYED' | 'RETIRED';
  artefact_hash: string | null;
  known_limitations: string | null;
  approved_at: string | null;
  deployed_at: string | null;
  created_at: string;
}

export interface DatasetVersion {
  id: string;
  name: string;
  version: string;
  record_count: number | null;
  created_at: string;
}

export interface EvaluationResult {
  id: string;
  model_id: string;
  dataset_id: string;
  metric_name: string;
  metric_value: number | null;
  evaluated_at: string;
}

export interface PredictionRecord {
  id: string;
  model_id: string;
  input_references: Record<string, unknown> | null;
  output: Record<string, unknown> | null;
  created_at: string;
}

export interface DataDriftRecord {
  id: string;
  dataset_id: string;
  drift_detected: boolean;
  drift_score: number | null;
  detected_at: string;
}

export const governanceService = {
  async listModels(): Promise<ModelRegistryEntry[]> {
    const response = await apiClient.get<ModelRegistryEntry[]>('/ml-intelligence/models');
    return response.data;
  },

  async listDatasets(): Promise<DatasetVersion[]> {
    const response = await apiClient.get<DatasetVersion[]>('/ml-intelligence/datasets');
    return response.data;
  },

  async listEvaluations(params?: { model_id?: string }): Promise<EvaluationResult[]> {
    const response = await apiClient.get<EvaluationResult[]>('/ml-intelligence/evaluations', {
      params,
    });
    return response.data;
  },

  async listPredictionRecords(params?: { model_id?: string; page?: number; page_size?: number }): Promise<{ items: PredictionRecord[]; total: number }> {
    const response = await apiClient.get<{ items: PredictionRecord[]; total: number }>(
      '/prediction-records',
      { params },
    );
    return response.data;
  },

  async listDriftRecords(params?: { dataset_id?: string }): Promise<DataDriftRecord[]> {
    const response = await apiClient.get<DataDriftRecord[]>('/drift', { params });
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
