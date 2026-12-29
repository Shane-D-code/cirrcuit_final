import { useParams } from 'react-router-dom';
import React from 'react';
import { AlertTriangle, Clock, FlaskConical, Layers } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { DataProvenanceLabel, PredictionConfidence, QualityStatusBadge } from '@/components/ui/PredictionConfidence';
import {
  useQualityProfile,
  useQualityHistory,
  useQualityConsistency,
  useAnomalies,
  useDetectAnomalies,
  useReviewAnomaly,
  usePredictProperties,
  useTrainPropertyPredictor,
  useCreatePropertyPrediction,
} from '@/features/intelligence';
import { formatDateTime } from '@/utils/format';
import { cn } from '@/utils/cn';

function AnomalySeverityBadge({ severity }: { severity: string }) {
  const tones: Record<string, string> = {
    low: 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss',
    medium: 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning',
    high: 'border-circuit-error/30 bg-circuit-error/10 text-circuit-error',
    critical: 'border-circuit-error bg-circuit-error/20 text-white',
  };
  const labels: Record<string, string> = { low: 'Low', medium: 'Medium', high: 'High', critical: 'Critical' };
  return (
    <span className={cn('inline-flex items-center gap-1 rounded-lg border px-2.5 py-0.5 font-mono text-[10px] font-medium uppercase tracking-[0.14em]', tones[severity] ?? tones.low)}>
      {labels[severity] ?? severity}
    </span>
  );
}

function mapReviewStatus(status: string): 'verified' | 'pending_review' | 'anomalous' | 'rejected' | 'superseded' {
  const map: Record<string, 'verified' | 'pending_review' | 'anomalous' | 'rejected' | 'superseded'> = {
    DETECTED: 'anomalous',
    UNDER_REVIEW: 'pending_review',
    CONFIRMED: 'verified',
    DISMISSED: 'rejected',
    NEEDS_LAB_TEST: 'anomalous',
  };
  return map[status] ?? 'pending_review';
}

function StaleDataWarning({ insufficient }: { insufficient: boolean }) {
  void insufficient;
  return (
    <div className="flex items-center gap-2 rounded-lg border border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning px-3 py-2 text-xs">
      <span>Insufficient data — showing baseline estimate, not a trained prediction</span>
    </div>
  );
}

