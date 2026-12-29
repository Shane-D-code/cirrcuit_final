import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, Plus, ClipboardList } from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { PageContainer } from '@/components/layout/PageContainer';
import { standardsService } from './api.service';
import {
  GOVERNANCE_STATE_LABELS,
  GOVERNANCE_STATE_TONES,
} from '@/types/standards';
import { getApiError } from '@/utils/apiError';

export function StandardDetailPage() {
  const navigate = useNavigate();
  const { standardId } = useParams<{ standardId: string }>();

  const [editionSearch, setEditionSearch] = useState('');

  const standardQuery = useQuery({
    queryKey: ['standards', 'detail', standardId],
    queryFn: async () => {
      if (!standardId) throw new Error('Missing standard ID');
      return standardsService.getStandard(standardId);
    },
    enabled: Boolean(standardId),
  });

  const editionsQuery = useQuery({
    queryKey: ['standards', 'editions', standardId],
    queryFn: async () => {
      if (!standardId) throw new Error('Missing standard ID');
      return standardsService.listEditions(standardId);
    },
    enabled: Boolean(standardId),
  });

  const standard = standardQuery.data;
  const editions = editionsQuery.data ?? [];

  if (!standardId) return null;

  if (standardQuery.isLoading) {
    return (
      <PageContainer className="p-6">
        <Card className="p-6">
          <div className="flex items-center justify-center py-10 text-circuit-muted">
            Loading standard…
          </div>
        </Card>
      </PageContainer>
    );
  }

  if (standardQuery.error) {
    return (
      <PageContainer>
        <Alert variant="error" title="Unable to load standard">
          {getApiError(standardQuery.error).message}
        </Alert>
      </PageContainer>
    );
  }

  if (!standard) return null;

  return (
    <PageContainer className="space-y-6">
      <section className="relative overflow-hidden rounded-2xl border border-circuit-border bg-gradient-to-br from-[#0a2017] via-circuit-surface to-[#07110d] p-5 shadow-panel sm:p-7">
        <div className="pointer-events-none absolute inset-0 surface-grid opacity-30" />
        <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/standards')}
            >
              <ArrowLeft className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
              Back to library
            </Button>
            <h1 className="mt-1 text-sm font-semibold text-circuit-text tracking-tight">
              {standard.standard_id}
            </h1>
            <p className="mt-1 text-xs text-circuit-muted">{standard.title}</p>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <Badge variant={GOVERNANCE_STATE_TONES[standard.status] ?? 'neutral'}>
              {GOVERNANCE_STATE_LABELS[standard.status]}
            </Badge>
            <Badge
              variant={
                standard.verification_status === 'verified'
                  ? 'emerald'
                  : 'neutral'
              }
            >
              Source: {standard.verification_status}
            </Badge>
          </div>
        </div>
      </section>

      <div className="grid gap-6 md:grid-cols-12">
        <div className="md:col-span-4 lg:col-span-3">
          <Card className="overflow-hidden">
            <div className="border-b border-circuit-border px-4 py-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-faint">
                Standard
              </h3>
            </div>
            <div className="px-4 py-4 space-y-3 text-xs">
              <div className="space-y-1">
                <dt className="text-circuit-faint">Identifier</dt>
                <dd className="font-mono text-circuit-text break-all">
                  {standard.standard_id}
                </dd>
              </div>
              <div className="space-y-1">
                <dt className="text-circuit-faint">Title</dt>
                <dd className="text-circuit-text">{standard.title}</dd>
              </div>
              <div className="space-y-1">
                <dt className="text-circuit-faint">Publisher</dt>
                <dd className="text-circuit-muted">
                  {standard.publisher ?? '—'}
                </dd>
              </div>
              <div className="space-y-1">
                <dt className="text-circuit-faint">Jurisdiction</dt>
                <dd className="text-circuit-muted">
                  {standard.jurisdiction ?? '—'}
                </dd>
              </div>
              <div className="space-y-1">
                <dt className="text-circuit-faint">Industry</dt>
                <dd className="text-circuit-muted">
                  {standard.industry ?? '—'}
                </dd>
              </div>
              <div className="space-y-1">
                <dt className="text-circuit-faint">Material category</dt>
                <dd className="text-circuit-muted">
                  {standard.material_category ?? '—'}
                </dd>
              </div>
              <div className="space-y-1">
                <dt className="text-circuit-faint">Application category</dt>
                <dd className="text-circuit-muted">
                  {standard.application_category ?? '—'}
                </dd>
              </div>
              <div className="space-y-1">
                <dt className="text-circuit-faint">Scope</dt>
                <dd className="text-circuit-muted">
                  {standard.is_global_reference ? 'Global reference' : 'Organisation'}
                </dd>
              </div>
              <div className="space-y-1">
                <dt className="text-circuit-faint">Organisation</dt>
                <dd className="text-circuit-muted font-mono">
                  {standard.organisation_id ?? '—'}
                </dd>
              </div>
              {standard.source_reference && (
                <div className="space-y-1">
                  <dt className="text-circuit-faint">Source reference</dt>
                  <dd className="text-circuit-muted break-all text-[10px]">
                    {standard.source_reference}
                  </dd>
                </div>
              )}
            </div>
          </Card>

          <Card className="mt-4">
            <div className="border-b border-circuit-border px-4 py-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-faint">
                Governance
              </h3>
            </div>
            <div className="px-4 py-4 text-[10px] text-circuit-muted">
              Status{' '}
              <Badge
                variant={GOVERNANCE_STATE_TONES[standard.status] ?? 'neutral'}
              >
                {GOVERNANCE_STATE_LABELS[standard.status]}
              </Badge>
              <br />
              Governance transitions (DRAFT → … → PUBLISHED) and source
              verification are restricted to authorised reviewers and are
              available through the standards API.
            </div>
          </Card>
        </div>

        <div className="md:col-span-8 lg:col-span-9">
          <Card className="overflow-hidden">
            <div className="border-b border-circuit-border px-4 py-3">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-faint">
                  Editions
                </h3>
                <div className="flex items-center gap-2">
                  <Input
                    id="edition-search"
                    label="Search editions"
                    value={editionSearch}
                    onChange={(e) => setEditionSearch(e.target.value)}
                    placeholder="Filter editions…"
                    className="w-48 text-xs"
                  />
                  <Button
                    size="sm"
                    onClick={() => navigate(`/standards/${standardId}/editions/new`)}
                  >
                    <Plus className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
                    Add edition
                  </Button>
                </div>
              </div>
            </div>
            <div className="px-4 py-3">
              {editionsQuery.isLoading ? (
                <div className="h-8 animate-pulse rounded bg-circuit-raised/40" />
              ) : editionsQuery.error ? (
                <Alert variant="error">{getApiError(editionsQuery.error).message}</Alert>
              ) : editions.length === 0 ? (
                <div className="text-center py-6 text-circuit-muted text-xs">
                  No editions yet. Add an edition to begin versioning this
                  standard.
                </div>
              ) : (
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-circuit-border/60 text-left text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
                      <th className="pb-2 font-medium">Edition</th>
                      <th className="pb-2 font-medium">Status</th>
                      <th className="pb-2 font-medium text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-circuit-border/50">
                    {editions
                      .filter((e) =>
                        !editionSearch ||
                        e.edition.toLowerCase().includes(editionSearch.toLowerCase())
                      )
                      .map((edition) => (
                        <tr key={edition.id}>
                          <td className="py-2 font-mono text-circuit-text">
                            {edition.edition}
                          </td>
                          <td className="py-2">
                            <Badge
                              variant={
                                GOVERNANCE_STATE_TONES[edition.status] ?? 'neutral'
                              }
                            >
                              {GOVERNANCE_STATE_LABELS[edition.status]}
                            </Badge>
                          </td>
                          <td className="py-2 text-right">
                            <Button
                              size="sm"
                              variant="secondary"
                              onClick={() =>
                                navigate(
                                  `/standards/${standardId}/editions/${edition.id}`
                                )
                              }
                            >
                              <ClipboardList className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
                              Open
                            </Button>
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              )}
            </div>
          </Card>
        </div>
      </div>
    </PageContainer>
  );
}
