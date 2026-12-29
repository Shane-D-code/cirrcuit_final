import { Shield, AlertTriangle } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { Link } from 'react-router-dom';
import { DeterministicVsPredictedBadge } from '@/components/ui/PredictionConfidence';
import { usePredictiveOpportunities } from '@/features/intelligence';
import { cn } from '@/utils/cn';

export function OpportunitiesPage() {
  const {
    data: opportunities,
    isPending: opportunitiesPending,
  } = usePredictiveOpportunities({ page_size: 50 });

  if (opportunitiesPending) {
    return (
      <PageContainer>
        <LoadingState label="Loading opportunities…" className="py-16" />
      </PageContainer>
    );
  }

  const items = opportunities?.items ?? [];
  const eligible = items.filter((o) => o.deterministic_eligible);

  return (
    <PageContainer className="space-y-8">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Exchange"
        title="Opportunities"
        description={
          "Discover supply-demand opportunities. Each opportunity shows deterministic eligibility separately from predictive ranking — predictions are never guaranteed outcomes."
        }
        actions={
          <Button size="sm" variant="outline" onClick={() => {}}>
            Refresh
          </Button>
        }
      />

      {/* Opportunity Summary */}
      <section aria-label="Opportunity summary">
        <div className="grid gap-4 sm:grid-cols-2 md:grid-cols-4">
          <Card className="p-6 feature-card-sage">
            <div className="flex items-start gap-3">
              <Shield className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Total Opportunities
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
                  {eligible.length}
                </p>
              </div>
            </div>
          </Card>
          <Card className="p-6 feature-card-cyan">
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
                  <p className="mt-1 text-[10px] text-circuit-warning">
                    Baseline estimates only
                  </p>
                )}
              </div>
            </div>
          </Card>
          <Card className="p-6 feature-card-sage">
            <div className="flex items-start gap-3">
              <Shield className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Top Score
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {eligible.length > 0 ? Math.max(...eligible.map((o) => o.ranking_score ?? 0)).toFixed(0) + '/100' : '—'}
                </p>
              </div>
            </div>
          </Card>
        </div>
      </section>

      {/* Opportunities List */}
      <section aria-label="Opportunities">
        <div className="flex items-center justify-between gap-2 mb-4">
          <div className="space-y-1">
            <p className="eyebrow">Opportunities</p>
            <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
          </div>
          <span className="font-mono text-[10px] text-circuit-secondary">
            {eligible.length} of {items.length} deterministic eligible
          </span>
        </div>
        {items.length === 0 ? (
          <EmptyState compact icon={Shield} title="No opportunities" description="Supply-demand opportunities will appear here once computed." />
        ) : (
          <div className="overflow-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-circuit-border text-xs text-circuit-secondary uppercase tracking-[0.14em]">
                  <th className="pb-3 pr-4 text-left font-mono">Material</th>
                  <th className="pb-3 pr-4 text-left font-mono">Eligibility</th>
                  <th className="pb-3 pr-4 text-left font-mono">Ranking Basis</th>
                  <th className="pb-3 pr-4 text-left font-mono">Score</th>
                  <th className="pb-3 pr-4 text-left font-mono">Regulatory</th>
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
                      <span className={cn('rounded-lg border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', o.regulatory_readiness === 'ready' ? 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss' : o.regulatory_readiness === 'pending' ? 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning' : 'border-circuit-border bg-circuit-surface text-circuit-secondary')}>
                        {o.regulatory_readiness ?? '—'}
                      </span>
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      <span className={cn('rounded-lg border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', o.data_sufficient ? 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss' : 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning')}>
                        {o.data_sufficient ? 'Sufficient' : 'Insufficient'}
                      </span>
                    </td>
                    <td className="py-3 pr-4">
                      <Link to={`/exchange/opportunities/${o.id}`}>
                        <Button size="sm" variant="outline">View Detail</Button>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {items.filter((o) => !o.data_sufficient).length > 0 && (
        <Card className="p-6 rounded-lg border border-circuit-warning/30 bg-circuit-warning/10">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-circuit-warning" aria-hidden="true" />
            <span className="text-sm text-circuit-warning">
              Some opportunities are ranked with baseline estimates due to insufficient historical data. These are not trained predictions.
            </span>
          </div>
        </Card>
      )}
    </PageContainer>
  );
}
