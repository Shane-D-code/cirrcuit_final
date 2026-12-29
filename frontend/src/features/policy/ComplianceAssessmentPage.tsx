import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { policyService } from './api.service';
import type { ComplianceAssessment } from '@/types/policy';

export function ComplianceAssessmentPage() {
  const [assessments, setAssessments] = useState<ComplianceAssessment[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  const STATUS_CLASSES: Record<string, string> = {
    NOT_ASSESSED: 'bg-gray-100 text-gray-800',
    EVIDENCE_REQUIRED: 'bg-yellow-100 text-yellow-800',
    UNDER_REVIEW: 'bg-blue-100 text-blue-800',
    REQUIREMENTS_SATISFIED: 'bg-green-100 text-green-800',
    REQUIREMENTS_NOT_SATISFIED: 'bg-red-100 text-red-800',
    INDETERMINATE: 'bg-orange-100 text-orange-800',
    EXPIRED: 'bg-purple-100 text-purple-800',
    SUPERSEDED: 'bg-purple-100 text-purple-800',
  };

  useEffect(() => {
    policyService
      .listAssessments({ limit: 100 })
      .then((data) => setAssessments(data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="flex h-full items-center justify-center">Loading assessments…</div>;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Policy Intelligence"
        title="Compliance Assessment Workspace"
        description={
          "Immutable compliance assessments that evaluate applicable obligations against evidence. " +
          "Each assessment is a point-in-time snapshot and is never overwritten."
        }
        actions={
          <Button onClick={() => navigate('/policy/compliance-assessments/new')}>
            New Assessment
          </Button>
        }
      />

      {assessments.length === 0 ? (
        <EmptyState
          title="No assessments yet"
          description="Create your first compliance assessment to evaluate regulatory obligations."
          action={
            <Button onClick={() => navigate('/policy/compliance-assessments/new')}>
              New Assessment
            </Button>
          }
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="pb-3 font-medium text-gray-500">Assessment ID</th>
                <th className="pb-3 font-medium text-gray-500">Status</th>
                <th className="pb-3 font-medium text-gray-500">Applicable</th>
                <th className="pb-3 font-medium text-gray-500">Non-Applicable</th>
                <th className="pb-3 font-medium text-gray-500">Assessed At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {assessments.map((a) => (
                <tr
                  key={a.id}
                  onClick={() => navigate(`/policy/compliance-assessments/${a.id}`)}
                  className="cursor-pointer hover:bg-gray-50 transition-colors"
                >
                  <td className="py-3 font-mono">{a.assessment_id}</td>
                  <td className="py-3">
                    <Badge className={STATUS_CLASSES[a.status] || ''}>
                      {a.status}
                    </Badge>
                  </td>
                  <td className="py-3">{a.applicable_obligation_ids.length}</td>
                  <td className="py-3">{a.non_applicable_obligation_ids.length}</td>
                  <td className="py-3">{a.assessed_at ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
