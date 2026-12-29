import { Shield, AlertTriangle, Truck } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { DeterministicVsPredictedBadge, PredictionConfidence } from '@/components/ui/PredictionConfidence';
import {
  usePredictiveOpportunities,
  useRankMatches,
  useConversionPrediction,
  useFulfilmentRisk,
  usePredictiveAlerts,
  useCreatePredictiveAlert,
} from '@/features/intelligence';
import { cn } from '@/utils/cn';

export function PredictiveExchangePage() {
  const {
    data: opportunities,
    isPending: opportunitiesPending,
  } = usePredictiveOpportunities({ page_size: 20 });
  const {
    data: alerts,
    isPending: alertsPending,
  } = usePredictiveAlerts();
  const rankMatches = useRankMatches();
  const createAlert = useCreatePredictiveAlert();

  const isLoading = opportunitiesPending || alertsPending;

  if (isLoading) {
    return (
      <PageContainer>
        <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Predictive Exchange Intelligence" title="Loading Opportunities" />
        <LoadingState label="Loading predictive opportunities…" className="py-16" />
      </PageContainer>
    );
  }

  const items = opportunities?.items ?? [];
  const unacknowledged = alerts?.items.filter((a) => !a.acknowledged).length ?? 0;

  return (
    <PageContainer className="space-y-8">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Predictive Exchange Intelligence"
        title="Predictive Opportunities"
        description={
          "Predictive match ranking, listing conversion prediction, fulfilment risk assessment, delivered cost estimation, and predictive alerts. Deterministic eligibility is shown separately from model-based ranking — predictions are never guaranteed outcomes."
        }
        actions={
          <>
            {unacknowledged > 0 && (
              <Button size="sm" variant="outline" onClick={() => void createAlert.mutate({ alert_type: 'opportunity', title: 'New Opportunity', message: 'Review pending predictive alerts', severity: 'medium' })}>
                Create Alert
              </Button>
            )}
          </>
        }
      />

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
                  Deterministic Eligible
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {items.filter((o) => o.deterministic_eligible).length}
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
                  Data Sufficient
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {items.filter((o) => o.data_sufficient).length}
                </p>
                {items.filter((o) => !o.data_sufficient).length > 0 && (
                  <p className="mt-1 text-[10px] text-circuit-warning">Baseline estimates only</p>
                )}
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
          <Button
            size="sm"
            variant="outline"
            onClick={() => void rankMatches.mutate({ perspective: 'BUYER' })}
            disabled={rankMatches.isPending}
          >
            {rankMatches.isPending ? 'Ranking…' : 'Rank Matches'}
          </Button>
        </div>
        {items.length === 0 ? (
          <EmptyState compact icon={Shield} title="No predictive matches" description="Predictive exchange opportunities will appear here once computed." />
        ) : (
          <div className="overflow-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-circuit-border text-xs text-circuit-secondary uppercase tracking-[0.14em]">
                  <th className="pb-3 pr-4 text-left font-mono">Material</th>
                  <th className="pb-3 pr-4 text-left font-mono">Eligibility</th>
                  <th className="pb-3 pr-4 text-left font-mono">Ranking</th>
                  <th className="pb-3 pr-4 text-left font-mono">Score</th>
                  <th className="pb-3 pr-4 text-left font-mono">Data</th>
                  <th className="pb-3 pr-4 text-left font-mono">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-circuit-border/60">
                {items.map((o) => (
                  <tr key={o.id} className="text-circuit-text">
                    <td className="py-3 pr-4 font-mono text-xs">{o.material_concept_id}</td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      <span className={cn('rounded-lg border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', o.deterministic_eligible ? 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss' : 'border-circuit-error/30 bg-circuit-error/10 text-circuit-error')}>
                        {o.deterministic_eligible ? 'Eligible' : 'Ineligible'}
                      </span>
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      <DeterministicVsPredictedBadge type={o.data_sufficient ? 'predicted' : 'deterministic'} />
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      {o.ranking_score != null ? o.ranking_score.toFixed(0) + '/100' : '—'}
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      <span className={cn('rounded-lg border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', o.data_sufficient ? 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss' : 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning')}>
                        {o.data_sufficient ? 'Sufficient' : 'Insufficient'}
                      </span>
                    </td>
                    <td className="py-3 pr-4">
                      <Button size="sm" variant="outline" onClick={() => {}}>
                        View Detail
                      </Button>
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
  const { data, isPending } = useConversionPrediction(listingId);

  if (isPending) return <LoadingState label="Loading conversion prediction…" className="py-4" />;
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
  const { data, isPending } = useFulfilmentRisk({ entityType, entityId });

  if (isPending) return <LoadingState label="Loading fulfilment risk…" className="py-4" />;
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
        <PredictionConfidence confidence={data.risk_level === 'high' ? 0.9 : data.risk_level === 'medium' ? 0.6 : 0.3} dataSufficient={data.data_sufficient} isTrained={false} />
        {!data.data_sufficient && <span className="text-[10px] text-circuit-warning">Baseline estimate only</span>}
      </div>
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
