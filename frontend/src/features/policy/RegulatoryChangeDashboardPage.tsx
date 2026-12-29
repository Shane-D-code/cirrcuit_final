import { useEffect, useState } from 'react';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { policyService } from './api.service';
import type { PolicyChangeEvent } from '@/types/policy';

export function RegulatoryChangeDashboardPage() {
  const [events, setEvents] = useState<PolicyChangeEvent[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    policyService
      .listChangeEvents({ limit: 100 })
      .then((data) => setEvents(data))
      .finally(() => setLoading(false));
  }, []);

  const CLASS_BADGES: Record<string, string> = {
    CONFIRMED_IMPACT: 'bg-circuit-error-light text-circuit-error',
    POTENTIAL_IMPACT: 'bg-circuit-amber-light text-circuit-amber-dark',
    REQUIRES_REVIEW: 'bg-circuit-amber-light text-circuit-amber-dark',
    NO_IDENTIFIED_IMPACT: 'bg-circuit-sage-light text-circuit-sage-dark',
  };

  if (loading) {
    return <div className="flex h-full items-center justify-center">Loading…</div>;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Policy Intelligence"
        accent="amber"
        title="Regulatory Change Dashboard"
        description={
          "Monitor regulatory updates, compare versions and understand their " +
          "potential effects on obligations and industrial workflows."
        }
      />

      {events.length === 0 ? (
        <EmptyState
          title="No regulatory changes detected"
          description="No change events have been recorded yet."
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="pb-3 font-medium text-gray-500">Change Type</th>
                <th className="pb-3 font-medium text-gray-500">Title</th>
                <th className="pb-3 font-medium text-gray-500">Impact</th>
                <th className="pb-3 font-medium text-gray-500">Review</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {events.map((e) => (
                <tr key={e.id} className="hover:bg-gray-50">
                  <td className="py-3">{e.change_type}</td>
                  <td className="py-3">{e.title}</td>
                  <td className="py-3">
                    <Badge className={CLASS_BADGES[e.impact_classification] || ''}>
                      {e.impact_classification}
                    </Badge>
                  </td>
                  <td className="py-3">{e.review_status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
