import {
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query';
import {
  qualityService,
  forecastingService,
  recoveryService,
  predictiveService,
  governanceService,
} from './api.service';

// ---------------------------------------------------------------------------
// Quality Intelligence Hooks (9B)
// ---------------------------------------------------------------------------

export function useQualityProfile(materialId: string | null) {
  return useQuery({
    queryKey: ['quality', 'profile', materialId],
    queryFn: () => qualityService.getQualityProfile(materialId as string),
    enabled: Boolean(materialId),
    staleTime: 60_000,
  });
}

export function useQualityHistory(materialId: string | null) {
  return useQuery({
    queryKey: ['quality', 'history', materialId],
    queryFn: () => qualityService.getQualityHistory(materialId as string),
    enabled: Boolean(materialId),
    staleTime: 60_000,
  });
}

export function useQualityConsistency(materialId: string | null) {
  return useQuery({
    queryKey: ['quality', 'consistency', materialId],
    queryFn: () => qualityService.getQualityConsistency(materialId as string),
    enabled: Boolean(materialId),
    staleTime: 60_000,
  });
}

export function useAnomalies(params?: {
  materialId?: string;
  severity?: string;
  review_status?: string;
  limit?: number;
  offset?: number;
}) {
  return useQuery({
    queryKey: ['quality', 'anomalies', params],
    queryFn: () => qualityService.listAnomalies(params!.materialId!, {
      severity: params?.severity,
      review_status: params?.review_status,
      limit: params?.limit,
      offset: params?.offset,
    }),
    enabled: Boolean(params?.materialId),
    staleTime: 60_000,
  });
}

export function useDetectAnomalies() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ materialId, propertyName, persist }: { materialId: string; propertyName: string; persist?: boolean }) =>
      qualityService.detectAnomalies(materialId, propertyName, persist),
    onSuccess: (_, { materialId }) => {
      void queryClient.invalidateQueries({ queryKey: ['quality', 'anomalies'] });
      void queryClient.invalidateQueries({ queryKey: ['quality', 'profile', materialId] });
    },
  });
}

export function useReviewAnomaly() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ anomalyId, input }: { anomalyId: string; input: Parameters<typeof qualityService.reviewAnomaly>[1] }) =>
      qualityService.reviewAnomaly(anomalyId, input),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['quality', 'anomalies'] });
    },
  });
}

export function usePredictProperties(materialId: string | null) {
  return useQuery({
    queryKey: ['quality', 'predictions', materialId],
    queryFn: () => qualityService.listPredictions(materialId as string),
    enabled: Boolean(materialId),
    staleTime: 60_000,
  });
}

export function useTrainPropertyPredictor() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ materialId, targetProperty }: { materialId: string; targetProperty: string }) =>
      qualityService.trainPropertyPredictor(materialId, targetProperty),
    onSuccess: (_, { materialId }) => {
      void queryClient.invalidateQueries({ queryKey: ['quality', 'predictions', materialId] });
    },
  });
}

export function useCreatePropertyPrediction() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ materialId, targetProperty }: { materialId: string; targetProperty: string }) =>
      qualityService.predictProperties(materialId, targetProperty),
    onSuccess: (_, { materialId }) => {
      void queryClient.invalidateQueries({ queryKey: ['quality', 'predictions', materialId] });
    },
  });
}

export function useReviewPrediction() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ predictionId, input }: { predictionId: string; input: Parameters<typeof qualityService.reviewPrediction>[1] }) =>
      qualityService.reviewPrediction(predictionId, input),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['quality', 'predictions'] });
    },
  });
}

// ---------------------------------------------------------------------------
// Forecasting Hooks (9C)
// ---------------------------------------------------------------------------

export function useForecasts(params?: {
  forecast_type?: string;
  material_category?: string;
  geographic_scope?: string;
  status?: string;
  limit?: number;
  offset?: number;
}) {
  return useQuery({
    queryKey: ['forecasts', params],
    queryFn: () => forecastingService.listForecasts(params),
    staleTime: 60_000,
  });
}

export function useForecast(forecastId: string | null) {
  return useQuery({
    queryKey: ['forecast', forecastId],
    queryFn: () => forecastingService.getForecast(forecastId as string),
    enabled: Boolean(forecastId),
    staleTime: 60_000,
  });
}

export function useForecastAccuracy(forecastId: string | null) {
  return useQuery({
    queryKey: ['forecast', 'accuracy', forecastId],
    queryFn: () => forecastingService.getForecastAccuracy(forecastId as string),
    enabled: Boolean(forecastId),
    staleTime: 60_000,
  });
}

export function useSupplyDemandGap(params?: {
  material_concept_id?: string;
  geographic_scope?: string;
}) {
  return useQuery({
    queryKey: ['forecasts', 'gap', params],
    queryFn: () => forecastingService.getSupplyDemandGap(params),
    staleTime: 60_000,
  });
}

export function useGenerateForecast() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (params: Parameters<typeof forecastingService.generateForecast>[0]) =>
      forecastingService.generateForecast(params),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['forecasts'] });
    },
  });
}

export function useMarkStale() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => forecastingService.markStale(),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['forecasts'] });
    },
  });
}

// ---------------------------------------------------------------------------
// Resource Recovery Hooks (9D)
// ---------------------------------------------------------------------------

export function useRecoveryOpportunities(params?: {
  material_profile_id?: string;
  opportunity_status?: string;
  limit?: number;
  offset?: number;
}) {
  return useQuery({
    queryKey: ['recovery', 'opportunities', params],
    queryFn: () => recoveryService.listOpportunities(params),
    staleTime: 60_000,
  });
}

