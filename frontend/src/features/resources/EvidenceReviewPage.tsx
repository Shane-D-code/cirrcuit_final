import { useState, useCallback, useRef, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Check,
  ChevronLeft,
  ChevronRight,
  FileText,
  Maximize,
  Minimize,
  RefreshCw,
  Shield,
  X,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { PageContainer } from '@/components/layout/PageContainer';
import { useAuthStore } from '@/stores/authStore';
import type {
  ExtractedMaterial,
  ExtractedProperty,
  IngestionDocument,
} from '@/types/ingestion';
import { getApiError } from '@/utils/apiError';
import { cn } from '@/utils/cn';
import { ingestionService } from '@/services/ingestion.service';
import { mlService, type ClassificationSuggestion } from '@/features/intelligence';

interface EvidenceReviewPageProps {
  documentId?: string;
}

function EvidenceViewer({
  document: doc,
}: {
  document: IngestionDocument | null;
}) {
  const [zoom, setZoom] = useState(100);
  const [page, setPage] = useState(1);
  const [error, setError] = useState<string | null>(null);
  const embedRef = useRef<HTMLEmbedElement | null>(null);

  const canDownload = Boolean(doc?.id);

  const handleZoomIn = () => setZoom((z) => Math.min(z + 25, 200));
  const handleZoomOut = () => setZoom((z) => Math.max(z - 25, 50));
  const handlePrevPage = () => setPage((p) => Math.max(p - 1, 1));
  const handleNextPage = () => setPage((p) => Math.min(p + 1, 1));

  const handleDownload = async () => {
    if (!doc?.id) return;
    try {
      const blob = await ingestionService.downloadDocument(doc!.id);
      const url = URL.createObjectURL(blob);
      const a = globalThis.document.createElement('a');
      a.href = url;
      a.download = doc!.original_filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(getApiError(err).message);
    }
  };

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-6 text-center">
        <Alert variant="error">{error}</Alert>
        {canDownload && (
          <Button variant="secondary" onClick={handleDownload}>
            <FileText className="h-4 w-4 mr-2" aria-hidden="true" />
            Download original
          </Button>
        )}
      </div>
    );
  }

  const downloadUrl = doc ? ingestionService.createDownloadUrl(doc.id) : '';

  return (
    <div className="h-full flex flex-col">
      {/* Viewer toolbar */}
      <div className="flex items-center justify-between gap-3 border-b border-circuit-border/60 px-3 py-2 bg-circuit-surface/50">
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-mono text-circuit-faint uppercase tracking-[0.14em]">
            Original document
          </span>
          {doc && (
            <span className="ml-2 text-[10px] font-mono text-circuit-muted">
              {doc.detected_format} • {Math.round(doc.file_size_bytes / 1024)} KB
            </span>
          )}
        </div>
        <div className="flex items-center gap-1">
          <Button
            size="sm"
            variant="ghost"
            onClick={handleZoomOut}
            disabled={zoom <= 50}
          >
            <ZoomOut className="h-3.5 w-3.5" aria-hidden="true" />
          </Button>
          <span className="font-mono text-[10px] text-circuit-text">
            {zoom}%
          </span>
          <Button
            size="sm"
            variant="ghost"
            onClick={handleZoomIn}
            disabled={zoom >= 200}
          >
            <ZoomIn className="h-3.5 w-3.5" aria-hidden="true" />
          </Button>
        </div>
        <div className="flex items-center gap-1">
          <Button
            size="sm"
            variant="ghost"
            onClick={handlePrevPage}
            disabled={page <= 1}
          >
            <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
          </Button>
          <span className="font-mono text-[10px] text-circuit-text">
            {page} / 1
          </span>
          <Button
            size="sm"
            variant="ghost"
            onClick={handleNextPage}
            disabled={page >= 1}
          >
            <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Button>
        </div>
        <div className="flex items-center gap-1">
          {canDownload ? (
            <Button size="sm" variant="secondary" onClick={handleDownload}>
              <FileText className="h-3.5 w-3.5 mr-1.5" aria-hidden="true" />
              Download
            </Button>
          ) : null}
        </div>
      </div>

      {/* Document display area */}
      <div className="flex-1 overflow-auto bg-circuit-void/30 p-4">
        {downloadUrl ? (
          <div className="flex items-center justify-center h-full">
            <div className="max-w-full max-h-full border border-circuit-border/80 bg-white/5 shadow-panel">
              <embed
                ref={embedRef}
                src={downloadUrl}
                type="application/pdf"
                width="100%"
                height="100%"
                style={{ transform: `scale(${zoom / 100})`, transformOrigin: 'top left' }}
                className="w-full h-full object-contain"
              />
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <FileText className="mx-auto h-12 w-12 text-circuit-faint" aria-hidden="true" />
            <h3 className="mt-3 text-base font-semibold text-circuit-text">
              No document to view
            </h3>
            <p className="mt-1 text-xs text-circuit-muted">
              Select a document to view the original file.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

interface ExtractedEvidencePanelProps {
  documentId: string;
  materials: ExtractedMaterial[];
  properties: ExtractedProperty[];
  onVerify: (propertyId: string) => void;
  onReject: (propertyId: string) => void;
  onRequestReprocess: (documentId: string) => void;
}

function ExtractedEvidencePanel({
  documentId,
  materials,
  properties,
  onVerify,
  onReject,
  onRequestReprocess,
}: ExtractedEvidencePanelProps) {
  const canWrite = useAuthStore((state) => {
    const role = state.user?.role;
    return role === 'ADMIN' || role === 'ANALYST' || role === 'OPERATOR';
  });

  const [activePropertyId, setActivePropertyId] = useState<string | null>(null);

  const handleVerify = (propertyId: string) => {
    onVerify(propertyId);
  };

  const handleReject = (propertyId: string) => {
    onReject(propertyId);
  };

  const groupedByMaterial = materials.reduce<Record<string, ExtractedMaterial[]>>(
    (acc, m) => {
      acc[m.name] = acc[m.name] ?? [];
      acc[m.name].push(m);
      return acc;
    },
    {},
  );

  return (
    <div className="h-full flex flex-col overflow-hidden">
      {/* Panel header */}
      <div className="flex items-center justify-between gap-3 border-b border-circuit-border/60 px-3 py-2 bg-circuit-surface/50 shrink-0">
        <div className="flex items-center gap-2">
          <Shield className="h-4 w-4 text-circuit-emerald" aria-hidden="true" />
          <span className="text-[10px] font-mono text-circuit-faint uppercase tracking-[0.14em]">
            Extracted evidence
          </span>
        </div>
        <Badge variant={properties.length > 0 ? 'emerald' : 'neutral'}>
          {properties.length} property{properties.length === 1 ? '' : 's'}
        </Badge>
      </div>

      {/* Materials summary */}
      <div className="overflow-y-auto flex-1 p-3 space-y-3">
        {materials.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-10 text-center">
            <FileText className="mx-auto h-6 w-6 text-circuit-faint" aria-hidden="true" />
            <p className="mt-2 text-sm text-circuit-muted">
              No extracted materials found
            </p>
          </div>
        ) : (
          <>
            {Object.entries(groupedByMaterial).map(([materialName, mats]) => (
              <div key={materialName} className="rounded-lg border border-circuit-border bg-circuit-void/25 overflow-hidden">
                <div className="px-3 py-2 border-b border-circuit-border/60 flex items-center justify-between">
                  <h4 className="text-xs font-semibold text-circuit-text truncate max-w-[140px]">
                    {materialName}
                  </h4>
                  <Badge variant="cyan">
                    {mats.length} extraction
                  </Badge>
                </div>
                <div className="p-2 space-y-2">
                  {mats.flatMap((m) =>
                    m.properties.map((prop) => {
                      const isActive = activePropertyId === prop.id;
                      return (
                        <div
                          key={prop.id}
                          className={cn(
                            'rounded-lg border p-2.5 transition-colors cursor-pointer',
                            isActive
                              ? 'border-circuit-emerald/50 bg-circuit-emerald/[0.05]'
                              : 'border-circuit-border/50 bg-circuit-surface/40 hover:border-circuit-border-strong',
                          )}
                          onClick={() =>
                            setActivePropertyId(isActive ? null : prop.id)
                          }
                        >
                          <div className="flex items-center justify-between gap-2">
                            <div className="min-w-0">
                              <div className="flex items-center gap-1.5">
                                <span className="truncate text-xs font-medium text-circuit-text">
                                  {prop.property_name}
                                </span>
                                <CheckResultBadge checkResults={prop.check_results} />
                                {prop.model_revision && (
                                  <Badge variant="neutral" className="text-[9px]">
                                    model {prop.model_revision.slice(0, 7)}
                                  </Badge>
                                )}
                              </div>
                              <p className="mt-0.5 text-[10px] text-circuit-muted truncate max-w-[160px]">
                                {prop.source_text || 'No source text'}
                              </p>
                              <div className="mt-1 flex flex-wrap gap-1.5 text-[10px] text-circuit-faint">
                                <span className="text-circuit-faint">Raw:</span>{' '}
                                <span className="text-circuit-text">{prop.raw_value}</span>
                                {prop.raw_unit && <span className="text-circuit-faint">• {prop.raw_unit}</span>}
                                {prop.canonical_unit && (
                                  <span className="text-circuit-faint">• canon: {prop.canonical_unit}</span>
                                )}
                                {prop.page_number != null && (
                                  <>
                                    <span className="text-circuit-faint">• p. {prop.page_number}</span>
                                    {prop.check_results && rangeFlag(prop.check_results) && (
                                      <span className="border border-circuit-error/50 text-circuit-error bg-circuit-error/10 rounded px-1.5">
                                        range flag
                                      </span>
                                    )}
                                  </>
                                )}
                              </div>
                            </div>
                            <div className="flex items-center gap-1 shrink-0">
                              {canWrite && !isActive ? (
                                <Button
                                  size="sm"
                                  variant="secondary"
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    handleVerify(prop.id);
                                  }}
                                >
                                  <Check className="h-3 w-3" aria-hidden="true" />
                                </Button>
                              ) : null}
                              {canWrite && !isActive ? (
                                <Button
                                  size="sm"
                                  variant="danger"
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    handleReject(prop.id);
                                  }}
                                >
                                  <X className="h-3 w-3" aria-hidden="true" />
                                </Button>
                              ) : null}
                            </div>
                          </div>
                        </div>
                      );
                    })
                  )}
                </div>
              </div>
            ))}
          </>
        )}
      </div>

      {/* Reprocess request */}
      {canWrite && (
        <div className="border-t border-circuit-border/60 bg-circuit-surface/40 p-3 shrink-0">
          <Button
            size="sm"
            variant="outline"
            onClick={() => onRequestReprocess(documentId)}
            className="w-full text-[11px]"
          >
            <RefreshCw className="h-3.5 w-3.5 mr-1.5" aria-hidden="true" />
            Request reprocessing
          </Button>
        </div>
      )}
    </div>
  );
}

