import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { useAuthStore } from '@/stores/authStore';
import { useGrantsForDocument } from '@/hooks/useGovernance';

export function EvidenceAccessPage() {
  const user = useAuthStore((state) => state.user);
  const exampleDocumentId = '00000000-0000-0000-0000-000000000000';

  const { data: grants, isPending } = useGrantsForDocument(exampleDocumentId);

  if (!user) return null;
  if (isPending) {
    return (
      <div className="flex items-center justify-center h-64 text-circuit-secondary">
        Loading access grants…
      </div>
    );
  }

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Administration"
        title="Evidence Access Grants"
        description={
          "Control access to confidential documents. Grant time-bound access to specific parties for specific transactions. Revoke access at any time."
        }
      />

      <Card className="p-5 sm:p-6">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="text-base font-semibold text-circuit-text">
              Document Access Grants
            </h3>
            <p className="mt-1 text-xs text-circuit-muted">
              Access grants for document {exampleDocumentId}
            </p>
          </div>
        </div>

        <div className="mt-4 overflow-hidden rounded-lg border border-circuit-border/70">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-circuit-border/70 text-xs text-circuit-secondary uppercase tracking-wider">
                <th className="pb-3 pr-4">Grantee Organisation</th>
                <th className="pb-3 pr-4">Grantee User</th>
                <th className="pb-3 pr-4">Transaction</th>
                <th className="pb-3 pr-4">Expires</th>
                <th className="pb-3 pr-4">Actions</th>
              </tr>
            </thead>
            <tbody>
              {(grants ?? []).map((grant) => (
                <tr
                  key={grant.id}
                  className="border-b border-circuit-border/70"
                >
                  <td className="py-3 pr-4">
                    <p className="text-circuit-text font-mono text-xs">
                      {grant.grantee_organisation_id}
                    </p>
                  </td>
                  <td className="py-3 pr-4 text-circuit-muted">
                    {grant.grantee_user_id ?? 'All users in org'}
                  </td>
                  <td className="py-3 pr-4 text-circuit-muted">
                    {grant.transaction_id ?? 'N/A'}
                  </td>
                  <td className="py-3 pr-4 text-circuit-muted">
                    {grant.expires_at}
                  </td>
                  <td className="py-3 pr-4">
                    <Button
                      variant="danger"
                      size="sm"
                      onClick={() => {}}
                      disabled
                    >
                      Revoke (coming soon)
                    </Button>
                  </td>
                </tr>
              ))}
              {(grants?.length ?? 0) === 0 && (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-circuit-secondary">
                    No access grants for this document.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="mt-6">
          <p className="text-xs text-circuit-secondary">
            Private laboratory reports, exact addresses, and contact information
            are not exposed by default. Access requires an explicit grant.
          </p>
        </div>
      </Card>
    </PageContainer>
  );
}