export function MaterialQualityPage() {
  const { materialId } = useParams<{ materialId: string }>();
  const materialIdFromRoute = materialId ?? undefined;
  const [selectedMaterialId] = React.useState<string | undefined>(materialIdFromRoute);

  const {
    data: profile,
    isPending: profilePending,
    isError: profileError,
  } = useQualityProfile(selectedMaterialId ?? null);
  const {
    data: history,
    isPending: historyPending,
  } = useQualityHistory(selectedMaterialId ?? null);
  const {
    data: consistency,
    isPending: consistencyPending,
  } = useQualityConsistency(selectedMaterialId ?? null);
  const {
    data: anomaliesResult,
    isPending: anomaliesPending,
    isError: anomaliesError,
  } = useAnomalies({ materialId: selectedMaterialId, limit: 20 });
  const {
    data: predictions,
    isPending: predictionsPending,
    isError: predictionsError,
  } = usePredictProperties(selectedMaterialId ?? null);

  const detectAnomalies = useDetectAnomalies();
  const reviewAnomaly = useReviewAnomaly();
  const createPrediction = useCreatePropertyPrediction();
  const trainPredictor = useTrainPropertyPredictor();

  const isLoading = profilePending || historyPending || consistencyPending || anomaliesPending || predictionsPending;
  const materialIdToUse = selectedMaterialId;

  if (!materialIdToUse) {
    return (
      <PageContainer className="max-w-2xl space-y-6">
        <PageHeader
          breadcrumb={<Breadcrumbs />}
          eyebrow="Material Quality Intelligence"
          title="Select a Material"
          description="Choose a material profile from the Materials & Resources workspace to view its quality intelligence, anomalies, and property predictions."
        />
        <Card className="p-8 text-center graph-paper rounded-lg border border-circuit-border">
          <FlaskConical className="mx-auto h-8 w-8 text-circuit-secondary" aria-hidden="true" />
          <h2 className="mt-3 font-display text-lg font-medium text-circuit-text">No material selected</h2>
          <p className="mt-1 text-sm text-circuit-secondary">
            Open a material profile from Materials & Resources to view its quality intelligence.
          </p>
        </Card>
      </PageContainer>
    );
  }

  if (isLoading) {
    return (
      <PageContainer className="space-y-6">
        <PageHeader
          breadcrumb={<Breadcrumbs />}
          eyebrow="Material Quality Intelligence"
          title="Loading Quality Profile"
        />
        <LoadingState label="Loading quality intelligence…" className="py-16" />
      </PageContainer>
    );
  }

  if (profileError || anomaliesError || predictionsError) {
    return (
      <PageContainer className="max-w-2xl space-y-6">
        <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Material Quality Intelligence" title="Quality data unavailable" />
        <Card role="alert" className="border border-circuit-error/30 p-6 text-sm text-circuit-error">
          The quality profile could not be loaded. Try again once the API is available.
        </Card>
      </PageContainer>
    );
  }

  const anomalies = anomaliesResult ?? [];
  const historyItems = history ?? [];
  const consistencyItems = consistency ?? [];
  const predictionsItems = predictions ?? [];
  const targetProperty = profile?.verified_properties[0]?.property_name;

  return (
    <PageContainer className="space-y-8">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Material Quality Intelligence"
        title="Quality Profile"
        description="Verified vs predicted vs supplier-reported measurements, anomaly detection, and property predictions for this material."
        actions={
          <Button
            size="sm"
            variant="outline"
            onClick={() => targetProperty && void detectAnomalies.mutate({ materialId: materialIdToUse, propertyName: targetProperty, persist: true })}
            disabled={detectAnomalies.isPending || !targetProperty}
          >
            {detectAnomalies.isPending ? 'Detecting…' : 'Detect Anomalies'}
          </Button>
        }
      />

      {profile ? (
        <>
          {/* Quality Summary Cards */}
          <section aria-label="Quality summary">
            <div className="grid gap-4 sm:grid-cols-2 md:grid-cols-4">
              <Card className="p-6 feature-card-sage">
                <div className="flex items-start gap-3 mb-4">
                  <AlertTriangle className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
                  <div>
                    <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                      Overall Quality Score
                    </p>
                    <p className="font-display text-2xl font-medium text-circuit-text">
                      {profile.overall_quality_score != null ? profile.overall_quality_score.toFixed(1) : '—'}
                    </p>
                  </div>
                </div>
                <PredictionConfidence
                  confidence={profile.data_sufficient === false ? null : (profile.overall_quality_score ?? 0) / 100}
                  dataSufficient={profile.data_sufficient}
                />
              </Card>
              <Card className="p-6 feature-card-pink">
                <div className="flex items-start gap-3 mb-4">
                  <FlaskConical className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
                  <div>
                    <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                      Verified Properties
                    </p>
                    <p className="font-display text-2xl font-medium text-circuit-text">
                      {profile.verified_properties.length}
                    </p>
                  </div>
                </div>
              </Card>
              <Card className="p-6 feature-card-cyan">
                <div className="flex items-start gap-3 mb-4">
                  <Layers className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
                  <div>
                    <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                      Predicted Properties
                    </p>
                    <p className="font-display text-2xl font-medium text-circuit-text">
                      {profile.predicted_properties.length}
                    </p>
                    {!profile.data_sufficient && (
                      <p className="mt-1 text-[10px] text-circuit-warning">Baseline estimate only</p>
                    )}
                  </div>
                </div>
              </Card>
              <Card className="p-6 feature-card-sage">
                <div className="flex items-start gap-3 mb-4">
                  <AlertTriangle className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
                  <div>
                    <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                      Open Anomalies
                    </p>
                    <p className="font-display text-2xl font-medium text-circuit-text">
                      {anomalies.filter((a) => a.review_status === 'DETECTED' || a.review_status === 'UNDER_REVIEW').length}
                    </p>
                  </div>
                </div>
              </Card>
            </div>
          </section>

          {/* Verified Properties */}
          <section aria-label="Verified properties">
            <div className="flex items-center justify-between gap-2 mb-4">
              <div className="space-y-1">
                <p className="eyebrow">Verified Properties</p>
                <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
              </div>
              {profile.data_sufficient === false && <StaleDataWarning insufficient />}
            </div>
            {profile.verified_properties.length === 0 ? (
              <EmptyState compact title="No verified properties" description="No laboratory-verified observations for this material." />
            ) : (
              <div className="overflow-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-circuit-border text-xs text-circuit-secondary uppercase tracking-[0.14em]">
                      <th className="pb-3 pr-4 text-left font-mono">Property</th>
                      <th className="pb-3 pr-4 text-left font-mono">Value</th>
                      <th className="pb-3 pr-4 text-left font-mono">Unit</th>
                      <th className="pb-3 pr-4 text-left font-mono">Obs.</th>
                      <th className="pb-3 pr-4 text-left font-mono">Mean</th>
                      <th className="pb-3 pr-4 text-left font-mono">Std Dev</th>
                      <th className="pb-3 pr-4 text-left font-mono">Range</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-circuit-border/60">
                    {profile.verified_properties.map((p) => (
                      <tr key={p.property_name} className="text-circuit-text">
                        <td className="py-3 pr-4 font-mono text-xs">{p.property_name}</td>
                        <td className="py-3 pr-4 font-mono text-xs">
                          {p.value != null ? p.value.toFixed(4) : '—'}
                        </td>
                        <td className="py-3 pr-4 font-mono text-xs text-circuit-secondary">
                          {p.unit ?? '—'}
                        </td>
                        <td className="py-3 pr-4 font-mono text-xs text-circuit-secondary">
                          {p.observation_count}
                        </td>
                        <td className="py-3 pr-4 font-mono text-xs text-circuit-secondary">
                          {p.mean != null ? p.mean.toFixed(4) : '—'}
                        </td>
                        <td className="py-3 pr-4 font-mono text-xs text-circuit-secondary">
                          {p.std_dev != null ? p.std_dev.toFixed(4) : '—'}
                        </td>
                        <td className="py-3 pr-4 font-mono text-xs text-circuit-secondary">
                          {p.min != null && p.max != null ? `${p.min.toFixed(4)} – ${p.max.toFixed(4)}` : '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          {/* Anomaly Detection */}
          <section aria-label="Anomaly detection">
            <div className="flex items-center justify-between gap-2 mb-4">
              <div className="space-y-1">
                <p className="eyebrow">Anomalies</p>
                <span className="section-rule-pink bg-circuit-light" aria-hidden="true" />
              </div>
              <Button
                size="sm"
                variant="outline"
                onClick={() => targetProperty && void detectAnomalies.mutate({ materialId: materialIdToUse, propertyName: targetProperty, persist: true })}
                disabled={detectAnomalies.isPending || !targetProperty}
              >
                {detectAnomalies.isPending ? 'Detecting…' : 'Run Detection'}
              </Button>
            </div>
            {anomalies.length === 0 ? (
              <EmptyState compact icon={AlertTriangle} title="No anomalies" description="No quality anomalies detected for this material." />
            ) : (
              <ul className="divide-y divide-circuit-border/60">
                {anomalies.map((a) => (
                  <li key={a.anomaly_id} className="py-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                          {a.property_name}
                        </p>
                        <p className="text-sm font-medium text-circuit-text truncate">
                          {a.explanation ?? 'Anomaly detected'}
                        </p>
                        <p className="mt-0.5 text-[10px] text-circuit-secondary">
                          Value: {a.observed_value != null ? a.observed_value.toFixed(4) : '—'} ·
                          Expected: {a.expected_min != null && a.expected_max != null ? `${a.expected_min.toFixed(4)} – ${a.expected_max.toFixed(4)}` : '—'}
                        </p>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <AnomalySeverityBadge severity={a.severity} />
                        <QualityStatusBadge status={mapReviewStatus(a.review_status)} />
                        {(a.review_status === 'DETECTED' || a.review_status === 'UNDER_REVIEW') && (
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => void reviewAnomaly.mutate({ anomalyId: a.anomaly_id, input: { review_status: 'CONFIRMED', review_notes: null } })}
                            disabled={reviewAnomaly.isPending}
                          >
                            Confirm
                          </Button>
                        )}
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* Property Predictions */}
          <section aria-label="Property predictions">
            <div className="flex items-center justify-between gap-2 mb-4">
              <div className="space-y-1">
                <p className="eyebrow">Property Predictions</p>
                <span className="section-rule-cyan bg-circuit-info" aria-hidden="true" />
              </div>
              <div className="flex items-center gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => targetProperty && void createPrediction.mutate({ materialId: materialIdToUse, targetProperty })}
                  disabled={createPrediction.isPending || !targetProperty}
                >
                  {createPrediction.isPending ? 'Predicting…' : 'Predict Properties'}
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => targetProperty && void trainPredictor.mutate({ materialId: materialIdToUse, targetProperty })}
                  disabled={trainPredictor.isPending || !targetProperty}
                  title="Train Random Forest property predictor"
                >
                  {trainPredictor.isPending ? 'Training…' : 'Train Model'}
                </Button>
              </div>
            </div>
            {predictionsItems.length === 0 ? (
              <EmptyState compact icon={FlaskConical} title="No predictions" description="Run property prediction to generate predicted values for this material." />
            ) : (
              <ul className="divide-y divide-circuit-border/60">
                {predictionsItems.map((p) => (
                  <li key={p.prediction_id} className="py-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                          {p.target_property}
                        </p>
                        <p className="text-sm font-medium text-circuit-text truncate">
                          {p.predicted_value != null ? p.predicted_value.toFixed(4) : '—'} {p.unit ?? ''}
                        </p>
                        <DataProvenanceLabel
                          source="ML prediction"
                          confidence={p.confidence}
                        />
                      </div>
                      <PredictionConfidence
                        confidence={p.confidence}
                        dataSufficient={p.status === 'completed'}
                        isTrained={Boolean(p.model_version)}
                      />
                      {p.status !== 'completed' && <span className="text-[10px] text-circuit-warning">{p.status}</span>}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* Quality Consistency */}
          <section aria-label="Quality consistency">
            <div className="space-y-1">
              <p className="eyebrow">Quality Consistency</p>
              <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
            </div>
            {consistencyItems.length === 0 ? (
              <p className="text-sm text-circuit-secondary">No consistency data available.</p>
            ) : (
              <div className="grid gap-4 sm:grid-cols-3">
                {consistencyItems.map((c) => (
                  <Card key={c.property_name} className="p-4 feature-card-ivory">
                    <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                      {c.property_name}
                    </p>
                    <p className="mt-1 font-mono text-sm text-circuit-text">
                      CV: {c.coefficient_of_variation != null ? c.coefficient_of_variation.toFixed(3) : '—'}
                    </p>
                    <p className="mt-0.5 text-[10px] text-circuit-secondary">
                      {c.observation_count} observations · {c.consistent ? 'Consistent' : 'Variable'}
                    </p>
                  </Card>
                ))}
              </div>
            )}
          </section>

          {/* Quality History */}
          <section aria-label="Quality history">
            <div className="flex items-center justify-between gap-2 mb-4">
              <div className="space-y-1">
                <p className="eyebrow">Observation History</p>
                <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
              </div>
            </div>
            {historyItems.length === 0 ? (
              <EmptyState compact icon={Clock} title="No history" description="No observation history for this material." />
            ) : (
              <ul className="divide-y divide-circuit-border/60">
                {historyItems.slice(0, 20).map((h) => (
                  <li key={`${h.property_name}-${h.observed_at}`} className="py-2">
                    <div className="flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                          {h.property_name}
                        </p>
                        <p className="text-sm text-circuit-text">
                          {h.value != null ? h.value.toFixed(4) : '—'} {h.unit ?? ''}
                        </p>
                      </div>
                      <span className="font-mono text-[10px] text-circuit-secondary">
                        {formatDateTime(h.observed_at)}
                      </span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      ) : null}
    </PageContainer>
  );
}

