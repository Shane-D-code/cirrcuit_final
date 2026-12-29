import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Shield, FileText, RefreshCw } from 'lucide-react';
import { ingestionService } from '@/services/ingestion.service';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { DetailDrawer } from '@/components/workspace/DetailDrawer';
import { EvidenceCard } from '@/components/workspace/EvidenceCard';

export function EvidenceLibraryPage() {
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [selectedDoc, setSelectedDoc] = useState<any>(null);

  const documentsQuery = useQuery({
    queryKey: ['evidence', 'documents'],
    queryFn: async () => {
      const response = await ingestionService.listDocuments();
      return response.items ?? [];
    },
    staleTime: 15_000,
  });

  const eventsQuery = useQuery({
    queryKey: ['evidence', 'events', selectedDocId],
    queryFn: async () => ingestionService.listDocumentEvents(selectedDocId!),
    enabled: !!selectedDocId,
    staleTime: 15_000,
  });

  const documents = documentsQuery.data ?? [];

  if (documentsQuery.isPending) {
    return <LoadingState label="Loading evidence records…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Shield className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Evidence & traceability
              </h3>
            </div>
            <p className="mt-0.5 text-sm text-circuit-text">
              Source documents, page/table/cell references and extraction evidence.
            </p>
          </div>
          <button
            onClick={() => documentsQuery.refetch()}
            className="flex items-center gap-1 rounded-md border border-circuit-border bg-circuit-card px-3 py-1.5 text-xs font-mono text-circuit-secondary transition-colors hover:bg-circuit-surface"
          >
            <RefreshCw className="h-3 w-3" aria-hidden="true" />
          </button>
        </div>
        <div className="overflow-auto">
          <DataTable
            columns={[
              {
                key: 'original_filename',
                label: 'Source document',
                render: (_v, row) => (
                  <span className="text-sm font-medium text-circuit-text truncate max-w-[200px]">
                    {row.original_filename}
                  </span>
                ),
              },
              { key: 'detected_format', label: 'Format' },
              {
                key: 'processing_status',
                label: 'Processing status',
                render: (_v, row) => (
                  <Badge
                    variant={
                      row.processing_status === 'COMPLETED'
                        ? 'green'
                        : row.processing_status === 'FAILED'
                        ? 'error'
                        : 'indigo'
                    }
                    className="text-[10px]"
                  >
                    {row.processing_status}
                  </Badge>
                ),
              },
            ]}
            data={documents}
            getRowKey={(row) => (row as { id: string }).id}
            emptyIcon={FileText}
            emptyTitle="No source documents"
            emptyDescription="Evidence is tied to ingested documents. Upload a document to begin building traceable evidence."
          />
        </div>
      </Card>

      {selectedDoc && (
        <DetailDrawer
          open={true}
          onClose={() => {
            setSelectedDoc(null);
            setSelectedDocId(null);
          }}
          title={`Evidence — ${selectedDoc.original_filename}`}
          icon={FileText}
        >
          <div className="space-y-4">
            <div className="grid gap-x-4 gap-y-2 sm:grid-cols-4 text-[10px] font-mono uppercase tracking-[0.14em]">
              <div>
                <span className="block text-circuit-secondary mb-0.5">Format</span>
                <span className="text-circuit-text">{selectedDoc.detected_format}</span>
              </div>
              <div>
                <span className="block text-circuit-secondary mb-0.5">Size</span>
                <span className="text-circuit-text">
                  {(selectedDoc.file_size_bytes ?? 0) / 1024} KB
                </span>
              </div>
              <div>
                <span className="block text-circuit-secondary mb-0.5">Status</span>
                <span className="text-circuit-text">
                  {selectedDoc.processing_status}
                </span>
              </div>
              <div>
                <span className="block text-circuit-secondary mb-0.5">Checksum</span>
                <span className="text-circuit-faint break-all">
                  {selectedDoc.sha256_checksum?.slice(0, 16)}…
                </span>
              </div>
            </div>
            <p className="text-sm font-medium text-circuit-text mb-2">
              Processing events
            </p>
            {eventsQuery.isPending ? (
              <LoadingState label="Loading events…" className="py-4" />
            ) : eventsQuery.isError ? (
              <p className="text-sm text-[#8a2a2a]">
                Unable to load events: {eventsQuery.error?.message}
              </p>
            ) : eventsQuery.data.length === 0 ? (
              <EmptyState
                compact
                title="No events yet"
                description="Processing events appear here as the document is ingested."
              />
            ) : (
              <div className="space-y-3">
                {eventsQuery.data.map((event) => (
                  <EvidenceCard
                    key={event.id}
                    source={event.stage ?? 'Processing'}
                    reference={event.message ?? 'No message'}
                    status={
                      event.event_type?.includes('failed')
                        ? 'rejected'
                        : event.event_type?.includes('completed')
                        ? 'verified'
                        : 'pending_review'
                    }
                  />
                ))}
              </div>
            )}
          </div>
        </DetailDrawer>
      )}

      {documents.length === 0 && (
        <Card className="p-6 text-center">
          <EmptyState
            compact
            icon={FileText}
            title="No source documents"
            description="Upload an industrial document to create traceable evidence records."
          />
        </Card>
      )}
    </div>
  );
}
