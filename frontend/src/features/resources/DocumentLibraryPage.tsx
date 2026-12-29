import { useCallback, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { RefreshCw, Upload } from 'lucide-react';
import { TERMINAL_PROCESSING_STATUSES } from '@/types/ingestion';
import { ingestionService } from '@/services/ingestion.service';
import { getApiError } from '@/utils/apiError';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Alert } from '@/components/ui/Alert';
import { DocumentUploadZone } from './DocumentUploadZone';
import { DocumentLibrary } from './DocumentLibrary';
import { DocumentDetailsPanel } from './DocumentDetailsPanel';

const POLL_INTERVAL_MS = 3000;

function useDocumentList() {
  return useQuery({
    queryKey: ['ingestion', 'documents'],
    queryFn: async () => ingestionService.listDocuments(),
    staleTime: 0,
  });
}

function useDocumentProcessing(documentId: string | null) {
  return useQuery({
    queryKey: ['ingestion', 'processing', documentId],
    queryFn: async () => {
      const [document, jobs] = await Promise.all([
        ingestionService.getDocument(documentId!),
        ingestionService.listDocumentJobs(documentId!),
      ]);
      return { document, jobs };
    },
    enabled: !!documentId,
    refetchInterval: POLL_INTERVAL_MS,
    staleTime: 0,
  });
}

function useDocumentEvents(documentId: string | null) {
  return useQuery({
    queryKey: ['ingestion', 'events', documentId],
    queryFn: async () => ingestionService.listDocumentEvents(documentId!),
    enabled: !!documentId,
    staleTime: 0,
  });
}

export function DocumentLibraryPage() {
  const [selectedDocumentId, setSelectedDocumentId] = useState<string | null>(null);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  const documentsQuery = useDocumentList();
  const processingQuery = useDocumentProcessing(selectedDocumentId);
  const eventsQuery = useDocumentEvents(selectedDocumentId);

  const documents = documentsQuery.data?.items ?? [];
  const total = documentsQuery.data?.total ?? 0;

  const processingDocument = processingQuery.data?.document;

  const selectedDocument =
    selectedDocumentId && processingDocument && processingDocument.id === selectedDocumentId
      ? processingDocument
      : documents.find((document) => document.id === selectedDocumentId);

  const isDocumentTerminal =
    selectedDocument &&
    TERMINAL_PROCESSING_STATUSES.includes(selectedDocument.processing_status);

  const refetchDocuments = useCallback(() => {
    documentsQuery.refetch();
  }, [documentsQuery]);

  const handleDocumentUploaded = useCallback(() => {
    refetchDocuments();
  }, [refetchDocuments]);

  const handleDownload = (documentId: string) => {
    setDownloadError(null);
    const targetDocument = documents.find((item) => item.id === documentId);
    ingestionService
      .downloadDocument(documentId)
      .then((blob) => {
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement('a');
        anchor.href = url;
        anchor.download = targetDocument?.original_filename || 'document';
        document.body.appendChild(anchor);
        anchor.click();
        document.body.removeChild(anchor);
        URL.revokeObjectURL(url);
      })
      .catch((error) => {
        setDownloadError(getApiError(error).message);
      });
  };

  const handleArchive = async (documentId: string) => {
    setDownloadError(null);
    try {
      await ingestionService.archiveDocument(documentId);
      refetchDocuments();
    } catch (error) {
      setDownloadError(getApiError(error).message);
    }
  };

  const handleDelete = async (documentId: string) => {
    setDownloadError(null);
    try {
      await ingestionService.deleteDocument(documentId);
      refetchDocuments();
    } catch (error) {
      setDownloadError(getApiError(error).message);
    }
  };

  return (
    <div className="space-y-6">
      {downloadError && <Alert variant="error">{downloadError}</Alert>}
      {documentsQuery.isError && (
        <Alert variant="error">
          Could not load documents: {getApiError(documentsQuery.error).message}
        </Alert>
      )}

      {/* ============ DOCUMENT INTAKE (TOP, CENTERED) ============ */}
      <section aria-label="Document intake">
        <div className="mx-auto max-w-4xl">
          <Card className="overflow-hidden">
            <div className="flex items-center gap-2 border-b border-circuit-border/70 px-4 py-3">
              <Upload className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
              <h2 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Document intake
              </h2>
            </div>
            <div className="p-4 sm:p-6">
              <DocumentUploadZone onDocumentUploaded={handleDocumentUploaded} />
            </div>
          </Card>
        </div>
      </section>

      {/* ============ DOCUMENT LIBRARY (BELOW, FULL-WIDTH) ============ */}
      <section aria-label="Document library">
        <Card className="overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-circuit-border/70 px-4 py-3 sm:px-5">
            <div className="min-w-0 flex flex-col sm:flex-row sm:items-center sm:gap-2">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Document library
              </h2>
              <p className="mt-0.5 sm:mt-0 text-sm text-circuit-text">
                {total} document{total !== 1 ? 's' : ''} registered
              </p>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={refetchDocuments}
              isLoading={documentsQuery.isPending}
              aria-label="Refresh document library"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Refresh
            </Button>
          </div>
          <DocumentLibrary
            documents={documents}
            onDownload={handleDownload}
            onArchive={handleArchive}
            onDelete={handleDelete}
            onSelect={setSelectedDocumentId}
            isLoading={documentsQuery.isPending}
          />
        </Card>
      </section>

      {selectedDocument && (
        <DocumentDetailsPanel
          document={selectedDocument}
          events={eventsQuery.data ?? []}
          onClose={() => setSelectedDocumentId(null)}
          onDownload={handleDownload}
        />
      )}

      {!isDocumentTerminal && selectedDocument && (
        <Card className="rounded-lg border border-circuit-border/60 bg-circuit-surface/40 p-4">
          <div className="flex items-center gap-3 text-sm">
            <RefreshCw className="h-4 w-4 shrink-0 text-circuit-secondary animate-spin" aria-hidden="true" />
            <span className="text-circuit-secondary">
              Processing status for &lsquo;{selectedDocument.original_filename}&rsquo; refreshes
              every {POLL_INTERVAL_MS / 1000} seconds until processing reaches a terminal state.
            </span>
          </div>
        </Card>
      )}
    </div>
  );
}
