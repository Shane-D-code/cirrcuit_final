import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { policyService } from './api.service';
import type { ApplicabilityRule } from '@/types/policy';

export function ApplicabilityRulesPage() {
  const [rules, setRules] = useState<ApplicabilityRule[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    policyService
      .listApplicabilityRules({ limit: 100 })
      .then((data) => setRules(data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="flex h-full items-center justify-center">Loading rules…</div>;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Policy Intelligence"
        title="Applicability Rules Workspace"
        description={
          "Deterministic rules that decide whether an obligation applies to an organisation, " +
          "facility, material or industrial activity. Rules are versioned and require human approval."
        }
        actions={
          <Button onClick={() => navigate('/policy/applicability-rules/new')}>Create Rule</Button>
        }
      />

      {rules.length === 0 ? (
        <EmptyState
          title="No applicability rules yet"
          description="Create your first rule to define when obligations apply."
          action={
            <Button onClick={() => navigate('/policy/applicability-rules/new')}>Create Rule</Button>
          }
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="pb-3 font-medium text-gray-500">Rule ID</th>
                <th className="pb-3 font-medium text-gray-500">Title</th>
                <th className="pb-3 font-medium text-gray-500">Obligation</th>
                <th className="pb-3 font-medium text-gray-500">Logic</th>
                <th className="pb-3 font-medium text-gray-500">Active</th>
                <th className="pb-3 font-medium text-gray-500">State</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {rules.map((r) => (
                <tr
                  key={r.id}
                  onClick={() => navigate(`/policy/applicability-rules/${r.id}`)}
                  className="cursor-pointer hover:bg-gray-50 transition-colors"
                >
                  <td className="py-3 font-mono">{r.rule_id}</td>
                  <td className="py-3">{r.title}</td>
                  <td className="py-3">{r.obligation_id ?? '—'}</td>
                  <td className="py-3">{r.rule_logic}</td>
                  <td className="py-3">
                    <Badge>{r.is_active ? 'Yes' : 'No'}</Badge>
                  </td>
                  <td className="py-3">
                    <Badge>{r.approval_state}</Badge>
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
