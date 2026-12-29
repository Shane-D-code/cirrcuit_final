import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { useAuthStore } from '@/stores/authStore';
import { useMemberships, useRevokeMembership } from '@/hooks/useGovernance';

export function MembershipDirectoryPage() {
  const user = useAuthStore((state) => state.user);
  const { data: memberships, isPending } = useMemberships(
    user?.organisation_id ?? ''
  );
  const revokeMembership = useRevokeMembership();

  if (!user) return null;
  if (isPending) {
    return (
      <div className="flex items-center justify-center h-64 text-circuit-secondary">
        Loading memberships…
      </div>
    );
  }

  const statusBadge = (status: string) => {
    switch (status) {
      case 'ACTIVE': return <Badge variant="emerald">Active</Badge>;
      case 'PENDING': return <Badge variant="neutral">Pending</Badge>;
      case 'SUSPENDED': return <Badge variant="neutral">Suspended</Badge>;
      case 'REVOKED': return <Badge variant="danger">Revoked</Badge>;
      case 'EXPIRED': return <Badge variant="danger">Expired</Badge>;
      default: return <Badge variant="neutral">{status}</Badge>;
    }
  };

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Administration"
        title="Memberships"
        description={
          "Manage organisation memberships. Users can belong to multiple organisations; each membership carries a role and status."
        }
      />

      <Card className="p-5 sm:p-6">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="text-base font-semibold text-circuit-text">
              Organisation Memberships
            </h3>
            <p className="mt-1 text-xs text-circuit-muted">
              {memberships?.length ?? 0} membership(s)
            </p>
          </div>
        </div>

        <div className="mt-4 overflow-hidden rounded-lg border border-circuit-border/70">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-circuit-border/70 text-xs text-circuit-secondary uppercase tracking-wider">
                <th className="pb-3 pr-4">User</th>
                <th className="pb-3 pr-4">Role</th>
                <th className="pb-3 pr-4">Status</th>
                <th className="pb-3 pr-4">Actions</th>
              </tr>
            </thead>
            <tbody>
              {(memberships ?? []).map((membership) => (
                <tr
                  key={membership.id}
                  className="border-b border-circuit-border/70"
                >
                  <td className="py-3 pr-4">
                    <p className="text-circuit-text">{membership.user_id}</p>
                  </td>
                  <td className="py-3 pr-4">
                    <Badge variant="neutral">{membership.role}</Badge>
                  </td>
                  <td className="py-3 pr-4">
                    {statusBadge(membership.status)}
                  </td>
                  <td className="py-3 pr-4">
                    {membership.status === 'ACTIVE' ? (
                      <Button
                        variant="danger"
                        size="sm"
                        onClick={() => revokeMembership.mutate(membership.id)}
                        disabled={revokeMembership.isPending}
                      >
                        Revoke
                      </Button>
                    ) : null}
                  </td>
                </tr>
              ))}
              {(memberships?.length ?? 0) === 0 && (
                <tr>
                  <td colSpan={4} className="py-8 text-center text-circuit-secondary">
                    No memberships found.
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
