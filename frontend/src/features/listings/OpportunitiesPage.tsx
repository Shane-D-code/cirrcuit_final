import { Shield } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { usePredictiveOpportunities } from '@/features/intelligence';

export function OpportunitiesPage() {
  const { data: items, isPending, isError } = usePredictiveOpportunities({ limit: 50 });

  if (isPending) {
    return <PageContainer><LoadingState label="Loading opportunities…" className="py-16" /></PageContainer>;
  }

  return (
    <PageContainer className="space-y-8">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Exchange"
        accent="pink"
        title="Opportunities"
        description="Opportunity status, available scores, and readiness fields returned by the exchange API."
      />
      {isError && <Card role="alert" className="p-4 text-circuit-error">Opportunities could not be loaded.</Card>}
      <Card className="p-5 text-sm text-circuit-secondary">
        Predictive match ranking is unavailable until real candidate matches can be sent to the ranking endpoint.
      </Card>
      {!isError && (!items || items.length === 0) ? (
        <EmptyState compact icon={Shield} title="No opportunities" description="No exchange opportunities are available for this organisation." />
      ) : items && items.length > 0 ? (
        <div className="overflow-auto">
          <table className="w-full text-sm">
            <thead><tr className="border-b border-circuit-border text-xs text-circuit-secondary uppercase tracking-[0.14em]">
              <th className="pb-3 pr-4 text-left">Opportunity</th>
              <th className="pb-3 pr-4 text-left">Type</th>
              <th className="pb-3 pr-4 text-left">Status</th>
              <th className="pb-3 pr-4 text-left">Combined score</th>
              <th className="pb-3 pr-4 text-left">Confidence</th>
              <th className="pb-3 pr-4 text-left">Regulatory readiness</th>
              <th className="pb-3 pr-4 text-left">Details</th>
            </tr></thead>
            <tbody className="divide-y divide-circuit-border/60">
              {items.map((item) => <tr key={item.opportunity_id}>
                <td className="py-3 pr-4">{item.title}</td>
                <td className="py-3 pr-4">{item.opportunity_type}</td>
                <td className="py-3 pr-4">{item.opportunity_status}</td>
                <td className="py-3 pr-4 font-mono">{item.combined_score == null ? 'Not available' : item.combined_score.toFixed(3)}</td>
                <td className="py-3 pr-4 font-mono">{item.confidence_score == null ? 'Not available' : item.confidence_score.toFixed(3)}</td>
                <td className="py-3 pr-4">{item.regulatory_readiness ?? 'Not available'}</td>
                <td className="py-3 pr-4"><Link className="underline" to={`/exchange/opportunities/${item.opportunity_id}`}>Open</Link></td>
              </tr>)}
            </tbody>
          </table>
        </div>
      ) : null}
    </PageContainer>
  );
}
