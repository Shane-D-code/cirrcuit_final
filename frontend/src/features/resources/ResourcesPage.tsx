import { useCallback, useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { RefreshCw } from 'lucide-react';
import { TERMINAL_PROCESSING_STATUSES } from '@/types/ingestion';
import { ingestionService } from '@/services/ingestion.service';
import { getApiError } from '@/utils/apiError';
import { PageContainer } from '@/components/layout/PageContainer';
import { Alert } from '@/components/ui/Alert';
import { Card } from '@/components/ui/Card';
import { DocumentUploadZone } from './DocumentUploadZone';
import { DocumentLibrary } from './DocumentLibrary';
import { DocumentDetailsPanel } from './DocumentDetailsPanel';

const POLL_INTERVAL_MS = 2000;

function useDocumentList() {
  return useQuery({
    queryKey: ['ingestion', 'documents'],
    queryFn: async () => {
      const response = await ingestionService.listDocuments();
      return response;
    },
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
    queryFn: async () => {
      const events = await ingestionService.listDocumentEvents(documentId!);
      return events;
    },
    enabled: !!documentId,
    staleTime: 0,
  });
}

export function ResourcesPage() {
  const [selectedDocumentId, setSelectedDocumentId] = useState<string | null>(
    null
  );
  const [terminalDocumentId, setTerminalDocumentId] = useState<string | null>(
    null
  );
  const [downloadError, setDownloadError] = useState<string | null>(null);

  const documentsQuery = useDocumentList();
  const processingQuery = useDocumentProcessing(
    selectedDocumentId && selectedDocumentId !== terminalDocumentId
      ? selectedDocumentId
      : null
  );
  const eventsQuery = useDocumentEvents(selectedDocumentId);

  useEffect(() => {
    if (
      selectedDocumentId &&
      processingQuery.data?.document &&
      processingQuery.data.document.id === selectedDocumentId &&
      TERMINAL_PROCESSING_STATUSES.includes(
        processingQuery.data.document.processing_status
      )
    ) {
      setTerminalDocumentId(selectedDocumentId);
    }
  }, [processingQuery.data, selectedDocumentId]);

  const documents = documentsQuery.data?.items ?? [];
  const total = documentsQuery.data?.total ?? 0;

  const processingDocument = processingQuery.data?.document;
  const selectedDocument =
    selectedDocumentId &&
    processingDocument &&
    processingDocument.id === selectedDocumentId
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
    <PageContainer>
      <div className="mb-6">
        <h1 className="text-xl font-semibold tracking-tight text-circuit-text">
          Resource Discovery
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-circuit-muted">
          Import industrial documents and datasets to begin building structured
          material intelligence.
        </p>
      </div>

      {downloadError && <Alert variant="error">{downloadError}</Alert>}

      <Card className="overflow-hidden">
        <DocumentUploadZone onDocumentUploaded={handleDocumentUploaded} />
      </Card>

      <div className="mt-8">
        <h3 className="text-sm font-semibold text-circuit-text mb-3">
          Document library ({total})
        </h3>
        <DocumentLibrary
          documents={documents}
          onDownload={handleDownload}
          onArchive={handleArchive}
          onDelete={handleDelete}
          onSelect={setSelectedDocumentId}
          isLoading={documentsQuery.isLoading}
        />
      </div>

      {selectedDocument && (
        <DocumentDetailsPanel
          document={selectedDocument}
          events={eventsQuery.data ?? []}
          onClose={() => setSelectedDocumentId(null)}
          onDownload={handleDownload}
        />
      )}

      {!isDocumentTerminal && selectedDocument && (
        <Card className="mt-8 p-4 rounded-lg border border-circuit-border/60 bg-circuit-void/40">
          <div className="flex items-center gap-3 text-sm">
            <RefreshCw className="h-4 w-4 text-circuit-faint animate-spin" aria-hidden="true" />
            <span className="text-circuit-muted">
              Processing status for &ldquo;{selectedDocument.original_filename}&rdquo; refreshes every
              {POLL_INTERVAL_MS / 1000} seconds until processing reaches a terminal state.
            </span>
          </div>
        </Card>
      )}
    </PageContainer>
  );
}
