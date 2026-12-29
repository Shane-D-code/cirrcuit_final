import { AlertTriangle, Clock, Shield, TrendingUp } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { cn } from '@/utils/cn';
import {
  useForecasts,
  useRecoveryOpportunities,
  useAnomalies,
  usePredictiveOpportunities,
} from '@/features/intelligence';

interface IntelligenceMetric {
  label: string;
  value: number | null;
  status: 'ok' | 'warning' | 'error' | 'neutral';
  to?: string;
  icon: React.ElementType;
}

export function IntelligenceOverviewPage() {
  const {
    data: forecasts,
    isPending: forecastsPending,
  } = useForecasts({ page_size: 5 });
  const {
    data: opportunities,
    isPending: opportunitiesPending,
  } = useRecoveryOpportunities({ page_size: 5 });
  const {
    data: anomalies,
    isPending: anomaliesPending,
  } = useAnomalies({ page_size: 5 });
  const {
    data: predictiveOpportunities,
    isPending: predictivePending,
  } = usePredictiveOpportunities({ page_size: 5 });

  const isLoading =
    forecastsPending || opportunitiesPending || anomaliesPending || predictivePending;

  const anomalyItems = anomalies?.items ?? [];
  const forecastItems = forecasts?.items ?? [];
  const opportunityItems = opportunities?.items ?? [];
  const predictiveItems = predictiveOpportunities?.items ?? [];

  const metrics: IntelligenceMetric[] = [
    {
      label: 'Quality anomalies',
      value: anomalyItems.length ?? null,
      status: anomalyItems.length > 0 ? 'warning' : 'ok',
      to: '/intelligence/quality',
      icon: AlertTriangle,
    },
    {
      label: 'Stale forecasts',
      value: forecastItems.filter((f) => f.status === 'STALE').length ?? null,
      status: forecastItems.filter((f) => f.status === 'STALE').length > 0 ? 'warning' : 'ok',
      to: '/intelligence/forecasting',
      icon: Clock,
    },
    {
      label: 'Recovery opportunities',
      value: opportunityItems.length ?? null,
      status: opportunityItems.length > 0 ? 'ok' : 'neutral',
      to: '/intelligence/recovery',
      icon: TrendingUp,
    },
    {
      label: 'Predictive matches',
      value: predictiveItems.length ?? null,
      status: predictiveItems.length > 0 ? 'ok' : 'neutral',
      to: '/intelligence/predictive',
      icon: Shield,
    },
  ];

  if (isLoading) {
    return (
      <PageContainer>
        <PageHeader
          breadcrumb={<Breadcrumbs />}
          eyebrow="Phase 9 Intelligence"
          title="Intelligence Overview"
        />
        <LoadingState label="Loading intelligence…" className="py-16" />
      </PageContainer>
    );
  }

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Phase 9 Intelligence"
        title="Intelligence Overview"
        description={
          "Unified view of material quality, supply-demand forecasting, resource recovery, predictive exchange, and model governance. Click any card to open its workspace."
        }
      />

      <section aria-label="Intelligence summary">
        <div className="flex items-end justify-between gap-2 mb-4">
          <div className="space-y-1">
            <p className="eyebrow">Intelligence Signals</p>
            <span className="teal-rule" aria-hidden="true" />
          </div>
          <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-coastal-muted">
            Click any card to open its workspace
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 md:grid-cols-4">
          {metrics.map((metric) => (
            <Card key={metric.label} className="p-5">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-coastal-muted">
                    {metric.label}
                  </p>
                  <p className="mt-1 font-mono text-2xl text-coastal-ink">
                    {metric.value ?? '—'}
                  </p>
                </div>
                <metric.icon className="h-6 w-6 text-coastal-muted" aria-hidden="true" />
              </div>
              {metric.to && (
                <a
                  href={metric.to}
                  className="mt-4 inline-flex items-center gap-1.5 text-xs font-mono uppercase tracking-[0.14em] text-circuit-teal hover:text-circuit-teal-deep"
                >
                  Open <span aria-hidden="true">→</span>
                </a>
              )}
            </Card>
          ))}
        </div>
      </section>

      <section aria-label="Recent intelligence signals">
        <div className="grid gap-6 lg:grid-cols-2">
          <Card className="p-5">
            <div className="flex items-center justify-between gap-2 mb-4">
              <div className="space-y-1">
                <p className="eyebrow">Quality Anomalies</p>
                <span className="teal-rule" aria-hidden="true" />
              </div>
            </div>
            {anomalies?.items.length === 0 ? (
              <EmptyState
                compact
                icon={AlertTriangle}
                title="No anomalies detected"
                description="Material quality anomalies will appear here once detected."
              />
            ) : (
              <ul className="divide-y divide-coastal-line">
                {anomalyItems.map((a) => (
                  <li key={a.id} className="py-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-coastal-muted">
                          {a.property_name}
                        </p>
                        <p className="text-sm font-medium text-coastal-ink truncate">
                          {a.explanation ?? 'Anomaly detected'}
                        </p>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <span className={cn(cnStatus(a.severity), 'text-[10px]')}>
                          {a.severity}
                        </span>
                        <span className={cn(cnReview(a.review_status), 'text-[10px]')}>
                          {a.review_status}
                        </span>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          <Card className="p-5">
            <div className="flex items-center justify-between gap-2 mb-4">
              <div className="space-y-1">
                <p className="eyebrow">Forecast Status</p>
                <span className="teal-rule" aria-hidden="true" />
              </div>
            </div>
            {forecasts?.items.length === 0 ? (
              <EmptyState
                compact
                icon={Clock}
                title="No forecasts"
                description="Supply and demand forecasts will appear here once generated."
              />
            ) : (
              <ul className="divide-y divide-coastal-line">
                {forecastItems.map((f) => (
                  <li key={f.id} className="py-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-coastal-muted">
                          {f.metric_type} — {f.material_concept_id}
                        </p>
                        <p className="text-sm font-medium text-coastal-ink truncate">
                          {f.status} forecast
                        </p>
                      </div>
                      <span className={cn(cnForecast(f.status), 'text-[10px]')}>
                        {f.status}
                      </span>
                    </div>
                    {f.data_sufficient === false && (
                      <p className="mt-1 text-[10px] text-circuit-warning">
                        Insufficient data — baseline estimate only
                      </p>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      </section>

      <section aria-label="Recovery and predictive signals">
        <div className="grid gap-6 lg:grid-cols-2">
          <Card className="p-5">
            <div className="flex items-center justify-between gap-2 mb-4">
              <div className="space-y-1">
                <p className="eyebrow">Recovery Opportunities</p>
                <span className="teal-rule" aria-hidden="true" />
              </div>
            </div>
            {opportunities?.items.length === 0 ? (
              <EmptyState
                compact
                icon={TrendingUp}
                title="No recovery opportunities"
                description="Material-to-application recommendations will appear here."
              />
            ) : (
              <ul className="divide-y divide-coastal-line">
                {opportunityItems.map((o) => (
                  <li key={o.id} className="py-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-coastal-muted">
                          {o.application_name}
                        </p>
                        <p className="text-sm font-medium text-coastal-ink truncate">
                          {o.outcome.replace(/_/g, ' ')}
                        </p>
                      </div>
                      <span className="font-mono text-xs text-coastal-text">
                        {o.suitability_score != null ? (o.suitability_score * 100).toFixed(0) + '%' : '—'}
                      </span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          <Card className="p-5">
            <div className="flex items-center justify-between gap-2 mb-4">
              <div className="space-y-1">
                <p className="eyebrow">Predictive Matches</p>
                <span className="teal-rule" aria-hidden="true" />
              </div>
            </div>
            {predictiveOpportunities?.items.length === 0 ? (
              <EmptyState
                compact
                icon={Shield}
                title="No predictive matches"
                description="Predictive exchange opportunities will appear here."
              />
            ) : (
              <ul className="divide-y divide-coastal-line">
                {predictiveItems.map((o) => (
                  <li key={o.id} className="py-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-coastal-muted">
                          {o.material_concept_id}
                        </p>
                        <p className="text-sm font-medium text-coastal-ink truncate">
                          Predictive match
                        </p>
                      </div>
                      <span className="font-mono text-xs text-coastal-text">
                        {o.ranking_score != null ? o.ranking_score.toFixed(0) + '/100' : '—'}
                      </span>
                    </div>
                    {!o.data_sufficient && (
                      <p className="mt-1 text-[10px] text-circuit-warning">
                        Baseline estimate — not a trained prediction
                      </p>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      </section>
    </PageContainer>
  );
}

function cnStatus(severity: string) {
  const map: Record<string, string> = {
    low: 'text-circuit-moss',
    medium: 'text-circuit-warning',
    high: 'text-circuit-error',
    critical: 'text-circuit-error font-bold',
  };
  return map[severity] ?? 'text-circuit-muted';
}

function cnReview(status: string) {
  const map: Record<string, string> = {
    DETECTED: 'text-circuit-warning',
    UNDER_REVIEW: 'text-circuit-dusty-blue',
    CONFIRMED: 'text-circuit-moss',
    DISMISSED: 'text-circuit-muted',
    NEEDS_LAB_TEST: 'text-circuit-error',
  };
  return map[status] ?? 'text-circuit-muted';
}

function cnForecast(status: string) {
  const map: Record<string, string> = {
    CURRENT: 'text-circuit-moss',
    STALE: 'text-circuit-warning',
    INSUFFICIENT_DATA: 'text-circuit-warning',
    DEGRADED: 'text-circuit-error',
    FAILED: 'text-circuit-error',
  };
  return map[status] ?? 'text-circuit-muted';
}
