import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { useAuthStore } from '@/stores/authStore';
import { usePermits } from '@/hooks/useGovernance';

export function PermitDirectoryPage() {
  const user = useAuthStore((state) => state.user);
  const { data: permits, isPending } = usePermits(
    user?.organisation_id ?? ''
  );

  if (!user) return null;
  if (isPending) {
    return (
      <div className="flex items-center justify-center h-64 text-circuit-secondary">
        Loading permits…
      </div>
    );
  }

  const statusBadge = (status: string) => {
    switch (status) {
      case 'APPROVED': return <Badge variant="emerald">Approved</Badge>;
      case 'PENDING': return <Badge variant="neutral">Pending</Badge>;
      case 'UNDER_REVIEW': return <Badge variant="neutral">Under Review</Badge>;
      case 'REJECTED': return <Badge variant="danger">Rejected</Badge>;
      case 'EXPIRED': return <Badge variant="danger">Expired</Badge>;
      default: return <Badge variant="neutral">{status}</Badge>;
    }
  };

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Administration"
        title="Permits"
        description={
          "Manage facility permits, track expiry dates, and review permit status. Expired permits block applicable operations."
        }
      />

      <Card className="p-5 sm:p-6">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="text-base font-semibold text-circuit-text">
              Organisation Permits
            </h3>
            <p className="mt-1 text-xs text-circuit-muted">
              {permits?.length ?? 0} permit(s)
            </p>
          </div>
          <Button
            onClick={() => {}}
            disabled
            variant="outline"
            size="sm"
          >
            Add permit (coming soon)
          </Button>
        </div>

        <div className="mt-4 overflow-hidden rounded-lg border border-circuit-border/70">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-circuit-border/70 text-xs text-circuit-secondary uppercase tracking-wider">
                <th className="pb-3 pr-4">Reference</th>
                <th className="pb-3 pr-4">Type</th>
                <th className="pb-3 pr-4">Status</th>
                <th className="pb-3 pr-4">Expiry</th>
              </tr>
            </thead>
            <tbody>
              {(permits ?? []).map((permit) => (
                <tr
                  key={permit.id}
                  className="border-b border-circuit-border/70"
                >
                  <td className="py-3 pr-4">
                    <p className="text-circuit-text font-mono text-xs">
                      {permit.permit_reference}
                    </p>
                  </td>
                  <td className="py-3 pr-4 text-circuit-muted">
                    {permit.permit_type}
                  </td>
                  <td className="py-3 pr-4">
                    {statusBadge(permit.review_status)}
                  </td>
                  <td className="py-3 pr-4 text-circuit-muted">
                    {permit.expiry_date}
                  </td>
                </tr>
              ))}
              {(permits?.length ?? 0) === 0 && (
                <tr>
                  <td colSpan={4} className="py-8 text-center text-circuit-secondary">
                    No permits found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </PageContainer>
  );
}
