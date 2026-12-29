import { Shield, AlertTriangle, Truck } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { PredictionConfidence } from '@/components/ui/PredictionConfidence';
import {
  usePredictiveOpportunities,
  useConversionPrediction,
  useFulfilmentRisk,
  usePredictiveAlerts,
} from '@/features/intelligence';

export function PredictiveExchangePage() {
  const {
    data: opportunities,
    isPending: opportunitiesPending,
    isError: opportunitiesError,
  } = usePredictiveOpportunities({ limit: 20 });
  const {
    data: alerts,
    isPending: alertsPending,
    isError: alertsError,
  } = usePredictiveAlerts();

  const isLoading = opportunitiesPending || alertsPending;

  if (isLoading) {
    return (
      <PageContainer>
        <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Predictive Exchange Intelligence" title="Loading Opportunities" />
        <LoadingState label="Loading predictive opportunities…" className="py-16" />
      </PageContainer>
    );
  }

  const items = opportunities ?? [];
  const unacknowledged = alerts?.filter((a) => !a.acknowledged_at && !a.dismissed_at).length ?? 0;

  return (
    <PageContainer className="space-y-8">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Predictive Exchange Intelligence"
        title="Predictive Opportunities"
        description={
          "Predictive match ranking, listing conversion prediction, fulfilment risk assessment, delivered cost estimation, and predictive alerts. Deterministic eligibility is shown separately from model-based ranking — predictions are never guaranteed outcomes."
        }
      />

      {(opportunitiesError || alertsError) && (
        <Card className="p-4 border border-circuit-error/30 text-circuit-error" role="alert">
          Predictive exchange data could not be loaded.
        </Card>
      )}

      <section aria-label="Predictive summary">
        <div className="grid gap-4 sm:grid-cols-2 md:grid-cols-4">
          <Card className="p-6 feature-card-sage">
            <div className="flex items-start gap-3">
              <Shield className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Predictive Opportunities
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {items.length}
                </p>
              </div>
            </div>
          </Card>
          <Card className="p-6 feature-card-pink">
            <div className="flex items-start gap-3">
              <Shield className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Opportunities with a material
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {items.filter((o) => o.material_concept_id != null).length}
                </p>
              </div>
            </div>
          </Card>
          <Card className="p-6 feature-card-cyan">
            <div className="flex items-start gap-3">
              <AlertTriangle className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Unacknowledged Alerts
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {unacknowledged}
                </p>
              </div>
            </div>
          </Card>
          <Card className="p-6 feature-card-sage">
            <div className="flex items-start gap-3">
              <Shield className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Alerts
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {alerts?.length ?? 0}
                </p>
              </div>
            </div>
          </Card>
        </div>
      </section>

      <section aria-label="Predictive opportunities">
        <div className="flex items-center justify-between gap-2 mb-4">
          <div className="space-y-1">
            <p className="eyebrow">Opportunities</p>
            <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
          </div>
          <span className="text-xs text-circuit-secondary">
            Ranking waits for real candidate matches from the backend.
          </span>
        </div>
        {items.length === 0 ? (
          <EmptyState compact icon={Shield} title="No predictive matches" description="Predictive exchange opportunities will appear here once computed." />
        ) : (
          <div className="overflow-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-circuit-border text-xs text-circuit-secondary uppercase tracking-[0.14em]">
                  <th className="pb-3 pr-4 text-left font-mono">Material</th>
                  <th className="pb-3 pr-4 text-left font-mono">Status</th>
                  <th className="pb-3 pr-4 text-left font-mono">Combined score</th>
                  <th className="pb-3 pr-4 text-left font-mono">Confidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-circuit-border/60">
                {items.map((o) => (
                  <tr key={o.opportunity_id} className="text-circuit-text">
                    <td className="py-3 pr-4 font-mono text-xs">{o.title}</td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      {o.opportunity_status}
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      {o.combined_score != null ? o.combined_score.toFixed(3) : 'Not available'}
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      {o.confidence_score != null ? o.confidence_score.toFixed(3) : 'Not available'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {unacknowledged > 0 && (
        <Card className="p-6 rounded-lg border border-circuit-warning/30 bg-circuit-warning/10">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-circuit-warning" aria-hidden="true" />
            <span className="text-sm text-circuit-warning">
              {unacknowledged} predictive alert{unacknowledged === 1 ? '' : 's'} require attention.
            </span>
          </div>
        </Card>
      )}
    </PageContainer>
  );
}

export function ConversionPredictionCard({ listingId }: { listingId: string }) {
  const { data, isPending, isError } = useConversionPrediction(listingId);

  if (isPending) return <LoadingState label="Loading conversion prediction…" className="py-4" />;
  if (isError) return <p role="alert" className="text-sm text-circuit-error">Conversion prediction could not be loaded.</p>;
  if (!data) return <EmptyState compact title="No conversion prediction" description="No conversion data available for this listing." />;

  return (
    <Card className="p-4">
      <div className="space-y-1">
        <p className="eyebrow">Listing Conversion Prediction</p>
        <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
      </div>
      <div className="mt-2 flex items-center justify-between gap-4">
        <div>
          <p className="text-[10px] font-medium text-circuit-secondary">Conversion Probability</p>
          <p className="font-mono text-sm text-circuit-text">
            {data.conversion_probability != null ? (data.conversion_probability * 100).toFixed(0) + '%' : '—'}
          </p>
        </div>
        <PredictionConfidence confidence={data.conversion_probability} dataSufficient={data.data_sufficient} isTrained={Boolean(data.model_version)} />
        {!data.data_sufficient && <span className="text-[10px] text-circuit-warning">Baseline estimate only</span>}
      </div>
      {data.explanation && (
        <p className="mt-2 text-[10px] text-circuit-secondary">{data.explanation}</p>
      )}
    </Card>
  );
}

export function FulfilmentRiskCard({ entityType, entityId }: { entityType: 'order' | 'shipment'; entityId: string }) {
  const { data, isPending, isError } = useFulfilmentRisk({ entityType, entityId });

  if (isPending) return <LoadingState label="Loading fulfilment risk…" className="py-4" />;
  if (isError) return <p role="alert" className="text-sm text-circuit-error">Fulfilment risk could not be loaded.</p>;
  if (!data) return <EmptyState compact title="No fulfilment risk" description="No risk data available for this entity." />;

  return (
    <Card className="p-4">
      <div className="space-y-1">
        <p className="eyebrow">Fulfilment Risk Assessment</p>
        <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
      </div>
      <div className="mt-2 flex items-center justify-between gap-4">
        <div>
          <p className="text-[10px] font-medium text-circuit-secondary">Risk Level</p>
          <p className={`font-mono text-sm ${riskTone(data.risk_level)}`}>
            {data.risk_level}
          </p>
        </div>
        <p className="font-mono text-sm text-circuit-text">Score {data.risk_score.toFixed(3)}</p>
      </div>
      {data.warning && <p className="mt-2 text-xs text-circuit-warning">{data.warning}</p>}
      {data.risk_factors && data.risk_factors.length > 0 && (
        <ul className="mt-2 space-y-1 text-[10px] text-circuit-secondary">
          {data.risk_factors.map((f) => (
            <li key={f} className="flex items-center gap-1">
              <Truck className="h-3 w-3" aria-hidden="true" />
              {f}
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function riskTone(level: string) {
  const map: Record<string, string> = {
    low: 'text-circuit-moss',
    medium: 'text-circuit-warning',
    high: 'text-circuit-error',
  };
  return map[level] ?? 'text-circuit-muted';
}
