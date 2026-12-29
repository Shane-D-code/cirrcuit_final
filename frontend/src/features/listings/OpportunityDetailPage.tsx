import { useParams } from 'react-router-dom';
import { Shield, CreditCard, AlertTriangle, FileText } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { DeterministicVsPredictedBadge, PredictionConfidence } from '@/components/ui/PredictionConfidence';
import { usePredictiveOpportunity, useConversionPrediction, useFulfilmentRisk } from '@/features/intelligence';
import { cn } from '@/utils/cn';

export function OpportunityDetailPage() {
  const { id } = useParams<{ id: string }>();
  const opportunityId = id ?? '';

  const {
    data: opportunity,
    isPending: opportunityPending,
  } = usePredictiveOpportunity(opportunityId ? opportunityId : null);
  const {
    data: conversion,
    isPending: conversionPending,
  } = useConversionPrediction(opportunityId);
  const {
    data: risk,
    isPending: riskPending,
  } = useFulfilmentRisk({ entityType: 'order', entityId: opportunityId });

  const isLoading = opportunityPending || conversionPending || riskPending;

  if (!opportunityId) {
    return (
      <PageContainer>
        <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Exchange" title="Opportunity Not Found" />
        <Card className="p-8 text-center">
          <Shield className="mx-auto h-8 w-8 text-circuit-faint" aria-hidden="true" />
          <h2 className="mt-3 text-base font-semibold text-coastal-ink">Opportunity not specified</h2>
        </Card>
      </PageContainer>
    );
  }

  if (isLoading) {
    return (
      <PageContainer>
        <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Exchange" title="Loading Opportunity" />
        <LoadingState label="Loading opportunity detail…" className="py-16" />
      </PageContainer>
    );
  }

  if (!opportunity) {
    return (
      <PageContainer>
        <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Exchange" title="Opportunity Not Found" />
        <Card className="p-8 text-center">
          <Shield className="mx-auto h-8 w-8 text-circuit-faint" aria-hidden="true" />
          <h2 className="mt-3 text-base font-semibold text-coastal-ink">Opportunity not found</h2>
          <p className="mt-1 text-sm text-coastal-muted">No opportunity matches this ID.</p>
        </Card>
      </PageContainer>
    );
  }

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Exchange"
        title="Opportunity Detail"
        description={
          "Supply and demand, material information, quality, suitability, regulatory readiness, location, predicted ranking explanation, and available actions for this opportunity."
        }
        meta={opportunity.id.slice(0, 8)}
      />

      <section aria-label="Opportunity summary">
        <div className="grid gap-4 sm:grid-cols-2 md:grid-cols-4">
          <Card className="p-5">
            <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-coastal-muted">Deterministic Eligible</p>
            <p className="mt-1 font-mono text-2xl text-coastal-ink">
              {opportunity.deterministic_eligible ? 'Yes' : 'No'}
            </p>
          </Card>
          <Card className="p-5">
            <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-coastal-muted">Ranking Score</p>
            <p className="mt-1 font-mono text-2xl text-coastal-ink">
              {opportunity.ranking_score != null ? opportunity.ranking_score.toFixed(0) + '/100' : '—'}
            </p>
            <DeterministicVsPredictedBadge type={opportunity.data_sufficient ? 'predicted' : 'deterministic'} />
          </Card>
          <Card className="p-5">
            <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-coastal-muted">Delivered Cost</p>
            <p className="mt-1 font-mono text-2xl text-coastal-ink">
              {opportunity.delivered_cost_estimate != null ? opportunity.delivered_cost_estimate.toFixed(2) : '—'} {opportunity.currency ?? ''}
            </p>
          </Card>
          <Card className="p-5">
            <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-coastal-muted">Fulfilment Risk</p>
            <p className="mt-1 font-mono text-2xl text-coastal-ink">
              {opportunity.fulfilment_risk ?? '—'}
            </p>
          </Card>
        </div>
      </section>

      <section aria-label="Supply & Demand">
        <div className="grid gap-4 sm:grid-cols-2">
          <Card className="p-5">
            <div className="space-y-1">
              <p className="eyebrow">Supply Listing</p>
              <span className="teal-rule" aria-hidden="true" />
            </div>
            <p className="font-mono text-xs text-coastal-muted">ID</p>
            <p className="text-sm text-coastal-ink">{opportunity.supply_listing_id.slice(0, 8)}…</p>
            <p className="mt-2 font-mono text-xs text-coastal-muted">Demand Listing</p>
            <p className="text-sm text-coastal-ink">{opportunity.demand_listing_id.slice(0, 8)}…</p>
            <p className="mt-2 font-mono text-xs text-coastal-muted">Material</p>
            <p className="text-sm text-coastal-ink">{opportunity.material_concept_id}</p>
          </Card>
          <Card className="p-5">
            <div className="space-y-1">
              <p className="eyebrow">Location & Distance</p>
              <span className="teal-rule" aria-hidden="true" />
            </div>
            <p className="font-mono text-xs text-coastal-muted">Location</p>
            <p className="text-sm text-coastal-ink">{opportunity.location ?? '—'}</p>
            <p className="mt-2 font-mono text-xs text-coastal-muted">Distance</p>
            <p className="text-sm text-coastal-ink">
              {opportunity.distance_km != null ? opportunity.distance_km.toFixed(0) + ' km' : '—'}
            </p>
          </Card>
        </div>
      </section>

      <section aria-label="Predictive details">
        <div className="grid gap-4 sm:grid-cols-3">
          <Card className="p-5">
            <div className="space-y-1">
              <p className="eyebrow">Ranking Explanation</p>
              <span className="teal-rule" aria-hidden="true" />
            </div>
            <p className="text-sm text-coastal-muted">
              {opportunity.ranking_explanation ?? 'Deterministic ranking based on suitability and eligibility. Model-based ranking not available — insufficient historical data.'}
            </p>
            {opportunity.feature_contributions && Object.keys(opportunity.feature_contributions).length > 0 && (
              <div className="mt-3 space-y-1">
                {Object.entries(opportunity.feature_contributions).map(([key, value]) => (
                  <div key={key} className="flex items-center justify-between gap-2 text-xs">
                    <span className="text-coastal-muted">{key.replace(/_/g, ' ')}</span>
                    <span className="font-mono text-coastal-ink">{value.toFixed(3)}</span>
                  </div>
                ))}
              </div>
            )}
            {!opportunity.data_sufficient && (
              <p className="mt-2 text-[10px] text-circuit-warning">
                Baseline estimate — not a trained model prediction
              </p>
            )}
          </Card>
          <Card className="p-5">
            <div className="space-y-1">
              <p className="eyebrow">Conversion Prediction</p>
              <span className="teal-rule" aria-hidden="true" />
            </div>
            {conversion ? (
              <div className="space-y-2">
                <p className="font-mono text-xs text-coastal-muted">Probability</p>
                <p className="text-sm text-coastal-ink">
                  {conversion.conversion_probability != null ? (conversion.conversion_probability * 100).toFixed(0) + '%' : '—'}
                </p>
                <PredictionConfidence confidence={conversion.conversion_probability} dataSufficient={conversion.data_sufficient} isTrained={Boolean(conversion.model_version)} />
              </div>
            ) : (
              <EmptyState compact title="No conversion data" description="No conversion prediction available for this opportunity." />
            )}
          </Card>
          <Card className="p-5">
            <div className="space-y-1">
              <p className="eyebrow">Fulfilment Risk</p>
              <span className="teal-rule" aria-hidden="true" />
            </div>
            {risk ? (
              <div className="space-y-2">
                <p className="font-mono text-xs text-coastal-muted">Risk Level</p>
                <p className={`text-sm font-medium ${riskTone(risk.risk_level)}`}>
                  {risk.risk_level}
                </p>
                <PredictionConfidence confidence={risk.risk_level === 'high' ? 0.9 : risk.risk_level === 'medium' ? 0.6 : 0.3} dataSufficient={risk.data_sufficient} isTrained={false} />
              </div>
            ) : (
              <EmptyState compact title="No risk data" description="No fulfilment risk assessment available." />
            )}
          </Card>
        </div>
      </section>

      <section aria-label="Regulatory readiness">
        <Card className="p-5">
          <div className="space-y-1">
            <p className="eyebrow">Regulatory Readiness</p>
            <span className="teal-rule" aria-hidden="true" />
          </div>
          <div className="mt-2 flex items-center gap-4">
            <span className="text-[10px] font-medium text-coastal-muted">Status</span>
            <span className={cn('rounded border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', opportunity.regulatory_readiness === 'ready' ? 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss' : opportunity.regulatory_readiness === 'pending' ? 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning' : 'border-coastal-line bg-coastal-card text-coastal-muted')}>
              {opportunity.regulatory_readiness ?? '—'}
            </span>
          </div>
          <p className="mt-2 text-[10px] text-coastal-muted">
            Regulatory readiness indicates whether the material-application pathway meets governing standards. Requirements may still need review.
          </p>
        </Card>
      </section>

      <section aria-label="Available actions">
        <div className="grid gap-3 sm:grid-cols-4">
          <Button size="sm" variant="primary" onClick={() => {}}>
            <CreditCard className="h-4 w-4 mr-1.5" aria-hidden="true" />
            Create Quote
          </Button>
          <Button size="sm" variant="secondary" onClick={() => {}}>
            <FileText className="h-4 w-4 mr-1.5" aria-hidden="true" />
            Request Offer
          </Button>
          <Button size="sm" variant="ghost" onClick={() => {}}>
            <Shield className="h-4 w-4 mr-1.5" aria-hidden="true" />
            Save Match
          </Button>
          <Button size="sm" variant="outline" onClick={() => {}}>
            <AlertTriangle className="h-4 w-4 mr-1.5" aria-hidden="true" />
            Review Risk
          </Button>
        </div>
      </section>

      {!opportunity.data_sufficient && (
        <Card className="p-5 rounded border border-circuit-warning/30 bg-circuit-warning/10">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-circuit-warning" aria-hidden="true" />
            <span className="text-sm text-circuit-warning">
              This opportunity is ranked with a baseline estimate due to insufficient historical exchange data. It is not a trained model prediction and should not be treated as a guaranteed outcome.
            </span>
          </div>
        </Card>
      )}
    </PageContainer>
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
