import { useParams } from 'react-router-dom';
import { Shield } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { usePredictiveOpportunity } from '@/features/intelligence';

export function OpportunityDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { data, isPending, isError } = usePredictiveOpportunity(id ?? null);

  if (isPending) return <PageContainer><LoadingState label="Loading opportunity…" className="py-16" /></PageContainer>;

  return (
    <PageContainer className="space-y-6">
      <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Exchange" title={data?.title ?? 'Opportunity detail'} />
      {isError ? (
        <Card role="alert" className="p-5 text-circuit-error">Opportunity detail could not be loaded.</Card>
      ) : !data ? (
        <EmptyState compact icon={Shield} title="Opportunity not found" description="No opportunity matches this ID." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          <Card className="p-5 space-y-3">
            <h2 className="eyebrow">Opportunity</h2>
            <p className="text-sm">{data.description ?? 'Not available'}</p>
            <Field label="Type" value={data.opportunity_type} />
            <Field label="Status" value={data.opportunity_status} />
            <Field label="Material concept" value={data.material_concept_id} />
            <Field label="Regulatory readiness" value={data.regulatory_readiness} />
            <Field label="Fulfilment feasibility" value={data.fulfilment_feasibility} />
          </Card>
          <Card className="p-5 space-y-3">
            <h2 className="eyebrow">Scores and provenance</h2>
            <Field label="Deterministic score" value={data.deterministic_score?.toFixed(3)} />
            <Field label="Predictive score" value={data.predictive_score?.toFixed(3)} />
            <Field label="Combined score" value={data.combined_score?.toFixed(3)} />
            <Field label="Confidence" value={data.confidence_score?.toFixed(3)} />
            <Field label="Model version" value={data.model_version} />
            <Field label="Explanation" value={data.explanation} />
          </Card>
          <Card className="p-5 space-y-3 md:col-span-2">
            <h2 className="eyebrow">Listings and quantity</h2>
            <Field label="Supply listing ID" value={data.supply_listing_id} />
            <Field label="Demand listing ID" value={data.demand_listing_id} />
            <Field label="Estimated quantity" value={data.estimated_quantity == null ? null : `${data.estimated_quantity} ${data.quantity_unit ?? ''}`.trim()} />
            <Field label="Estimated delivered cost" value={data.estimated_delivered_cost == null ? null : `${data.estimated_delivered_cost} ${data.cost_currency ?? ''}`.trim()} />
            <Field label="Geographic scope" value={data.geographic_scope} />
          </Card>
        </div>
      )}
    </PageContainer>
  );
}

function Field({ label, value }: { label: string; value: string | number | null | undefined }) {
  return <p className="text-sm"><span className="text-circuit-secondary">{label}: </span>{value ?? 'Not available'}</p>;
}
