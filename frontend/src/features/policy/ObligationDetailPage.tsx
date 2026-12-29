import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { policyService } from './api.service';
import type { PolicyObligation, ObligationReview } from '@/types/policy';

export function ObligationDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [obligation, setObligation] = useState<PolicyObligation | null>(null);
  const [reviews, setReviews] = useState<ObligationReview[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    Promise.all([
      policyService.getObligation(id),
      policyService.listObligationReviews(id),
    ]).then(
      ([obl, revs]) => {
        setObligation(obl);
        setReviews(revs);
      },
      () => setLoading(false),
    ).finally(() => setLoading(false));
  }, [id]);

  if (loading || !obligation) {
    return <div className="flex h-full items-center justify-center">Loading obligation…</div>;
  }

  const STATUS_CLASSES: Record<string, string> = {
    DRAFT: 'bg-circuit-surface text-circuit-muted',
    EXTRACTION_PENDING: 'bg-circuit-dusty-blue-light text-circuit-dusty-blue-dark',
    UNDER_REVIEW: 'bg-circuit-amber-light text-circuit-amber-dark',
    APPROVED: 'bg-circuit-sage-light text-circuit-sage-dark',
    ACTIVE: 'bg-circuit-sage-light text-circuit-sage-dark',
    SUPERSEDED: 'bg-circuit-surface text-circuit-muted',
    WITHDRAWN: 'bg-circuit-error-light text-circuit-error',
    EXPIRED: 'bg-circuit-amber-light text-circuit-amber-dark',
    REJECTED: 'bg-circuit-error-light text-circuit-error',
  };

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Policy Intelligence"
        title="Obligation Detail"
        description={
          `Regulatory obligation ${obligation.obligation_id} with full provenance and lifecycle state.`
        }
        actions={
          <div className="flex gap-2">
            <Button onClick={() => navigate('/policy/obligations')}>Back</Button>
            <Button
              onClick={() => navigate(`/policy/obligations/${id}/edit`)}
              disabled={obligation.approval_state !== 'DRAFT' && obligation.approval_state !== 'EXTRACTION_PENDING'}
            >
              Edit
            </Button>
          </div>
        }
      />

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <Card className="p-4">
          <div className="text-sm font-medium text-gray-500 mb-2">Identity</div>
          <div className="space-y-3">
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Obligation ID</span>
              <span className="font-mono text-sm">{obligation.obligation_id}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Title</span>
              <span className="text-sm">{obligation.title}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Category</span>
              <span className="text-sm capitalize">{obligation.obligation_category}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Severity</span>
              <Badge>{obligation.severity_classification}</Badge>
            </div>
          </div>
        </Card>

        <Card className="p-4">
          <div className="text-sm font-medium text-gray-500 mb-2">Lifecycle</div>
          <div className="space-y-3">
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Approval state</span>
              <Badge className={STATUS_CLASSES[obligation.approval_state] || ''}>
                {obligation.approval_state}
              </Badge>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Verification state</span>
              <Badge>{obligation.verification_state}</Badge>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Version</span>
              <span className="text-sm">{obligation.version}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Is active</span>
              <span className="text-sm">{obligation.is_active ? 'Yes' : 'No'}</span>
            </div>
          </div>
        </Card>

        <Card className="p-4">
          <div className="text-sm font-medium text-gray-500 mb-2">Source</div>
          <div className="space-y-3">
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Source clause</span>
              <span className="text-sm">{obligation.source_clause_id ?? '—'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Source document</span>
              <span className="text-sm">{obligation.source_document_id ?? '—'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Global reference</span>
              <span className="text-sm">{obligation.is_global_reference ? 'Yes' : 'No'}</span>
            </div>
          </div>
        </Card>
      </div>

      {obligation.description && (
        <Card className="p-4">
          <div className="text-sm font-medium text-gray-500 mb-2">Description</div>
          <div>{obligation.description}</div>
        </Card>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card className="p-4">
          <div className="text-sm font-medium text-gray-500 mb-2">Applicability</div>
          <div className="space-y-3">
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Organisation type</span>
              <span className="text-sm">{obligation.applicable_organisation_type ?? '—'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Facility type</span>
              <span className="text-sm">{obligation.applicable_facility_type ?? '—'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Material category</span>
              <span className="text-sm">{obligation.material_category_id ?? '—'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Intended application</span>
              <span className="text-sm">{obligation.intended_application ?? '—'}</span>
            </div>
          </div>
        </Card>

        <Card className="p-4">
          <div className="text-sm font-medium text-gray-500 mb-2">Evidence & Dates</div>
          <div className="space-y-3">
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Required evidence types</span>
              <span className="text-sm">
                {obligation.required_evidence_type_ids.length === 0 ? 'None specified' : obligation.required_evidence_type_ids.join(', ')}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Effective date</span>
              <span className="text-sm">{obligation.effective_date ?? '—'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Expiry date</span>
              <span className="text-sm">{obligation.expiry_date ?? '—'}</span>
            </div>
          </div>
        </Card>
      </div>

      <Card className="p-4">
        <div className="text-sm font-medium text-gray-500 mb-2">Review History</div>
        <div className="space-y-3">
          {reviews.length === 0 ? (
            <p className="text-sm text-gray-500">No review history.</p>
          ) : (
            reviews.map((r) => (
              <div key={r.id} className="border-b border-gray-100 pb-3 last:border-none">
                <div className="flex justify-between text-sm">
                  <span>{r.decision}</span>
                  <span className="text-gray-500">{r.created_at}</span>
                </div>
                {r.decision_reason && <p className="text-sm">{r.decision_reason}</p>}
              </div>
            ))
          )}
        </div>
      </Card>
    </div>
  );
}
