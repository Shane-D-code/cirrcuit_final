import { useState } from 'react';
import { Clock, AlertTriangle, Layers } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import {
  useForecasts,
  useSupplyDemandGap,
  useGenerateForecast,
  useMarkStale,
} from '@/features/intelligence';
import { formatDateTime } from '@/utils/format';
import { cn } from '@/utils/cn';

export function SupplyDemandForecastPage() {
  const {
    data: forecasts,
    isPending: forecastsPending,
    isError: forecastsError,
  } = useForecasts({ limit: 20 });
  const {
    data: gap,
    isPending: gapPending,
    isError: gapError,
  } = useSupplyDemandGap();
  const generateForecast = useGenerateForecast();
  const markStale = useMarkStale();
  const [materialCategory, setMaterialCategory] = useState('');

  const isLoading = forecastsPending || gapPending;

  if (isLoading) {
    return (
      <PageContainer>
        <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Supply & Demand Forecasting" title="Loading Forecasts" />
        <LoadingState label="Loading forecasts…" className="py-16" />
      </PageContainer>
    );
  }

  const items = forecasts ?? [];
  const staleCount = items.filter((f) => f.status.toLowerCase() === 'stale').length;
  const insufficientCount = items.filter((f) => f.data_sufficient === false).length;

  return (
    <PageContainer className="space-y-8">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Supply & Demand Forecasting"
        accent="cyan"
        title="Forecasts"
        description={
          "Supply and demand forecasts with backtesting, gap analysis, and accuracy metrics. Forecasts use statistical baselines when insufficient data is available — never trained predictions without adequate history."
        }
        actions={
          <>
            <Button
              size="sm"
              variant="outline"
              onClick={() => void markStale.mutate()}
              disabled={markStale.isPending}
            >
              {markStale.isPending ? 'Marking…' : 'Mark Stale'}
            </Button>
          </>
        }
      />

      {(forecastsError || gapError) && (
        <Card role="alert" className="p-4 border border-circuit-error/30 text-circuit-error">
          Forecast data could not be loaded. Try again in a moment.
        </Card>
      )}

      <section aria-label="Forecast summary">
        <div className="grid gap-4 sm:grid-cols-2 md:grid-cols-4">
          <Card className="p-6 feature-card-sage">
            <div className="flex items-start gap-3">
              <Clock className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Total Forecasts
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {items.length}
                </p>
              </div>
            </div>
          </Card>
          <Card className="p-6 feature-card-pink">
            <div className="flex items-start gap-3">
              <Clock className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Stale Forecasts
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {staleCount}
                </p>
                {staleCount > 0 && <p className="mt-1 text-[10px] text-circuit-warning">Run mark-stale to refresh</p>}
              </div>
            </div>
          </Card>
          <Card className="p-6 feature-card-cyan">
            <div className="flex items-start gap-3">
              <Clock className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Insufficient Data
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {insufficientCount}
                </p>
                {insufficientCount > 0 && <p className="mt-1 text-[10px] text-circuit-warning">Baseline estimates only</p>}
              </div>
            </div>
          </Card>
          <Card className="p-6 feature-card-sage">
            <div className="flex items-start gap-3">
              <Layers className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Supply-Demand Gap
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {gap ? gap.balance.toFixed(2) : 'Not available'}
                </p>
              </div>
            </div>
          </Card>
        </div>
      </section>

      {gap && (
        <section aria-label="Supply-demand gap">
          <Card className="p-6 feature-card-ivory">
            <div className="space-y-1">
              <p className="eyebrow">Supply-Demand Gap</p>
              <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
            </div>
            <div className="mt-2 flex items-center gap-4">
              <div className="text-center">
                <p className="text-[10px] font-medium text-circuit-secondary">Listed Supply</p>
                <p className="font-mono text-sm text-circuit-text">{gap.supply_quantity.toFixed(2)}</p>
              </div>
              <div className="flex items-center gap-2 text-circuit-secondary text-[10px]">
                <span>=</span>
              </div>
              <div className="text-center">
                <p className="text-[10px] font-medium text-circuit-secondary">Expressed Demand</p>
                <p className="font-mono text-sm text-circuit-text">{gap.demand_quantity.toFixed(2)}</p>
              </div>
              <div className="flex items-center gap-2 text-circuit-secondary text-[10px]">
                <span>=</span>
              </div>
              <div className="text-center">
                <p className="text-[10px] font-medium text-circuit-secondary">Gap</p>
                <p className={`font-mono text-sm ${gap.balance > 0 ? 'text-circuit-moss' : gap.balance < 0 ? 'text-circuit-error' : 'text-circuit-text'}`}>
                  {gap.balance.toFixed(2)}
                </p>
              </div>
              <p className="mt-2 text-[10px] text-circuit-secondary">{gap.description}</p>
            </div>
          </Card>
        </section>
      )}

      <section aria-label="Forecast list">
        <div className="flex items-center justify-between gap-2 mb-4">
          <div className="space-y-1">
            <p className="eyebrow">Forecasts</p>
            <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
          </div>
          <div className="flex items-center gap-2">
            <input
              aria-label="Material category for forecast"
              className="rounded border border-circuit-border bg-circuit-surface px-3 py-2 text-sm"
              value={materialCategory}
              onChange={(event) => setMaterialCategory(event.target.value)}
              placeholder="Material category"
            />
            <Button
              size="sm"
              variant="outline"
              onClick={() => void generateForecast.mutate({ material_category: materialCategory.trim(), horizon_days: 30 })}
              disabled={generateForecast.isPending || !materialCategory.trim()}
            >
              {generateForecast.isPending ? 'Generating…' : 'Generate Forecast'}
            </Button>
          </div>
        </div>
        {items.length === 0 ? (
          <EmptyState compact icon={Clock} title="No forecasts" description="Supply and demand forecasts will appear here once generated." />
        ) : (
          <div className="overflow-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-circuit-border text-xs text-circuit-secondary uppercase tracking-[0.14em]">
                  <th className="pb-3 pr-4 text-left font-mono">Metric</th>
                  <th className="pb-3 pr-4 text-left font-mono">Material</th>
                  <th className="pb-3 pr-4 text-left font-mono">Horizon</th>
                  <th className="pb-3 pr-4 text-left font-mono">Status</th>
                  <th className="pb-3 pr-4 text-left font-mono">Data</th>
                  <th className="pb-3 pr-4 text-left font-mono">Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-circuit-border/60">
                {items.map((f) => (
                  <tr key={f.forecast_id} className="text-circuit-text">
                    <td className="py-3 pr-4 font-mono text-xs">{f.forecast_type}</td>
                    <td className="py-3 pr-4 font-mono text-xs">{f.material_category}</td>
                    <td className="py-3 pr-4 font-mono text-xs">{f.horizon_days} days</td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      <span className={cn('rounded-lg border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', forecastStatusTone(f.status))}>
                        {f.status}
                      </span>
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      <span className={cn('rounded-lg border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', f.data_sufficient === false ? 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning' : 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss')}>
                        {f.data_sufficient === false ? 'Insufficient' : 'Sufficient'}
                      </span>
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs text-circuit-secondary">{formatDateTime(f.generated_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {staleCount > 0 && (
        <Card className="p-6 rounded-lg border border-circuit-warning/30 bg-circuit-warning/10">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-circuit-warning" aria-hidden="true" />
            <span className="text-sm text-circuit-warning">
              {staleCount} forecast{pluralize(staleCount)} marked stale. Refresh forecasts to maintain accuracy.
            </span>
          </div>
        </Card>
      )}
    </PageContainer>
  );
}

function forecastStatusTone(status: string) {
  const map: Record<string, string> = {
    CURRENT: 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss',
    STALE: 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning',
    INSUFFICIENT_DATA: 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning',
    DEGRADED: 'border-circuit-error/30 bg-circuit-error/10 text-circuit-error',
    FAILED: 'border-circuit-error bg-circuit-error/20 text-white',
  };
  return map[status] ?? map.CURRENT;
}

function pluralize(n: number) {
  return n === 1 ? '' : 's';
}

