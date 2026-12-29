import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Download, FileText, RefreshCw } from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { PageContainer } from '@/components/layout/PageContainer';
import { reportsService } from './api.service';
import type { AssessmentReport } from '@/types/report';
import {
  REPORT_STATUS_LABELS,
  REPORT_STATUS_TONES,
} from '@/types/report';
import { getApiError } from '@/utils/apiError';
import { materialIntelligenceService } from '@/features/material-intelligence/api.service';
import {
  applicationSuitabilityService,
} from '@/features/application-suitability/api.service';

export function ReportsPage() {
  const queryClient = useQueryClient();
  const [generateError, setGenerateError] = useState<string | null>(null);
  const [downloadError, setDownloadError] = useState<string | null>(null);
  const [generateTitle, setGenerateTitle] = useState('');
  const [generateProfileId, setGenerateProfileId] = useState<string>('');
  const [generateApplicationId, setGenerateApplicationId] = useState<string>('');
  const [isGenerating, setIsGenerating] = useState(false);

  const profilesQuery = useQuery({
    queryKey: ['reports', 'profiles'],
    queryFn: () => materialIntelligenceService.listProfiles(),
    enabled: true,
  });

  const applicationsQuery = useQuery({
    queryKey: ['reports', 'applications'],
    queryFn: () => applicationSuitabilityService.listApplications(),
    enabled: true,
  });

  const reportsQuery = useQuery({
    queryKey: ['reports', 'list'],
    queryFn: async () => {
      const response = await reportsService.listReports();
      return response;
    },
    staleTime: 0,
  });

  const profiles = profilesQuery.data?.items ?? [];
  const applications = applicationsQuery.data ?? [];
  const reports: AssessmentReport[] = reportsQuery.data?.items ?? [];

  const handleGenerate = async (event: React.FormEvent) => {
    event.preventDefault();
    setGenerateError(null);
    if (!generateProfileId || !generateApplicationId) {
      setGenerateError('Select a material profile and an application.');
      return;
    }
    setIsGenerating(true);
    try {
      await reportsService.generateReport({
        material_profile_id: generateProfileId,
        application_id: generateApplicationId,
        title: generateTitle || null,
      });
      setGenerateTitle('');
      setGenerateProfileId('');
      setGenerateApplicationId('');
      void queryClient.invalidateQueries({ queryKey: ['reports', 'list'] });
    } catch (error) {
      setGenerateError(getApiError(error).message);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleDownload = (reportId: string, fileName: string) => {
    setDownloadError(null);
    reportsService
      .downloadReport(reportId)
      .then((blob) => {
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement('a');
        anchor.href = url;
        anchor.download = fileName || 'report.pdf';
        document.body.appendChild(anchor);
        anchor.click();
        document.body.removeChild(anchor);
        URL.revokeObjectURL(url);
      })
      .catch((error) => {
        setDownloadError(getApiError(error).message);
      });
  };

  return (
    <PageContainer className="space-y-6">
      <section className="relative overflow-hidden rounded-2xl border border-circuit-border bg-gradient-to-br from-[#0a2017] via-circuit-surface to-[#07110d] p-5 shadow-panel sm:p-7">
        <div className="pointer-events-none absolute inset-0 surface-grid opacity-30" />
        <div className="relative flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 className="text-sm font-semibold text-circuit-text tracking-tight">
              Assessment reports
            </h2>
            <p className="text-xs text-circuit-muted">
              Generate decision-ready PDF reports from suitability assessments.
              Every report is traceable to its evidence, standards and rule
              versions.
            </p>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <Button onClick={() => void reportsQuery.refetch()}>
              <RefreshCw className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
              Refresh
            </Button>
          </div>
        </div>
      </section>

      {downloadError && (
        <Alert variant="error" title="Download failed">{downloadError}</Alert>
      )}

      <div className="grid gap-6 md:grid-cols-12">
        <div className="md:col-span-4 lg:col-span-3">
          <Card className="overflow-hidden">
            <div className="border-b border-circuit-border px-4 py-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-faint">
                Generate a report
              </h3>
            </div>
            <div className="px-4 py-4 space-y-3">
              {generateError && (
                <Alert variant="error">{generateError}</Alert>
              )}
              <form onSubmit={handleGenerate} className="space-y-3 noValidate">
                <div className="space-y-2">
                  <label className="text-xs font-medium text-circuit-muted">
                    Material profile
                  </label>
                  <select
                    value={generateProfileId}
                    onChange={(e) => setGenerateProfileId(e.target.value)}
                    className="w-full rounded-lg border border-circuit-border bg-circuit-surface px-3 py-2 text-xs focus:outline-none focus:ring-1 focus:ring-circuit-emerald"
                  >
                    <option value="">— Select a material profile —</option>
                    {profiles.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.profile_name} ({p.profile_type})
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-2">
                  <label className="text-xs font-medium text-circuit-muted">
                    Industrial application
                  </label>
                  <select
                    value={generateApplicationId}
                    onChange={(e) => setGenerateApplicationId(e.target.value)}
                    className="w-full rounded-lg border border-circuit-border bg-circuit-surface px-3 py-2 text-xs focus:outline-none focus:ring-1 focus:ring-circuit-emerald"
                  >
                    <option value="">— Select an application —</option>
                    {applications.map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.preferred_name} ({a.application_code})
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-2">
                  <Input
                    id="report-title"
                    label="Report title (optional)"
                    value={generateTitle}
                    onChange={(e) => setGenerateTitle(e.target.value)}
                    className="text-xs"
                  />
                </div>
                <Button
                  type="submit"
                  disabled={
                    !generateProfileId ||
                    !generateApplicationId ||
                    isGenerating
                  }
                  isLoading={isGenerating}
                >
                  {isGenerating ? 'Generating…' : 'Generate report'}
                </Button>
              </form>
              <p className="text-[10px] text-circuit-faint">
                A suitability assessment must exist for the selected profile and
                application before a report can be generated.
              </p>
            </div>
          </Card>
        </div>

        <div className="md:col-span-8 lg:col-span-9">
          {reportsQuery.isLoading ? (
            <Card className="p-6">
              <div className="flex items-center justify-center py-10 text-circuit-muted">
                Loading reports…
              </div>
            </Card>
          ) : reportsQuery.error ? (
            <Alert variant="error" title="Unable to load reports">
              {getApiError(reportsQuery.error).message}
            </Alert>
          ) : reports.length === 0 ? (
            <Card className="p-6">
              <div className="flex flex-col items-center justify-center py-10 text-center text-circuit-muted">
                <FileText className="mx-auto h-8 w-8 text-circuit-faint" aria-hidden="true" />
                <h3 className="mt-3 text-sm font-semibold text-circuit-text">
                  No reports yet
                </h3>
                <p className="mt-1 text-xs">
                  Generate your first assessment report from a suitability
                  assessment.
                </p>
              </div>
            </Card>
          ) : (
            <Card>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-circuit-border/60 text-left text-[11px] uppercase tracking-[0.14em] text-circuit-faint">
                      <th className="pb-3 font-medium w-40">Report</th>
                      <th className="pb-3 font-medium w-32">Material → Application</th>
                      <th className="pb-3 font-medium w-16">Status</th>
                      <th className="pb-3 font-medium w-20">Generated</th>
                      <th className="pb-3 font-medium text-right w-20">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-circuit-border/50">
                    {reports.map((report) => (
                      <tr
                        key={report.id}
                        className="hover:bg-circuit-overlay/30 transition-colors"
                      >
                        <td className="py-4">
                          <div className="min-w-0">
                            <span className="font-mono text-circuit-text">
                              {report.title}
                            </span>
                          </div>
                        </td>
                        <td className="py-4 text-circuit-muted text-xs">
                          {report.material_profile_id.slice(0, 8)}…
                          → {report.application_id.slice(0, 8)}…
                        </td>
                        <td className="py-4">
                          <Badge variant={REPORT_STATUS_TONES[report.status] ?? 'neutral'}>
                            {REPORT_STATUS_LABELS[report.status]}
                          </Badge>
                        </td>
                        <td className="py-4">
                          <span className="font-mono text-circuit-text text-xs">
                            {report.generated_at ?? '—'}
                          </span>
                        </td>
                        <td className="py-4 text-right">
                          {report.status === 'GENERATED' && report.storage_key ? (
                            <Button
                              size="sm"
                              variant="secondary"
                              onClick={() =>
                                handleDownload(
                                  report.id,
                                  (report.storage_key || '').split('/').pop() ??
                                    'report.pdf'
                                )
                              }
                            >
                              <Download className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
                              Download PDF
                            </Button>
                          ) : null}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {(reportsQuery.data?.total ?? 0) > 0 && (
                <div className="px-4 py-3 text-[10px] text-circuit-muted border-t border-circuit-border/50">
                  Showing {reports.length} of{' '}
                  {reportsQuery.data?.total ?? 0} report(s).
                </div>
              )}
            </Card>
          )}
        </div>
      </div>
    </PageContainer>
  );
}
