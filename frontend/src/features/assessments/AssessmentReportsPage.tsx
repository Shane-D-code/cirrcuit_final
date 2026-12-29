import { useQuery } from '@tanstack/react-query';
import { FileText, RefreshCw } from 'lucide-react';
import { reportsService } from '@/features/reports/api.service';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { formatDateTime } from '@/utils/format';

export function AssessmentReportsPage() {
  const reportsQuery = useQuery({
    queryKey: ['reports', 'list'],
    queryFn: async () => {
      const response = await reportsService.listReports();
      return response.items ?? [];
    },
    staleTime: 15_000,
  });

  const reports = reportsQuery.data ?? [];

  const columns = [
    { key: 'title', label: 'Report title' },
    { key: 'status', label: 'Status' },
    { key: 'generated_at', label: 'Generated at' },
    { key: 'report_version', label: 'Version' },
  ];

  if (reportsQuery.isPending) {
    return <LoadingState label="Loading reports…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Assessment reports
              </h3>
            </div>
            <p className="mt-0.5 text-sm text-circuit-text">
              {reports.length} report{reports.length !== 1 ? 's' : ''} generated
            </p>
          </div>
          <button
            onClick={() => reportsQuery.refetch()}
            className="flex items-center gap-1 rounded-md border border-circuit-border bg-circuit-card px-3 py-1.5 text-xs font-mono text-circuit-secondary transition-colors hover:bg-circuit-surface"
          >
            <RefreshCw className="h-3 w-3" aria-hidden="true" />
          </button>
        </div>
        <div className="overflow-auto">
          <DataTable
            columns={columns.map((c) => ({
              ...c,
              render: c.key === 'title'
                ? (_v: unknown, row: { title: string | null }) =>
                  <span className="text-sm font-medium text-circuit-text truncate max-w-[200px]">
                    {row.title || 'Untitled report'}
                  </span>
                : c.key === 'status'
                ? (_v: unknown, row: { status: string }) => (
                    <Badge
                      variant={
                        row.status === 'GENERATED'
                          ? 'green'
                          : row.status === 'FAILED'
                          ? 'error'
                          : 'neutral'
                      }
                      className="text-[10px]"
                    >
                      {row.status}
                    </Badge>
                  )
                : c.key === 'generated_at'
                ? (_v: unknown, row: { generated_at: string | null }) =>
                  <span className="text-sm font-mono text-circuit-text">
                    {formatDateTime(row.generated_at)}
                  </span>
                : c.key === 'report_version'
                ? (_v: unknown, row: { report_version: number }) =>
                  <span className="text-sm font-mono text-circuit-text">
                    v{row.report_version}
                  </span>
                : undefined,
            }))}
            data={reports}
            getRowKey={(row) => row.id}
            emptyIcon={FileText}
            emptyTitle="No reports generated"
            emptyDescription="Generate an assessment report from the New Assessment workspace."
          />
        </div>
      </Card>

      {reports.length === 0 && (
        <Card className="p-6 text-center">
          <EmptyState
            compact
            icon={FileText}
            title="No reports generated"
            description="Assessment reports are produced after a suitability assessment is completed."
          />
        </Card>
      )}
    </div>
  );
}
