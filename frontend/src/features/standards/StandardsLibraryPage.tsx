import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Plus, FileText } from 'lucide-react';
import { standardsService } from './api.service';
import type { Standard } from '@/types/standards';
import { GOVERNANCE_STATE_LABELS } from '@/types/standards';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { SearchBar } from '@/components/workspace/SearchBar';

export function StandardsLibraryPage() {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState<string | null>(null);
  const [verificationStatus, setVerificationStatus] = useState<
    string | null
  >(null);

  const query = useQuery({
    queryKey: ['standards', 'library', search, status, verificationStatus],
    queryFn: async () => {
      const response = await standardsService.listStandards({
        search: search || undefined,
        status: status || undefined,
        verification_status: verificationStatus || undefined,
      });
      return response;
    },
    staleTime: 15_000,
  });

  const standards: Standard[] = query.data ?? [];

  if (query.isPending) {
    return <LoadingState label="Loading standards…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-4 md:grid-cols-12">
        <div className="md:col-span-3 lg:col-span-2">
          <Card className="overflow-hidden">
            <div className="border-b border-circuit-border/70 px-5 py-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Filters
              </h3>
            </div>
            <div className="p-5 space-y-4">
              <div className="space-y-2">
                <SearchBar
                  placeholder="Search standards…"
                  value={search}
                  onChange={setSearch}
                />
              </div>
              <div className="space-y-2">
                <label className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
                  Governance status
                </label>
                <select
                  value={status ?? ''}
                  onChange={(e) => setStatus(e.target.value || null)}
                  className="w-full rounded-md border border-circuit-border bg-circuit-card px-3 py-2 text-sm text-circuit-text focus:border-circuit-primary focus:outline-none focus:ring-1 focus:ring-circuit-primary"
                >
                  <option value="">All</option>
                  {Object.entries(GOVERNANCE_STATE_LABELS).map(([key, label]) => (
                    <option key={key} value={key}>
                      {label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <label className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
                  Verification
                </label>
                <select
                  value={verificationStatus ?? ''}
                  onChange={(e) => setVerificationStatus(e.target.value || null)}
                  className="w-full rounded-md border border-circuit-border bg-circuit-card px-3 py-2 text-sm text-circuit-text focus:border-circuit-primary focus:outline-none focus:ring-1 focus:ring-circuit-primary"
                >
                  <option value="">All</option>
                  <option value="verified">Verified</option>
                  <option value="unverified">Unverified</option>
                </select>
              </div>
            </div>
          </Card>
        </div>

        <div className="md:col-span-9 lg:col-span-10">
          <Card className="overflow-hidden flex flex-col h-full">
            <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <FileText className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                    Standards library
                  </h3>
                </div>
                <p className="mt-0.5 text-sm text-circuit-text">
                  {standards.length} standard{standards.length !== 1 ? 's' : ''}
                </p>
              </div>
              <Button onClick={() => navigate('/compliance/standards/new')} className="hidden sm:inline-flex">
                <Plus className="h-4 w-4 mr-2" aria-hidden="true" />
                Create standard
              </Button>
            </div>
            <div className="flex-1 overflow-auto">
              <DataTable
                columns={[
                  { key: 'standard_id', label: 'Standard ID' },
                  { key: 'title', label: 'Title' },
                  { key: 'publisher', label: 'Publisher' },
                  {
                    key: 'status',
                    label: 'Governance',
                    render: (_v, row) => (
                      <Badge
                        variant={
                          row.status === 'PUBLISHED'
                            ? 'green'
                            : row.status === 'DRAFT'
                            ? 'neutral'
                            : row.status === 'UNDER_REVIEW'
                            ? 'indigo'
                            : row.status === 'WITHDRAWN'
                            ? 'error'
                            : 'muted'
                        }
                        className="text-[10px]"
                      >
                        {GOVERNANCE_STATE_LABELS[row.status as keyof typeof GOVERNANCE_STATE_LABELS] ?? row.status}
                      </Badge>
                    ),
                  },
                  {
                    key: 'verification_status',
                    label: 'Verification',
                    render: (_v, row) => (
                      <Badge
                        variant={
                          row.verification_status === 'verified' ? 'green' : 'neutral'
                        }
                        className="text-[10px]"
                      >
                        {row.verification_status === 'verified'
                          ? 'Verified'
                          : 'Unverified — not authoritative'}
                      </Badge>
                    ),
                  },
                ]}
                data={standards}
                getRowKey={(row) => (row as { id: string }).id}
                onRowClick={(row) => navigate(`/compliance/standards/${(row as { id: string }).id}`)}
                emptyIcon={FileText}
                emptyTitle="No standards"
                emptyDescription="No standards match your filters. Create one or broaden your search."
              />
            </div>
          </Card>
        </div>
      </div>

      {standards.length === 0 && !query.isPending && (
        <Card className="p-6 text-center">
          <EmptyState
            compact
            icon={FileText}
            title="No standards"
            description="Add a governing standard to back your application requirements and suitability assessments."
            action={
              <Button onClick={() => navigate('/compliance/standards/new')}>
                Create standard
              </Button>
            }
          />
        </Card>
      )}
    </div>
  );
}
