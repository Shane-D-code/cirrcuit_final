import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { useAuthStore } from '@/stores/authStore';
import { useVerificationQueue } from '@/hooks/useGovernance';

export function VerificationQueuePage() {
  const user = useAuthStore((state) => state.user);
  const { data: queue, isPending } = useVerificationQueue();
  const isAdmin = user?.role === 'ADMIN';

  if (isPending) {
    return (
      <div className="flex items-center justify-center h-64 text-circuit-secondary">
        Loading verification queue…
      </div>
    );
  }

  const statusBadge = (status: string) => {
    switch (status) {
      case 'SUBMITTED': return <Badge variant="neutral">Submitted</Badge>;
      case 'UNDER_REVIEW': return <Badge variant="neutral">Under Review</Badge>;
      case 'VERIFIED': return <Badge variant="emerald">Verified</Badge>;
      case 'REJECTED': return <Badge variant="danger">Rejected</Badge>;
      case 'SUSPENDED': return <Badge variant="danger">Suspended</Badge>;
      case 'DRAFT': return <Badge variant="neutral">Draft</Badge>;
      default: return <Badge variant="neutral">{status}</Badge>;
    }
  };

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Administration"
        title="Verification Queue"
        description={
          "Review organisation verification submissions. Only platform operators can approve or reject verification requests."
        }
      />

      {!isAdmin ? (
        <Card className="p-6 text-center">
          <h3 className="text-base font-semibold text-circuit-text">
            Platform operator access required
          </h3>
          <p className="mt-1 text-xs text-circuit-secondary">
            Verification queue access is restricted to organisation administrators.
          </p>
        </Card>
      ) : (
        <Card className="p-5 sm:p-6">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h3 className="text-base font-semibold text-circuit-text">
                Organisations Awaiting Review
              </h3>
              <p className="mt-1 text-xs text-circuit-muted">
                {queue?.length ?? 0} submission(s)
              </p>
            </div>
          </div>

          <div className="mt-4 overflow-hidden rounded-lg border border-circuit-border/70">
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="border-b border-circuit-border/70 text-xs text-circuit-secondary uppercase tracking-wider">
                  <th className="pb-3 pr-4">Organisation</th>
                  <th className="pb-3 pr-4">Status</th>
                  <th className="pb-3 pr-4">Actions</th>
                </tr>
              </thead>
              <tbody>
                {(queue ?? []).map((org) => (
                  <tr
                    key={org.id}
                    className="border-b border-circuit-border/70"
                  >
                    <td className="py-3 pr-4">
                      <p className="text-circuit-text">{org.id}</p>
                    </td>
                    <td className="py-3 pr-4">
                      {statusBadge(org.verification_status)}
                    </td>
                    <td className="py-3 pr-4">
                      {org.verification_status === 'SUBMITTED' ? (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => {}}
                          disabled
                        >
                          Review (coming soon)
                        </Button>
                      ) : null}
                    </td>
                  </tr>
                ))}
                {(queue?.length ?? 0) === 0 && (
                  <tr>
                    <td colSpan={3} className="py-8 text-center text-circuit-secondary">
                      No organisations awaiting review.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </PageContainer>
  );
}
