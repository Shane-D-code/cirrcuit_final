import { Shield, Database, BarChart3, Clock, RefreshCw } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import {
  useModels,
  useDatasets,
  useEvaluations,
  usePredictionRecords,
  useDriftRecords,
  useReferenceModelOptIn,
} from '@/features/intelligence';
import { cn } from '@/utils/cn';

export function ModelGovernancePage() {
  const {
    data: models,
    isPending: modelsPending,
    isError: modelsError,
  } = useModels();
  const {
    data: datasets,
    isPending: datasetsPending,
    isError: datasetsError,
  } = useDatasets();
  const {
    data: evaluations,
    isPending: evaluationsPending,
    isError: evaluationsError,
  } = useEvaluations();
  const {
    data: predictionRecords,
    isPending: predictionsPending,
    isError: predictionsError,
  } = usePredictionRecords();
  const {
    data: driftRecords,
    isPending: driftPending,
    isError: driftError,
  } = useDriftRecords();
  const referenceOptIn = useReferenceModelOptIn();

  const isLoading = modelsPending || datasetsPending || evaluationsPending || predictionsPending || driftPending;

  const modelItems = models ?? [];
  const datasetItems = datasets ?? [];
  const evaluationItems = evaluations ?? [];
  const predictionItems = predictionRecords?.items ?? [];
  const driftItems = driftRecords ?? [];

  if (isLoading) {
    return (
      <PageContainer>
        <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Model & Data Governance" title="Loading Governance Data" />
        <LoadingState label="Loading governance records…" className="py-16" />
      </PageContainer>
    );
  }

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Model & Data Governance"
        title="Model Governance"
        description={
          "Model registry, dataset versions, evaluation results, prediction records, and drift monitoring. Restricted to organisation administrators — internal ML engineering controls are not exposed to ordinary marketplace users."
        }
      />

      {(modelsError || datasetsError || evaluationsError || predictionsError || driftError) && (
        <Card role="alert" className="p-4 border border-circuit-error/30 text-circuit-error">
          One or more governance endpoints failed to load.
        </Card>
      )}

      <section aria-label="Model registry">
        <div className="flex items-center justify-between gap-2 mb-4">
          <div className="space-y-1">
            <p className="eyebrow">Model Registry</p>
            <span className="teal-rule" aria-hidden="true" />
          </div>
        </div>
        {modelItems.length === 0 ? (
          <EmptyState compact icon={Shield} title="No models registered" description="No ML models are registered in the governance registry." />
        ) : (
          <div className="overflow-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-circuit-border text-xs text-circuit-muted uppercase tracking-wider">
                  <th className="pb-3 pr-4 text-left">Name</th>
                  <th className="pb-3 pr-4 text-left">Version</th>
                  <th className="pb-3 pr-4 text-left">Type</th>
                  <th className="pb-3 pr-4 text-left">Status</th>
                  <th className="pb-3 pr-4 text-left">Tenant opt-in</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-circuit-border/60">
                {modelItems.map((m) => (
                  <tr key={m.model_id} className="text-circuit-text">
                    <td className="py-3 pr-4 font-mono text-xs">{m.model_name}</td>
                    <td className="py-3 pr-4 font-mono text-xs">{m.model_version}</td>
                    <td className="py-3 pr-4 font-mono text-xs">{m.model_type}</td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      <span className={cn('rounded border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', modelStatusTone(m.deployment_status))}>
                        {m.deployment_status}
                      </span>
                    </td>
                    <td className="py-3 pr-4">
                      {m.organisation_id === null && m.model_type === 'regressor' && m.deployment_status === 'approved' && m.approval_status === 'approved' ? (
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={referenceOptIn.isPending}
                          onClick={() => void referenceOptIn.mutate({ modelId: m.model_id, enabled: !m.enabled })}
                        >
                          {m.enabled ? 'Disable for tenant' : 'Opt in to version'}
                        </Button>
                      ) : m.organisation_id === null ? 'Approval required' : 'Private to organisation'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section aria-label="Dataset versions">
        <div className="flex items-center justify-between gap-2 mb-4">
          <div className="space-y-1">
            <p className="eyebrow">Dataset Versions</p>
            <span className="teal-rule" aria-hidden="true" />
          </div>
        </div>
        {datasetItems.length === 0 ? (
          <EmptyState compact icon={Database} title="No datasets" description="No dataset versions are registered." />
        ) : (
          <div className="overflow-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-circuit-border text-xs text-circuit-muted uppercase tracking-wider">
                  <th className="pb-3 pr-4 text-left">Name</th>
                  <th className="pb-3 pr-4 text-left">Version</th>
                  <th className="pb-3 pr-4 text-left">Records</th>
                  <th className="pb-3 pr-4 text-left">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-circuit-border/60">
                {datasetItems.map((d) => (
                  <tr key={d.id} className="text-circuit-text">
                    <td className="py-3 pr-4 font-mono text-xs">{d.name}</td>
                    <td className="py-3 pr-4 font-mono text-xs">{d.version}</td>
                    <td className="py-3 pr-4 font-mono text-xs">{d.record_count ?? '—'}</td>
                    <td className="py-3 pr-4 font-mono text-xs text-circuit-muted">{d.created_at ? d.created_at.slice(0, 10) : 'Not available'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section aria-label="Evaluation results">
        <div className="flex items-center justify-between gap-2 mb-4">
          <div className="space-y-1">
            <p className="eyebrow">Evaluation Results</p>
            <span className="teal-rule" aria-hidden="true" />
          </div>
        </div>
        {evaluationItems.length === 0 ? (
          <EmptyState compact icon={BarChart3} title="No evaluations" description="No model evaluation results are recorded." />
        ) : (
          <div className="overflow-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-circuit-border text-xs text-circuit-muted uppercase tracking-wider">
                  <th className="pb-3 pr-4 text-left">Model</th>
                  <th className="pb-3 pr-4 text-left">Dataset</th>
                  <th className="pb-3 pr-4 text-left">Metrics</th>
                  <th className="pb-3 pr-4 text-left">Evaluated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-circuit-border/60">
                {evaluationItems.map((e) => (
                  <tr key={e.evaluation_id} className="text-circuit-text">
                    <td className="py-3 pr-4 font-mono text-xs">{e.model_id.slice(0, 8)}…</td>
                    <td className="py-3 pr-4 font-mono text-xs">{e.dataset_version_id ? `${e.dataset_version_id.slice(0, 8)}…` : 'Not available'}</td>
                    <td className="py-3 pr-4 font-mono text-xs">{JSON.stringify(e.metrics)}</td>
                    <td className="py-3 pr-4 font-mono text-xs text-circuit-muted">{e.created_at.slice(0, 10)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section aria-label="Prediction records and drift">
        <div className="grid gap-6 lg:grid-cols-2">
          <Card className="p-5">
            <div className="space-y-1">
              <p className="eyebrow">Prediction Records</p>
              <span className="teal-rule" aria-hidden="true" />
            </div>
            {predictionItems.length === 0 ? (
              <EmptyState compact icon={Clock} title="No prediction records" description="No ML prediction records are stored." />
            ) : (
              <p className="text-sm text-circuit-muted">
                {predictionItems.length} prediction record{predictionItems.length === 1 ? '' : 's'} stored.
              </p>
            )}
          </Card>
          <Card className="p-5">
            <div className="space-y-1">
              <p className="eyebrow">Data Drift</p>
              <span className="teal-rule" aria-hidden="true" />
            </div>
            {driftItems.length === 0 ? (
              <EmptyState compact icon={RefreshCw} title="No drift records" description="No data drift has been detected." />
            ) : (
              <ul className="divide-y divide-circuit-border">
                {driftItems.map((d) => (
                  <li key={d.id} className="py-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-muted">Drift Detection</p>
                        <p className="text-sm text-circuit-text">{d.severity}{d.resolved ? ' · resolved' : ''}</p>
                      </div>
                      <span className={cn('rounded border px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em]', d.severity === 'high' || d.severity === 'critical' ? 'border-circuit-error/30 bg-circuit-error/10 text-circuit-error' : 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss')}>
                        {d.drift_score.toFixed(3)} / {d.drift_threshold.toFixed(3)}
                      </span>
                    </div>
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

function modelStatusTone(status: string) {
  const map: Record<string, string> = {
    DEVELOPMENT: 'border-circuit-border bg-circuit-surface text-circuit-muted',
    EXPERIMENTAL: 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning',
    APPROVED: 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss',
    DEPLOYED: 'border-circuit-moss bg-circuit-moss/20 text-circuit-text',
    RETIRED: 'border-circuit-border bg-circuit-surface text-circuit-muted',
  };
  return map[status] ?? map.DEVELOPMENT;
}