export function EvidenceReviewPage({
  documentId: documentIdProp,
}: EvidenceReviewPageProps) {
  const queryClient = useQueryClient();
  const { documentId: paramDocumentId } = useParams<{ documentId: string }>();
  const documentId = documentIdProp ?? paramDocumentId;
  const [splitView, setSplitView] = useState(true);

  const documentQuery = useQuery({
    queryKey: ['ingestion', 'document', documentId],
    queryFn: () => ingestionService.getDocument(documentId!),
    enabled: Boolean(documentId),
  });

  const extractionQuery = useQuery({
    queryKey: ['ingestion', 'extraction', documentId],
    queryFn: () => ingestionService.getExtraction(documentId!),
    enabled: Boolean(documentId),
  });

  const materialsQuery = useQuery({
    queryKey: ['ingestion', 'materials', documentId],
    queryFn: () => ingestionService.getMaterials(documentId!),
    enabled: Boolean(documentId),
  });

  const propertiesQuery = useQuery({
    queryKey: ['ingestion', 'properties', documentId],
    queryFn: () => ingestionService.getProperties(documentId!),
    enabled: Boolean(documentId),
  });

  const document = documentQuery.data;
  const materials = materialsQuery.data ?? [];
  const properties = propertiesQuery.data ?? [];
  const extractionResult = extractionQuery.data;

  const [classifyJobId, setClassifyJobId] = useState<string | null>(null);
  const [classifyResult, setClassifyResult] = useState<{
    status: string;
    suggestion: ClassificationSuggestion | null;
    error?: string;
  } | null>(null);
  const classifyPollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const stopClassifyPoll = useCallback(() => {
    if (classifyPollRef.current) {
      clearInterval(classifyPollRef.current);
      classifyPollRef.current = null;
    }
  }, []);

  const handleVerify = useCallback(async () => {
    if (!extractionResult) return;
    try {
      await ingestionService.verifyExtraction(extractionResult.id, {
        decision_reason: 'Verified in review workspace',
      });
    } finally {
      void queryClient.invalidateQueries({
        queryKey: ['ingestion', 'properties', documentId],
      });
      void queryClient.invalidateQueries({
        queryKey: ['ingestion', 'extraction', documentId],
      });
    }
  }, [documentId, extractionResult, queryClient, ingestionService]);

  const handleReject = useCallback(async () => {
    if (!extractionResult) return;
    const reason = window.prompt('Rejection reason:');
    if (reason === null) return;
    try {
      await ingestionService.rejectExtraction(extractionResult.id, {
        decision_reason: reason,
      });
    } finally {
      void queryClient.invalidateQueries({
        queryKey: ['ingestion', 'properties', documentId],
      });
      void queryClient.invalidateQueries({
        queryKey: ['ingestion', 'extraction', documentId],
      });
    }
  }, [documentId, extractionResult, queryClient, ingestionService]);

  const handleRequestReprocess = useCallback(() => {
    void ingestionService.reprocessDocument(documentId!);
    void queryClient.invalidateQueries({
      queryKey: ['ingestion', 'document', documentId!],
    });
  }, [documentId, queryClient]);

  const handleClassify = useCallback(async () => {
    const features: Record<string, unknown> = {};
    for (const prop of properties) {
      if (prop.numeric_value != null) {
        features[prop.property_name] = prop.numeric_value;
      }
    }
    if (Object.keys(features).length === 0) {
      setClassifyResult({
        status: 'completed',
        suggestion: {
          predicted_family: null,
          confidence: null,
          class_probabilities: {},
          model_revision: null,
          n_training_samples: 0,
          n_training_sources: 0,
          abstain_reason: 'No numeric properties to classify',
        },
      });
      return;
    }
    stopClassifyPoll();
    setClassifyResult(null);
    try {
      const job = await mlService.classifyMaterial(features);
      setClassifyJobId(job.job_id);
      classifyPollRef.current = setInterval(async () => {
        const updated = await mlService.getClassificationJob(job.job_id);
        if (updated.status === 'COMPLETED' || updated.status === 'FAILED') {
          stopClassifyPoll();
          setClassifyResult({
            status: updated.status,
            suggestion: updated.suggestion ?? null,
            error:
              updated.status === 'FAILED' ? (updated.error_message ?? undefined) : undefined,
          });
        }
      }, 2000);
    } catch (err) {
      setClassifyResult({
        status: 'FAILED',
        suggestion: null,
        error: getApiError(err).message,
      });
    }
  }, [properties, mlService, stopClassifyPoll]);

  useEffect(() => {
    return stopClassifyPoll;
  }, [stopClassifyPoll]);

  const loading = documentQuery.isLoading || extractionQuery.isLoading;

  if (loading) {
    return (
      <PageContainer className="space-y-6">
        <div className="flex min-h-[600px] items-center justify-center">
          <div className="h-8 w-32 animate-pulse rounded bg-circuit-raised" />
        </div>
      </PageContainer>
    );
  }

  if (documentQuery.error || extractionQuery.error) {
    return (
      <PageContainer className="space-y-6">
        <Alert variant="error">
          {getApiError(documentQuery.error ?? extractionQuery.error).message}
        </Alert>
      </PageContainer>
    );
  }

  if (!document) {
    return (
      <PageContainer className="space-y-6">
        <Alert variant="error">Document not found.</Alert>
      </PageContainer>
    );
  }

  return (
    <PageContainer className="space-y-6">
      <section className="relative overflow-hidden rounded-2xl border border-circuit-border bg-gradient-to-br from-[#0a2017] via-circuit-surface to-[#07110d] p-5 shadow-panel sm:p-7">
        <div className="relative flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-3xl">
            <div className="flex items-center gap-2.5">
              <span
                className="h-1.5 w-1.5 rounded-full bg-circuit-emerald shadow-[0_0_10px_rgba(16,185,129,0.7)]"
                aria-hidden="true"
              />
              <p className="font-mono text-[10px] font-medium uppercase tracking-[0.2em] text-circuit-emerald">
                Evidence review workspace
              </p>
            </div>
            <h2 className="mt-3 flex items-center gap-2.5 text-2xl font-semibold tracking-tight text-circuit-text sm:text-3xl">
              <Shield className="h-6 w-6 text-circuit-emerald" aria-hidden="true" />
              Review extracted evidence
            </h2>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-circuit-muted">
              Compare the original document against extracted materials and properties.
              Verify, reject, or correct each extracted value. Corrections create an
              auditable review record — original values are never silently replaced.
            </p>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <Badge variant="neutral">
              {document.original_filename}
            </Badge>
            <Badge
              variant={
                document.processing_status === 'COMPLETED'
                  ? 'emerald'
                  : document.processing_status === 'FAILED'
                  ? 'danger'
                  : 'amber'
              }
            >
              {document.processing_status}
            </Badge>
            <Button
              size="sm"
              variant={splitView ? 'secondary' : 'ghost'}
              onClick={() => setSplitView((prev) => !prev)}
            >
              {splitView ? (
                <Minimize className="h-3.5 w-3.5 mr-1.5" aria-hidden="true" />
              ) : (
                <Maximize className="h-3.5 w-3.5 mr-1.5" aria-hidden="true" />
              )}
              {splitView ? 'Split view' : 'Full document'}
            </Button>
          </div>
        </div>
      </section>

      {classifyJobId ? (
        <section className="border border-circuit-border/60 rounded-lg p-4 bg-circuit-surface/40">
          <div className="flex items-center gap-2 text-[10px]">
            <span className="text-circuit-faint">Family suggestion</span>
            <span className="animate-pulse text-circuit-muted">Classifying…</span>
          </div>
        </section>
      ) : classifyResult ? (
        <section className="border border-circuit-border/60 rounded-lg p-4 bg-circuit-surface/40">
          <div className="flex items-center justify-between gap-2 mb-2">
            <h3 className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-faint">
              Family suggestion
            </h3>
            <span className="text-[10px] text-circuit-muted">
              ML suggestion — verify before use
            </span>
          </div>
          {classifyResult.status === 'COMPLETED' && classifyResult.suggestion ? (
            <div className="flex flex-col gap-2">
              {classifyResult.suggestion.predicted_family ? (
                <div className="flex items-center gap-2">
                  <Badge variant="emerald">
                    {classifyResult.suggestion.predicted_family}
                  </Badge>
                  <span className="text-xs text-circuit-muted">
                    {classifyResult.suggestion.confidence != null
                      ? (classifyResult.suggestion.confidence * 100).toFixed(0) +
                        '%'
                      : '—'}
                </span>
                </div>
              ) : (
                <div className="flex items-center gap-2">
                  <Badge variant="neutral">Abstained</Badge>
                  <span className="text-xs text-circuit-muted">
                    {classifyResult.suggestion.abstain_reason ??
                      'Not exposed by gates'}
                  </span>
                </div>
              )}
              <p className="text-[10px] text-circuit-muted">
                Model{' '}
                {classifyResult.suggestion.model_revision ?? '—'} • trained on{' '}
                {classifyResult.suggestion.n_training_samples} observations from{' '}
                {classifyResult.suggestion.n_training_sources} sources
              </p>
            </div>
          ) : classifyResult.status === 'FAILED' ? (
            <div className="text-[10px] text-circuit-error">
              Classification failed: {classifyResult.error}
            </div>
          ) : null}
          <Button size="sm" onClick={handleClassify}>
            Classify again
          </Button>
        </section>
      ) : (
        <section className="border border-circuit-border/60 rounded-lg p-4 bg-circuit-surface/40">
          <div className="flex items-center justify-between gap-2 mb-2">
            <h3 className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-faint">
              Family suggestion
            </h3>
            <span className="text-[10px] text-circuit-muted">
              ML suggestion — verify before use
            </span>
          </div>
          <Button size="sm" onClick={handleClassify}>
            Suggest material family
          </Button>
        </section>
      )}
      <div className="flex min-w-0 gap-0">
        {splitView ? (
          <>
            <div className="w-1/2 min-w-0 h-[calc(100vh-14rem)] overflow-hidden flex flex-col border-r border-circuit-border/60">
              <EvidenceViewer document={document} />
            </div>
            <div className="w-1/2 min-w-0 h-[calc(100vh-14rem)] overflow-hidden flex flex-col border-l border-circuit-border/60">
              <ExtractedEvidencePanel
                documentId={documentId!}
                materials={materials}
                properties={properties}
                onVerify={handleVerify}
                onReject={handleReject}
                onRequestReprocess={handleRequestReprocess}
              />
            </div>
          </>
        ) : (
          <div className="min-w-0 h-[calc(100vh-14rem)] overflow-hidden flex flex-col">
            <EvidenceViewer document={document} />
          </div>
        )}
      </div>
    </PageContainer>
  );
}

function CheckResultBadge({
  checkResults,
}: {
  checkResults: Record<string, unknown> | null | undefined;
}) {
  const overall = (checkResults?.overall as string | undefined) ?? 'not checked';
  const variant =
    overall === 'passed'
      ? 'emerald'
      : overall === 'failed'
        ? 'danger'
        : 'neutral';
  const label =
    overall === 'passed'
      ? 'Checks passed'
      : overall === 'failed'
        ? 'Check failed'
        : 'Not checked';
  return (
    <Badge variant={variant}>
      {label}
    </Badge>
  );
}

function rangeFlag(checkResults: Record<string, unknown> | null | undefined) {
  const checks = (checkResults?.checks as Record<string, string> | undefined) ??
    {};
  return checks.physical === 'failed';
}
