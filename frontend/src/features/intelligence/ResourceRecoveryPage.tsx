import { TrendingUp } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import {
  useRecoveryOpportunities,
  useRecommendMaterialToApplication,
  useReviewOpportunity,
  useProcessingRequirements,
} from '@/features/intelligence';
import { cn } from '@/utils/cn';

export function ResourceRecoveryPage() {
  const {
    data: opportunities,
    isPending: opportunitiesPending,
  } = useRecoveryOpportunities({ page_size: 20 });
  const {
    data: processingRequirements,
    isPending: requirementsPending,
  } = useProcessingRequirements();
  const recommend = useRecommendMaterialToApplication();
  const reviewOpportunity = useReviewOpportunity();

  const isLoading = opportunitiesPending || requirementsPending;

  if (isLoading) {
    return (
      <PageContainer>
        <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Resource Recovery Intelligence" title="Loading Opportunities" />
        <LoadingState label="Loading recovery opportunities…" className="py-16" />
      </PageContainer>
    );
  }

  const items = opportunities?.items ?? [];
  const requirementItems = processingRequirements ?? [];

  return (
    <PageContainer className="space-y-8">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Resource Recovery Intelligence"
        title="Recovery Opportunities"
        description={
          "Material-to-application recommendations for industrial by-products and secondary materials. Deterministic suitability remains authoritative; ML ranking is additive where data exists."
        }
        actions={
          <Button
            size="sm"
            variant="outline"
            onClick={() => void recommend.mutate({ material_id: '', persist: true })}
            disabled={recommend.isPending}
          >
            {recommend.isPending ? 'Computing…' : 'Run Recommendations'}
          </Button>
        }
      />

      <section aria-label="Opportunity summary">
        <div className="grid gap-4 sm:grid-cols-2 md:grid-cols-4">
          <Card className="p-6 feature-card-sage">
            <div className="flex items-start gap-3">
              <TrendingUp className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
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
              <TrendingUp className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Potentially Suitable
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {items.filter((o) => o.outcome === 'POTENTIALLY_SUITABLE').length}
                </p>
              </div>
            </div>
          </Card>
          <Card className="p-6 feature-card-cyan">
            <div className="flex items-start gap-3">
              <TrendingUp className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Conditionally Suitable
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {items.filter((o) => o.outcome === 'CONDITIONALLY_SUITABLE').length}
                </p>
              </div>
            </div>
          </Card>
          <Card className="p-6 feature-card-sage">
            <div className="flex items-start gap-3">
              <TrendingUp className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Pending Review
                </p>
                <p className="font-display text-2xl font-medium text-circuit-text">
                  {items.filter((o) => o.review_status === 'PENDING' || o.review_status === 'REQUIRES_REVIEW').length}
                </p>
              </div>
            </div>
          </Card>
        </div>
      </section>

      <section aria-label="Recovery opportunities">
        <div className="flex items-center justify-between gap-2 mb-4">
          <div className="space-y-1">
            <p className="eyebrow">Opportunities</p>
            <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
          </div>
        </div>
        {items.length === 0 ? (
          <EmptyState compact icon={TrendingUp} title="No recovery opportunities" description="Material-to-application recommendations will appear here once computed." />
        ) : (
          <div className="overflow-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-circuit-border text-xs text-circuit-secondary uppercase tracking-[0.14em]">
                  <th className="pb-3 pr-4 text-left font-mono">Material</th>
                  <th className="pb-3 pr-4 text-left font-mono">Application</th>
                  <th className="pb-3 pr-4 text-left font-mono">Outcome</th>
                  <th className="pb-3 pr-4 text-left font-mono">Score</th>
                  <th className="pb-3 pr-4 text-left font-mono">Review</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-circuit-border/60">
                {items.map((o) => (
                  <tr key={o.id} className="text-circuit-text">
                    <td className="py-3 pr-4 font-mono text-xs">{o.material_profile_id.slice(0, 8)}…</td>
                    <td className="py-3 pr-4 font-mono text-xs">{o.application_name}</td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      <span className={cn('rounded-lg border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', outcomeTone(o.outcome))}>
                        {o.outcome.replace(/_/g, ' ')}
                      </span>
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      {o.suitability_score != null ? (o.suitability_score * 100).toFixed(0) + '%' : '—'}
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      <span className={cn('rounded-lg border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', reviewTone(o.review_status))}>
                        {o.review_status}
                      </span>
                      {(o.review_status === 'PENDING' || o.review_status === 'REQUIRES_REVIEW') && (
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => void reviewOpportunity.mutate({ opportunityId: o.id, input: { review_status: 'APPROVED', reviewer_notes: null } })}
                          disabled={reviewOpportunity.isPending}
                        >
                          Approve
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section aria-label="Processing requirements">
        <div className="space-y-1">
          <p className="eyebrow">Processing Requirements</p>
          <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
        </div>
        {requirementItems.length === 0 ? (
          <p className="text-sm text-circuit-secondary">No processing requirements defined.</p>
        ) : (
          <ul className="divide-y divide-circuit-border/60">
            {requirementItems.map((r) => (
              <li key={r.id} className="py-3">
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">{r.requirement_type}</p>
                    <p className="text-sm text-circuit-text">{r.description}</p>
                  </div>
                  <span className={cn('rounded-lg border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', r.is_required ? 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss' : 'border-circuit-border bg-circuit-surface text-circuit-secondary')}>
                    {r.is_required ? 'Required' : 'Optional'}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </PageContainer>
  );
}

function outcomeTone(outcome: string) {
  const map: Record<string, string> = {
    POTENTIALLY_SUITABLE: 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss',
    CONDITIONALLY_SUITABLE: 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning',
    INSUFFICIENT_INFORMATION: 'border-circuit-border bg-circuit-surface text-circuit-secondary',
    TECHNICALLY_UNSUITABLE: 'border-circuit-error/30 bg-circuit-error/10 text-circuit-error',
    REGULATORY_REVIEW_REQUIRED: 'border-circuit-error bg-circuit-error/20 text-white',
  };
  return map[outcome] ?? map.INSUFFICIENT_INFORMATION;
}

function reviewTone(status: string) {
  const map: Record<string, string> = {
    PENDING: 'border-circuit-info/30 bg-circuit-info/10 text-circuit-text',
    APPROVED: 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss',
    REJECTED: 'border-circuit-error/30 bg-circuit-error/10 text-circuit-error',
    REQUIRES_REVIEW: 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning',
  };
  return map[status] ?? map.PENDING;
}
