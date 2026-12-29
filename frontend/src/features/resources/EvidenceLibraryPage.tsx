import { useState, useMemo } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { 
  Shield, 
  FileText, 
  RefreshCw, 
  CheckCircle2, 
  XCircle, 
  ChevronDown,
  ChevronRight,
  Info
} from 'lucide-react';
import { ingestionService } from '@/services/ingestion.service';
import { apiClient } from '@/services/api';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Select } from '@/components/ui/Select';
import { SearchBar } from '@/components/workspace/SearchBar';
import { LoadingState } from '@/components/common/LoadingState';
import { DetailDrawer } from '@/components/workspace/DetailDrawer';
import { Alert } from '@/components/ui/Alert';
import { getApiError } from '@/utils/apiError';

type EvidenceItem = Awaited<ReturnType<typeof ingestionService.listEvidence>>['items'][number];

interface MaterialGroup {
  materialName: string;
  documentName: string;
  properties: {
    propertyName: string;
    evidence: EvidenceItem[];
  }[];
}

export function EvidenceLibraryPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [reviewFilter, setReviewFilter] = useState('');
  const [documentFilter, setDocumentFilter] = useState('');
  const [materialFilter, setMaterialFilter] = useState('');
  const [selectedEvidence, setSelectedEvidence] = useState<EvidenceItem | null>(null);
  const [reviewError, setReviewError] = useState<string | null>(null);
  const [expandedGroups, setExpandedGroups] = useState<Set<string>>(new Set());

  const evidenceQuery = useQuery({
    queryKey: ['evidence', 'records', reviewFilter, documentFilter, search],
    queryFn: async () =>
      ingestionService.listEvidence({
        document_id: documentFilter || undefined,
        review_status: reviewFilter || undefined,
        search: search || undefined,
        limit: 200, // Backend max is 200
      }),
    staleTime: 10_000,
  });

  const reviewMutation = useMutation({
    mutationFn: async ({
      observationId,
      confirmed,
    }: {
      observationId: string;
      confirmed: boolean;
    }) => {
      const response = await apiClient.post(
        `/material-intelligence/observations/${observationId}/review`,
        { confirmed },
      );
      return response.data;
    },
    onSuccess: (updated) => {
      setReviewError(null);
      if (selectedEvidence) {
        setSelectedEvidence({
          ...selectedEvidence,
          observation_status: updated?.observation_status ?? selectedEvidence.observation_status,
        });
      }
      queryClient.invalidateQueries({ queryKey: ['evidence'] });
      queryClient.invalidateQueries({ queryKey: ['materials'] });
      queryClient.invalidateQueries({ queryKey: ['assessments'] });
    },
    onError: (err) => {
      setReviewError(getApiError(err).message);
    },
  });

  // Memoize items array to prevent unnecessary recalculations
  const items = useMemo(() => evidenceQuery.data?.items ?? [], [evidenceQuery.data?.items]);

  // Group evidence by material and property
  const groupedEvidence = useMemo<MaterialGroup[]>(() => {
    const groups = new Map<string, MaterialGroup>();

    items.forEach((item) => {
      const materialName = item.material_name || 'Unassigned';
      const documentName = item.document_filename;
      const propertyName = item.property_name || 'Document snippet';
      const groupKey = `${documentName}::${materialName}`;

      if (!groups.has(groupKey)) {
        groups.set(groupKey, {
          materialName,
          documentName,
          properties: [],
        });
      }

      const group = groups.get(groupKey)!;
      let propertyGroup = group.properties.find((p) => p.propertyName === propertyName);

      if (!propertyGroup) {
        propertyGroup = { propertyName, evidence: [] };
        group.properties.push(propertyGroup);
      }

      propertyGroup.evidence.push(item);
    });

    return Array.from(groups.values()).sort((a, b) => {
      // Sort by document first, then material
      if (a.documentName !== b.documentName) {
        return a.documentName.localeCompare(b.documentName);
      }
      return a.materialName.localeCompare(b.materialName);
    });
  }, [items]);

  // Filter options
  const uniqueDocuments = useMemo(() => {
    const docs = new Set(items.map((item) => item.document_filename));
    return Array.from(docs).sort();
  }, [items]);

  const uniqueMaterials = useMemo(() => {
    const mats = new Set(items.map((item) => item.material_name || 'Unassigned'));
    return Array.from(mats).sort();
  }, [items]);

  // Apply material filter
  const filteredGroups = useMemo(() => {
    if (!materialFilter) return groupedEvidence;
    return groupedEvidence.filter((g) => g.materialName === materialFilter);
  }, [groupedEvidence, materialFilter]);

  const toggleGroup = (groupKey: string) => {
    setExpandedGroups((prev) => {
      const next = new Set(prev);
      if (next.has(groupKey)) {
        next.delete(groupKey);
      } else {
        next.add(groupKey);
      }
      return next;
    });
  };

  const expandAll = () => {
    setExpandedGroups(
      new Set(filteredGroups.map((g) => `${g.documentName}::${g.materialName}`))
    );
  };

  const collapseAll = () => {
    setExpandedGroups(new Set());
  };

  if (evidenceQuery.isPending) {
    return <LoadingState label="Loading evidence records…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Shield className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Evidence & traceability
              </h3>
            </div>
            <p className="mt-0.5 text-sm text-circuit-text">
              {evidenceQuery.data?.total ?? items.length} evidence records from {uniqueDocuments.length} documents · {filteredGroups.length} material groups
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={expandAll}
              className="flex items-center gap-1 rounded-md border border-circuit-border bg-circuit-card px-2 py-1 text-xs font-medium text-circuit-secondary transition-colors hover:bg-circuit-surface"
            >
              Expand all
            </button>
            <button
              onClick={collapseAll}
              className="flex items-center gap-1 rounded-md border border-circuit-border bg-circuit-card px-2 py-1 text-xs font-medium text-circuit-secondary transition-colors hover:bg-circuit-surface"
            >
              Collapse all
            </button>
            <button
              onClick={() => evidenceQuery.refetch()}
              aria-label="Refresh evidence"
              className="flex items-center gap-1 rounded-md border border-circuit-border bg-circuit-card px-3 py-1.5 text-xs font-mono text-circuit-secondary transition-colors hover:bg-circuit-surface"
            >
              <RefreshCw className="h-3 w-3" aria-hidden="true" />
              Refresh
            </button>
          </div>
        </div>

        <div className="px-5 py-3 border-b border-circuit-border/40">
          <div className="grid gap-3 sm:grid-cols-4">
            <div className="sm:col-span-2">
              <SearchBar
                placeholder="Search by material, property, or source text…"
                value={search}
                onChange={setSearch}
              />
            </div>
            <div>
              <Select
                aria-label="Filter by document"
                value={documentFilter}
                onChange={(e) => setDocumentFilter(e.target.value)}
              >
                <option value="">All documents</option>
                {uniqueDocuments.map((doc) => (
                  <option key={doc} value={doc}>{doc}</option>
                ))}
              </Select>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <Select
                aria-label="Filter by material"
                value={materialFilter}
                onChange={(e) => setMaterialFilter(e.target.value)}
              >
                <option value="">All materials</option>
                {uniqueMaterials.map((mat) => (
                  <option key={mat} value={mat}>{mat}</option>
                ))}
              </Select>
              <Select
                aria-label="Filter by review status"
                value={reviewFilter}
                onChange={(e) => setReviewFilter(e.target.value)}
              >
                <option value="">All statuses</option>
                <option value="PENDING_REVIEW">Pending</option>
                <option value="VERIFIED">Verified</option>
                <option value="REJECTED">Rejected</option>
              </Select>
            </div>
          </div>
        </div>

        <div className="divide-y divide-circuit-border/40">
          {filteredGroups.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
              <FileText className="h-10 w-10 text-circuit-secondary/60 mb-3" aria-hidden="true" />
              <h3 className="text-sm font-medium text-circuit-text mb-1">No evidence records found</h3>
              <p className="text-xs text-circuit-secondary max-w-md">
                {items.length === 0
                  ? 'Upload and process an industrial document to extract traceable evidence and material properties.'
                  : 'Try adjusting your filters or search query.'}
              </p>
            </div>
          ) : (
            filteredGroups.map((group) => {
              const groupKey = `${group.documentName}::${group.materialName}`;
              const isExpanded = expandedGroups.has(groupKey);
              const totalEvidence = group.properties.reduce((sum, p) => sum + p.evidence.length, 0);

              return (
                <div key={groupKey} className="overflow-hidden">
                  {/* Material Group Header */}
                  <button
                    onClick={() => toggleGroup(groupKey)}
                    className="w-full flex items-center justify-between gap-3 px-5 py-3 text-left hover:bg-circuit-surface/30 transition-colors"
                  >
                    <div className="flex items-center gap-2 min-w-0">
                      {isExpanded ? (
                        <ChevronDown className="h-4 w-4 shrink-0 text-circuit-secondary" />
                      ) : (
                        <ChevronRight className="h-4 w-4 shrink-0 text-circuit-secondary" />
                      )}
                      <div className="min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="text-sm font-semibold text-circuit-text">
                            {group.materialName}
                          </span>
                          <Badge variant="indigo" className="text-[10px]">
                            {totalEvidence} evidence
                          </Badge>
                        </div>
                        <p className="text-xs text-circuit-secondary truncate mt-0.5">
                          {group.documentName} · {group.properties.length} properties
                        </p>
                      </div>
                    </div>
                  </button>

                  {/* Property Groups */}
                  {isExpanded && (
                    <div className="bg-circuit-surface/20 divide-y divide-circuit-border/30">
                      {group.properties.map((property) => (
                        <div key={property.propertyName} className="px-5 py-3">
                          <div className="flex items-center gap-2 mb-2">
                            <Info className="h-3.5 w-3.5 text-circuit-primary/70" aria-hidden="true" />
                            <span className="text-xs font-medium text-circuit-text">
                              {property.propertyName}
                            </span>
                            <Badge variant="indigo" className="text-[9px]">
                              {property.evidence.length}
                            </Badge>
                          </div>

                          {/* Evidence Items */}
                          <div className="ml-5 space-y-2">
                            {property.evidence.map((item) => (
                              <button
                                key={item.id}
                                onClick={() => {
                                  setReviewError(null);
                                  setSelectedEvidence(item);
                                }}
                                className="w-full text-left p-2 rounded border border-circuit-border/50 bg-circuit-card hover:bg-circuit-surface transition-colors"
                              >
                                <div className="flex items-start justify-between gap-2">
                                  <div className="min-w-0 flex-1">
                                    <div className="flex items-center gap-2 mb-1">
                                      {item.raw_value && (
                                        <span className="text-xs font-mono text-circuit-text">
                                          {item.raw_value} {item.raw_unit || ''}
                                        </span>
                                      )}
                                      {item.extraction_confidence != null && (
                                        <span className="text-[10px] font-mono text-circuit-secondary">
                                          {Math.round(item.extraction_confidence * 100)}% confidence
                                        </span>
                                      )}
                                    </div>
                                    <p className="text-[11px] text-circuit-secondary line-clamp-2">
                                      {item.source_text}
                                    </p>
                                    {item.page_number && (
                                      <span className="text-[10px] text-circuit-secondary/70 mt-1 inline-block">
                                        Page {item.page_number}
                                      </span>
                                    )}
                                  </div>
                                  <div className="shrink-0">
                                    <Badge
                                      variant={
                                        item.observation_status === 'VERIFIED'
                                          ? 'green'
                                          : item.observation_status === 'REJECTED'
                                          ? 'error'
                                          : 'indigo'
                                      }
                                      className="text-[9px]"
                                    >
                                      {item.observation_status || 'EVIDENCE'}
                                    </Badge>
                                  </div>
                                </div>
                              </button>
                            ))}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </Card>

      {selectedEvidence && (
        <DetailDrawer
          open={true}
          onClose={() => setSelectedEvidence(null)}
          title={`Evidence — ${selectedEvidence.property_name || selectedEvidence.document_filename}`}
          icon={FileText}
        >
          <div className="space-y-4">
            {reviewError && <Alert variant="error" title="Review failed">{reviewError}</Alert>}
            
            <div className="rounded-lg border border-circuit-border/70 bg-circuit-surface/50 p-4">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary mb-3">
                Source Context
              </h4>
              <div className="space-y-3">
                <div>
                  <span className="block text-circuit-secondary uppercase text-[10px] font-mono mb-0.5">
                    Document
                  </span>
                  <span className="text-circuit-text font-medium text-sm">
                    {selectedEvidence.document_filename}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <span className="block text-circuit-secondary uppercase text-[10px] font-mono mb-0.5">
                      Location
                    </span>
                    <span className="text-circuit-text text-xs">
                      Page {selectedEvidence.page_number ?? '—'}
                      {selectedEvidence.table_identifier ? ` · ${selectedEvidence.table_identifier}` : ''}
                    </span>
                  </div>
                  <div>
                    <span className="block text-circuit-secondary uppercase text-[10px] font-mono mb-0.5">
                      Method
                    </span>
                    <span className="text-circuit-text text-xs">
                      {selectedEvidence.extraction_method}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            <div className="rounded-lg border border-circuit-border/70 bg-circuit-surface/50 p-4">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary mb-3">
                Extracted Data
              </h4>
              <div className="space-y-3">
                <div>
                  <span className="block text-circuit-secondary uppercase text-[10px] font-mono mb-0.5">
                    Material
                  </span>
                  <span className="text-circuit-text font-medium text-sm">
                    {selectedEvidence.material_name || 'Unassigned'}
                  </span>
                </div>
                <div>
                  <span className="block text-circuit-secondary uppercase text-[10px] font-mono mb-0.5">
                    Property
                  </span>
                  <span className="text-circuit-text font-medium text-sm">
                    {selectedEvidence.property_name || 'Document snippet'}
                  </span>
                </div>
                {selectedEvidence.raw_value && (
                  <div>
                    <span className="block text-circuit-secondary uppercase text-[10px] font-mono mb-0.5">
                      Value
                    </span>
                    <span className="text-circuit-text font-mono text-sm">
                      {selectedEvidence.raw_value} {selectedEvidence.raw_unit || ''}
                    </span>
                  </div>
                )}
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <span className="block text-circuit-secondary uppercase text-[10px] font-mono mb-0.5">
                      Confidence
                    </span>
                    <span className="text-circuit-text text-xs">
                      {selectedEvidence.extraction_confidence != null
                        ? `${Math.round(selectedEvidence.extraction_confidence * 100)}%`
                        : '—'}
                    </span>
                  </div>
                  <div>
                    <span className="block text-circuit-secondary uppercase text-[10px] font-mono mb-0.5">
                      Status
                    </span>
                    <Badge
                      variant={
                        selectedEvidence.observation_status === 'VERIFIED'
                          ? 'green'
                          : selectedEvidence.observation_status === 'REJECTED'
                          ? 'error'
                          : 'indigo'
                      }
                      className="text-[10px]"
                    >
                      {selectedEvidence.observation_status || 'EVIDENCE_ONLY'}
                    </Badge>
                  </div>
                </div>
              </div>
            </div>

            <div>
              <span className="block text-circuit-secondary uppercase text-[10px] font-mono mb-2">
                Source Text
              </span>
              <div className="rounded-md border border-circuit-border/50 bg-circuit-card p-3">
                <p className="text-xs leading-relaxed text-circuit-text whitespace-pre-wrap">
                  {selectedEvidence.source_text}
                </p>
              </div>
            </div>

            {selectedEvidence.observation_id && (
              <div className="flex items-center gap-2 pt-2">
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() =>
                    reviewMutation.mutate({
                      observationId: selectedEvidence.observation_id!,
                      confirmed: true,
                    })
                  }
                  disabled={
                    reviewMutation.isPending ||
                    selectedEvidence.observation_status === 'VERIFIED'
                  }
                  className="flex-1"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Verify
                </Button>
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() =>
                    reviewMutation.mutate({
                      observationId: selectedEvidence.observation_id!,
                      confirmed: false,
                    })
                  }
                  disabled={
                    reviewMutation.isPending ||
                    selectedEvidence.observation_status === 'REJECTED'
                  }
                  className="flex-1"
                >
                  <XCircle className="h-3.5 w-3.5" />
                  Reject
                </Button>
              </div>
            )}
          </div>
        </DetailDrawer>
      )}
    </div>
  );
}
