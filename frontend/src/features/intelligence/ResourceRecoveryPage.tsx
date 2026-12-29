import { useState } from 'react';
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
    isError: opportunitiesError,
  } = useRecoveryOpportunities({ limit: 20 });
  const {
    data: processingRequirements,
    isPending: requirementsPending,
    isError: requirementsError,
  } = useProcessingRequirements({ limit: 20 });
  const recommend = useRecommendMaterialToApplication();
  const reviewOpportunity = useReviewOpportunity();
  const [materialProfileId, setMaterialProfileId] = useState('');

  const isLoading = opportunitiesPending || requirementsPending;

  if (isLoading) {
    return (
      <PageContainer>
        <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Resource Recovery Intelligence" title="Loading Opportunities" />
        <LoadingState label="Loading recovery opportunities…" className="py-16" />
      </PageContainer>
    );
  }

  const items = opportunities ?? [];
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
          <div className="flex items-center gap-2">
            <input
              aria-label="Material profile ID for recommendations"
              className="rounded border border-circuit-border bg-circuit-surface px-3 py-2 text-sm"
              value={materialProfileId}
              onChange={(event) => setMaterialProfileId(event.target.value)}
              placeholder="Material profile ID"
            />
            <Button
              size="sm"
              variant="outline"
              onClick={() => void recommend.mutate({ material_profile_id: materialProfileId.trim(), persist: true })}
              disabled={recommend.isPending || !materialProfileId.trim()}
            >
              {recommend.isPending ? 'Computing…' : 'Run Recommendations'}
            </Button>
          </div>
        }
      />

      {(opportunitiesError || requirementsError) && (
        <Card className="p-4 border border-circuit-error/30 text-circuit-error">
          Recovery intelligence could not be loaded. Try again in a moment.
        </Card>
      )}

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
                  {items.filter((o) => o.technical_assessment === 'POTENTIALLY_SUITABLE').length}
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
                  {items.filter((o) => o.technical_assessment === 'CONDITIONALLY_SUITABLE').length}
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
                  {items.filter((o) => o.opportunity_status.toLowerCase().includes('review')).length}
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
                  <th className="pb-3 pr-4 text-left font-mono">Assessment</th>
                  <th className="pb-3 pr-4 text-left font-mono">Score</th>
                  <th className="pb-3 pr-4 text-left font-mono">Review</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-circuit-border/60">
                {items.map((o) => (
                  <tr key={o.opportunity_id} className="text-circuit-text">
                    <td className="py-3 pr-4 font-mono text-xs">{o.material_profile_id.slice(0, 8)}…</td>
                    <td className="py-3 pr-4 font-mono text-xs">{o.target_application_name ?? 'Not available'}</td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      <span className={cn('rounded-lg border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', outcomeTone(o.technical_assessment ?? ''))}>
                        {o.technical_assessment?.replace(/_/g, ' ') ?? 'Not available'}
                      </span>
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      {o.confidence_score != null ? o.confidence_score.toFixed(3) : 'Not available'}
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      <span className={cn('rounded-lg border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', reviewTone(o.opportunity_status))}>
                        {o.opportunity_status}
                      </span>
                      {o.opportunity_status.toLowerCase().includes('review') && (
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => void reviewOpportunity.mutate({ opportunityId: o.opportunity_id, input: { review_status: 'APPROVED', review_notes: null } })}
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
              <li key={r.requirement_id} className="py-3">
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">{r.processing_category}</p>
                    <p className="text-sm text-circuit-text">{r.technical_rationale ?? 'Not available'}</p>
                  </div>
                  <span className={cn('rounded-lg border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', reviewTone(r.review_status))}>
                    {r.review_status}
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
