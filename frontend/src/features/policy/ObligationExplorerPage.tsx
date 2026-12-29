import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { policyService } from './api.service';
import type { PolicyObligation } from '@/types/policy';

export function ObligationExplorerPage() {
  const [obligations, setObligations] = useState<PolicyObligation[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  const STATUS_CLASSES: Record<string, string> = {
    DRAFT: 'bg-gray-100 text-gray-800',
    EXTRACTION_PENDING: 'bg-blue-100 text-blue-800',
    UNDER_REVIEW: 'bg-yellow-100 text-yellow-800',
    APPROVED: 'bg-green-100 text-green-800',
    ACTIVE: 'bg-emerald-100 text-emerald-800',
    SUPERSEDED: 'bg-purple-100 text-purple-800',
    WITHDRAWN: 'bg-red-100 text-red-800',
    EXPIRED: 'bg-orange-100 text-orange-800',
    REJECTED: 'bg-red-100 text-red-800',
  };

  useEffect(() => {
    policyService
      .listObligations({ limit: 100 })
      .then((data) => setObligations(data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="flex h-full items-center justify-center">Loading obligations…</div>;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Policy Intelligence"
        title="Obligation Explorer"
        description={
          "Structured regulatory obligations derived from verified policy clauses. " +
          "Obligations are not created automatically; each requires human review and approval."
        }
        actions={
          <Button onClick={() => navigate('/policy/obligations/new')}>Create Obligation</Button>
        }
      />

      {obligations.length === 0 ? (
        <EmptyState
          title="No obligations yet"
          description="Create your first regulatory obligation from a verified policy clause."
          action={
            <Button onClick={() => navigate('/policy/obligations/new')}>Create Obligation</Button>
          }
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="pb-3 font-medium text-gray-500">Obligation ID</th>
                <th className="pb-3 font-medium text-gray-500">Title</th>
                <th className="pb-3 font-medium text-gray-500">Category</th>
                <th className="pb-3 font-medium text-gray-500">Severity</th>
                <th className="pb-3 font-medium text-gray-500">State</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {obligations.map((o) => (
                <tr
                  key={o.id}
                  onClick={() => navigate(`/policy/obligations/${o.id}`)}
                  className="cursor-pointer hover:bg-gray-50 transition-colors"
                >
                  <td className="py-3 font-mono">{o.obligation_id}</td>
                  <td className="py-3">{o.title}</td>
                  <td className="py-3 capitalize">{o.obligation_category}</td>
                  <td className="py-3">
                    <Badge>{o.severity_classification}</Badge>
                  </td>
                  <td className="py-3">
                    <Badge className={STATUS_CLASSES[o.approval_state] || ''}>
                      {o.approval_state}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
