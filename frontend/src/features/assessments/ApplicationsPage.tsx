import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Building2 } from 'lucide-react';
import { applicationSuitabilityService } from '@/features/application-suitability/api.service';
import { DataTable } from '@/components/workspace/DataTable';
import { FilterBar } from '@/components/workspace/FilterBar';
import { StatusBadge } from '@/components/common/StatusBadge';
import { LoadingState } from '@/components/common/LoadingState';
import { ErrorState } from '@/components/common/ErrorState';

export function ApplicationsPage() {
  const [search, setSearch] = useState('');

  const appsQuery = useQuery({
    queryKey: ['assessments', 'applications', search],
    queryFn: () =>
      applicationSuitabilityService.listApplications({
        search: search.trim() || undefined,
      }),
    staleTime: 15_000,
  });

  const applications = appsQuery.data ?? [];

  if (appsQuery.isPending) {
    return <LoadingState label="Loading application registry…" className="py-8" />;
  }

  if (appsQuery.isError) {
    return (
      <ErrorState
        title="Unable to load applications"
        message={appsQuery.error?.message ?? 'An unexpected error occurred.'}
        onRetry={() => appsQuery.refetch()}
      />
    );
  }

  return (
    <div className="space-y-4">
      <FilterBar
        search={search}
        onSearchChange={setSearch}
        searchPlaceholder="Search industrial applications…"
        onReset={() => setSearch('')}
      />
      <DataTable
        columns={[
          {
            key: 'application_code',
            label: 'Code',
            sortable: true,
            render: (_v, row) => (
              <span className="font-mono text-xs font-medium text-circuit-cyan-dark">
                {row.application_code}
              </span>
            ),
          },
          { key: 'preferred_name', label: 'Application', sortable: true },
          { key: 'industrial_sector', label: 'Sector', sortable: true },
          {
            key: 'scope',
            label: 'Scope',
            render: (_v, row) => (
              <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-muted">
                {row.scope}
              </span>
            ),
          },
          {
            key: 'is_active',
            label: 'Status',
            render: (_v, row) => (
              <StatusBadge status={row.is_active ? 'ACTIVE' : 'ARCHIVED'} />
            ),
          },
        ]}
        data={applications}
        getRowKey={(row) => row.id}
        emptyIcon={Building2}
        emptyTitle="No industrial applications registered"
        emptyDescription="Industrial applications define the technical requirements used to assess material suitability."
      />
    </div>
  );
}
