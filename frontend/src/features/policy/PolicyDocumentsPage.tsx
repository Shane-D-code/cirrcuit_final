import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { FileText, Link } from 'lucide-react';
import { policyService } from './api.service';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { SearchBar } from '@/components/workspace/SearchBar';

function ReviewStatusBadge({ status }: { status: string }) {
  return <Badge variant="neutral">{status}</Badge>;
}

function VerificationBadge({ status }: { status: string }) {
  const verified = status === 'verified';
  return (
    <Badge variant={verified ? 'success' : 'neutral'}>
      {verified ? 'Verified' : 'Unverified'}
    </Badge>
  );
}

export function PolicyDocumentsPage() {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const [reviewStatus, setReviewStatus] = useState<string | null>(null);

  const { data: documents = [], isPending } = useQuery({
    queryKey: ['policy', 'documents', search, reviewStatus],
    queryFn: async () =>
      policyService.listDocuments({
        search: search || undefined,
        review_status: reviewStatus ?? undefined,
      }),
    staleTime: 15_000,
  });

  if (isPending) {
    return <LoadingState label="Loading policy documents…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
        <div>
          <h2 className="text-sm font-semibold uppercase tracking-wider text-circuit-secondary">
            Policy documents
          </h2>
          <p className="text-circuit-text-sm">
            Registered regulatory documents with separate publication and
            effective dates. A later document does not automatically repeal an
            earlier one.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => navigate('/policy/documents/new')}
        >
          Register document
        </Button>
      </div>
      <SearchBar
        placeholder="Search documents…"
        value={search}
        onChange={setSearch}
        className="mt-4"
      />
      <div className="flex gap-2 mt-4">
        <select
          value={reviewStatus ?? ''}
          onChange={(e) => setReviewStatus(e.target.value || null)}
          className="w-full rounded-md border border-circuit-border bg-circuit-card px-3 py-2 text-sm text-circuit-text focus:border-circuit-primary focus:outline-none focus:ring-1 focus:ring-circuit-primary"
        >
          <option value="">All review statuses</option>
          <option value="pending">Pending</option>
          <option value="review_required">Review required</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
        </select>
      </div>
      <Card className="p-0 overflow-hidden">
        <div className="overflow-auto">
          <DataTable
            columns={[
              {
                key: 'document_id',
                label: 'Document ID',
                render: (_v, row) => (
                  <Link
                    to={`/policy/documents/${row.id}`}
                    className="text-sm font-mono font-medium text-circuit-text hover:text-circuit-primary"
                  >
                    {row.document_id}
                  </Link>
                ),
              },
            { key: 'title', label: 'Title' },
            {
              key: 'document_type',
              label: 'Type',
              render: (_v, row) => row.document_type.replace(/_/g, ' '),
            },
            {
              key: 'verification_status',
              label: 'Verification',
              render: (_v, row) => <VerificationBadge status={row.verification_status} />,
            },
            {
              key: 'review_status',
              label: 'Review',
              render: (_v, row) => <ReviewStatusBadge status={row.review_status} />,
            },
          ]}
          data={documents}
          getRowKey={(row) => row.id}
          emptyIcon={FileText}
          emptyTitle="No policy documents"
          emptyDescription={
            "Register regulatory documents to begin building the verified policy corpus."
          }
        />
      </div>
    </Card>
  </div>
  );
}
