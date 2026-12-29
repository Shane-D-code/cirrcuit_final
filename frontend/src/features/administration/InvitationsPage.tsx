import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { useAuthStore } from '@/stores/authStore';
import { useInvitations, useRevokeInvitation } from '@/hooks/useGovernance';

export function InvitationsPage() {
  const user = useAuthStore((state) => state.user);
  const { data: invitations, isPending } = useInvitations(
    user?.organisation_id ?? ''
  );
  const revokeInvitation = useRevokeInvitation();

  if (!user) return null;
  if (isPending) {
    return (
      <div className="flex items-center justify-center h-64 text-circuit-secondary">
        Loading invitations…
      </div>
    );
  }

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Administration"
        title="Invitations"
        description={
          "Invite users to join your organisation. Invitations are time-bound and can be revoked before acceptance."
        }
      />

      <Card className="p-5 sm:p-6">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="text-base font-semibold text-circuit-text">
              Pending Invitations
            </h3>
            <p className="mt-1 text-xs text-circuit-muted">
              {invitations?.length ?? 0} invitation(s)
            </p>
          </div>
        </div>

        <div className="mt-4 overflow-hidden rounded-lg border border-circuit-border/70">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-circuit-border/70 text-xs text-circuit-secondary uppercase tracking-wider">
                <th className="pb-3 pr-4">Email</th>
                <th className="pb-3 pr-4">Role</th>
                <th className="pb-3 pr-4">Expires</th>
                <th className="pb-3 pr-4">Actions</th>
              </tr>
            </thead>
            <tbody>
              {(invitations ?? []).map((invitation) => (
                <tr
                  key={invitation.id}
                  className="border-b border-circuit-border/70"
                >
                  <td className="py-3 pr-4">
                    <p className="text-circuit-text">{invitation.email}</p>
                  </td>
                  <td className="py-3 pr-4">
                    <Badge variant="neutral">{invitation.role}</Badge>
                  </td>
                  <td className="py-3 pr-4 text-circuit-muted">
                    {invitation.expires_at}
                  </td>
                  <td className="py-3 pr-4">
                    {invitation.accepted_at === null ? (
                      <Button
                        variant="danger"
                        size="sm"
                        onClick={() => revokeInvitation.mutate(invitation.id)}
                        disabled={revokeInvitation.isPending}
                      >
                        Revoke
                      </Button>
                    ) : null}
                  </td>
                </tr>
              ))}
              {(invitations?.length ?? 0) === 0 && (
                <tr>
                  <td colSpan={4} className="py-8 text-center text-circuit-secondary">
                    No pending invitations.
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