export function useRecoveryOpportunity(opportunityId: string | null) {
  return useQuery({
    queryKey: ['recovery', 'opportunity', opportunityId],
    queryFn: () => recoveryService.getOpportunity(opportunityId as string),
    enabled: Boolean(opportunityId),
    staleTime: 60_000,
  });
}

export function useRecommendMaterialToApplication() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (params: Parameters<typeof recoveryService.recommendMaterialToApplication>[0]) =>
      recoveryService.recommendMaterialToApplication(params),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['recovery', 'opportunities'] });
    },
  });
}

export function useReviewOpportunity() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ opportunityId, input }: { opportunityId: string; input: Parameters<typeof recoveryService.reviewOpportunity>[1] }) =>
      recoveryService.reviewOpportunity(opportunityId, input),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['recovery', 'opportunities'] });
    },
  });
}

export function useProcessingRequirements(params?: {
  material_category?: string;
  processing_category?: string;
  review_status?: string;
  limit?: number;
  offset?: number;
}) {
  return useQuery({
    queryKey: ['recovery', 'processing-requirements', params],
    queryFn: () => recoveryService.listProcessingRequirements(params),
    staleTime: 60_000,
  });
}

// ---------------------------------------------------------------------------
// Predictive Exchange Hooks (9E)
// ---------------------------------------------------------------------------

export function usePredictiveOpportunities(params?: {
  opportunity_type?: string;
  opportunity_status?: string;
  material_concept_id?: string;
  limit?: number;
  offset?: number;
}) {
  return useQuery({
    queryKey: ['exchange', 'opportunities', params],
    queryFn: () => predictiveService.listOpportunities(params),
    staleTime: 60_000,
  });
}

export function usePredictiveOpportunity(opportunityId: string | null) {
  return useQuery({
    queryKey: ['exchange', 'opportunity', opportunityId],
    queryFn: () => predictiveService.getOpportunity(opportunityId as string),
    enabled: Boolean(opportunityId),
    staleTime: 60_000,
  });
}

export function useRankMatches() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (params: Parameters<typeof predictiveService.rankMatches>[0]) =>
      predictiveService.rankMatches(params),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['exchange', 'opportunities'] });
    },
  });
}

export function useConversionPrediction(listingId: string | null) {
  return useQuery({
    queryKey: ['exchange', 'conversion', listingId],
    queryFn: () => predictiveService.getConversionPrediction(listingId as string),
    enabled: Boolean(listingId),
    staleTime: 60_000,
  });
}

export function useFulfilmentRisk(params: {
  entityType: 'order' | 'shipment';
  entityId: string;
} | null) {
  return useQuery({
    queryKey: ['exchange', 'fulfilment-risk', params],
    queryFn: () => predictiveService.getFulfilmentRisk(params as Parameters<typeof predictiveService.getFulfilmentRisk>[0]),
    enabled: Boolean(params),
    staleTime: 60_000,
  });
}

export function useCostEstimate(params?: {
  origin_location?: string;
  destination_location?: string;
  quantity_tonnes?: number;
}) {
  return useQuery({
    queryKey: ['exchange', 'cost-estimate', params],
    queryFn: () => predictiveService.getCostEstimate({
      origin_location: params!.origin_location!,
      destination_location: params!.destination_location!,
      quantity_tonnes: params!.quantity_tonnes!,
    }),
    enabled: Boolean(
      params?.origin_location &&
      params.destination_location &&
      params.quantity_tonnes != null
    ),
    staleTime: 60_000,
  });
}

export function usePredictiveAlerts(params?: {
  alert_type?: string;
  severity?: string;
  alert_status?: string;
  limit?: number;
  offset?: number;
}) {
  return useQuery({
    queryKey: ['exchange', 'alerts', params],
    queryFn: () => predictiveService.listAlerts(params),
    staleTime: 60_000,
  });
}

export function useCreatePredictiveAlert() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: Parameters<typeof predictiveService.createAlert>[0]) =>
      predictiveService.createAlert(input),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['exchange', 'alerts'] });
    },
  });
}

// ---------------------------------------------------------------------------
// Model & Data Governance Hooks (9A + 8C)
// ---------------------------------------------------------------------------

export function useModels() {
  return useQuery({
    queryKey: ['governance', 'models'],
    queryFn: () => governanceService.listModels(),
    staleTime: 60_000,
  });
}

export function useReferenceModelOptIn() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ modelId, enabled }: { modelId: string; enabled: boolean }) =>
      enabled
        ? governanceService.optInReferenceModel(modelId)
        : governanceService.optOutReferenceModel(modelId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['models'] });
    },
  });
}

export function useDatasets() {
  return useQuery({
    queryKey: ['governance', 'datasets'],
    queryFn: () => governanceService.listDatasets(),
    staleTime: 60_000,
  });
}

export function useEvaluations(params?: { model_id?: string }) {
  return useQuery({
    queryKey: ['governance', 'evaluations', params],
    queryFn: () => governanceService.listEvaluations(params),
    staleTime: 60_000,
  });
}

export function usePredictionRecords(params?: { model_id?: string; page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ['governance', 'prediction-records', params],
    queryFn: () => governanceService.listPredictionRecords(params),
    staleTime: 60_000,
  });
}

export function useDriftRecords(params?: { dataset_id?: string }) {
  return useQuery({
    queryKey: ['governance', 'drift', params],
    queryFn: () => governanceService.listDriftRecords(params),
    staleTime: 60_000,
  });
}
