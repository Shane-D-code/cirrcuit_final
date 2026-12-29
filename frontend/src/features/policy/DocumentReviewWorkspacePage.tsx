import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Shield, X } from 'lucide-react';
import { policyService } from './api.service';
import type { PolicyExtraction, ExtractionReviewCreateInput } from '@/types/policy';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { Textarea } from '@/components/ui/Textarea';
import { Select } from '@/components/ui/Select';

type BadgeVariant =
  | 'neutral'
  | 'green'
  | 'indigo'
  | 'success'
  | 'warning'
  | 'error'
  | 'muted'
  | 'emerald'
  | 'lime'
  | 'cyan'
  | 'amber'
  | 'danger';

function ReviewStatusBadge({ status }: { status: string }) {
  const tone: Record<string, BadgeVariant> = {
    pending: 'muted',
    completed: 'muted',
    review_required: 'warning',
    approved: 'success',
    rejected: 'danger',
    superseded: 'muted',
    withdrawn: 'muted',
  };
  return (
    <Badge variant={tone[status] ?? 'muted'}>{status.replace('_', ' ')}</Badge>
  );
}

// Label polyfill (no @/components/ui/Label exists yet)
function FormLabel({ children }: { children: React.ReactNode }) {
  return (
    <label className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary block mb-1">
      {children}
    </label>
  );
}

export function DocumentReviewWorkspacePage() {
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const { data: extractions = [], isPending } = useQuery({
    queryKey: ['policy', 'extractions', 'pending-review'],
    queryFn: async () => policyService.listPendingReview(),
    staleTime: 15_000,
  });

  if (isPending) {
    return <LoadingState label="Loading review queue…" className="py-8" />;
  }

  const reviewable = extractions.filter(
    (e) => e.review_status === 'pending' || e.review_status === 'completed',
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
        <div>
          <h2 className="text-sm font-semibold uppercase tracking-wider text-circuit-secondary">
            Extraction review queue
          </h2>
          <p className="text-circuit-text-sm">
            AI-extracted clause candidates await human review. Only an approved
            extraction becomes a verified policy clause. Original extraction
            output and reviewer corrections are both preserved.
          </p>
        </div>
      </div>

      <Card className="p-0 overflow-hidden">
        <div className="overflow-auto">
          <DataTable
            columns={[
              {
                key: 'document_id',
                label: 'Document',
                render: (_v, row) => (
                  <span className="text-sm font-mono text-circuit-text">
                    {row.document_id}
                  </span>
                ),
              },
              {
                key: 'review_status',
                label: 'Status',
                render: (_v, row) => <ReviewStatusBadge status={row.review_status} />,
              },
              {
                key: 'confidence_score',
                label: 'Confidence',
                render: (_v, row) => (
                  <span className="text-sm text-circuit-text">
                    {(row.confidence_score ?? 0).toFixed(2)}
                  </span>
                ),
              },
              {
                key: 'actions',
                label: '',
                render: (_v, row) => (
                  <Button
                    size="sm"
                    onClick={() => setSelectedId(row.id)}
                    disabled={selectedId !== null && selectedId !== row.id}
                  >
                    {selectedId === row.id ? 'Closing…' : 'Review'}
                  </Button>
                ),
              },
            ]}
            data={reviewable}
            getRowKey={(row) => row.id}
            emptyIcon={Shield}
            emptyTitle="Review queue is clear"
            emptyDescription="No extractions await human review."
          />
        </div>
      </Card>

      {selectedId && (
        <ExtractionReviewDrawer
          extraction={extractions.find((e) => e.id === selectedId)!}
          onClose={() => setSelectedId(null)}
          onReviewComplete={() => {
            queryClient.invalidateQueries({
              queryKey: ['policy', 'extractions', 'pending-review'],
            });
            setSelectedId(null);
          }}
        />
      )}
    </div>
  );
}

function ExtractionReviewDrawer({
  extraction,
  onClose,
  onReviewComplete,
}: {
  extraction: PolicyExtraction;
  onClose: () => void;
  onReviewComplete: () => void;
}) {
  const [decision, setDecision] = useState<ExtractionReviewCreateInput['decision']>(
    'approved',
  );
  const [reason, setReason] = useState('');
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    try {
      await policyService.reviewExtraction(extraction.id, {
        decision,
        decision_reason: reason || undefined,
        corrected_data: undefined,
      });
      onReviewComplete();
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Card className="border-t border-circuit-border/50 pt-8 p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-circuit-secondary">
          Review extraction
        </h3>
        <Button size="sm" variant="outline" onClick={onClose}>
          <X size={14} />
          Close
        </Button>
      </div>
      <div className="space-y-4">
        <div>
          <FormLabel>Extraction confidence</FormLabel>
          <div className="text-sm text-circuit-text">
            {(extraction.confidence_score ?? 0).toFixed(2)}
          </div>
        </div>
        <div>
          <FormLabel>Provenance</FormLabel>
          <pre className="text-[10px] text-circuit-text-sm bg-circuit-muted p-3 rounded break-all">
            {JSON.stringify(extraction.provenance, null, 2)}
          </pre>
        </div>
        <div>
          <FormLabel>Decision</FormLabel>
          <Select
            value={decision}
            onValueChange={(value) => setDecision(value as ExtractionReviewCreateInput['decision'])}
          >
            <Select.Option value="approved">Approve</Select.Option>
            <Select.Option value="rejected">Reject</Select.Option>
            <Select.Option value="review_required">Require further review</Select.Option>
          </Select>
        </div>
        <div>
          <FormLabel>Decision reason</FormLabel>
          <Textarea
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="Explain the review decision…"
            rows={3}
          />
        </div>
        <p className="text-[10px] text-circuit-secondary">
          The original extraction output is preserved. Your decision and reason
          are audited.
        </p>
        <div className="flex justify-end gap-2 pt-4">
          <Button size="sm" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={submitting} form="review-form">
            {submitting ? 'Submitting…' : 'Record decision'}
          </Button>
        </div>
      </div>
      <form id="review-form" onSubmit={handleSubmit} className="hidden" />
    </Card>
  );
}
