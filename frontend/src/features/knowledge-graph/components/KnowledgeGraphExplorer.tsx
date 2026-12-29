import { useCallback, useEffect, useMemo, useState, type ReactElement } from 'react';
import { Plus, LayoutList, Search } from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { knowledgeGraphService } from '../api.service';
import type {
  GraphNodeListItem,
  TraversalResult,
  GraphNodeType,
  GraphRelationshipType,
  GraphRelationshipStatus,
} from '@/types/knowledge-graph';
import { GraphCanvas } from './GraphCanvas';
import { LeftPanel } from './LeftPanel';
import { RightPanel } from './RightPanel';
import { MobileBottomSheet } from './MobileBottomSheet';

interface KnowledgeGraphExplorerProps {
  initialNodeId?: string;
}

export function KnowledgeGraphExplorer({ initialNodeId }: KnowledgeGraphExplorerProps = {}) {
  const [nodes] = useState<GraphNodeListItem[]>([]);
  const [traversal, setTraversal] = useState<TraversalResult | null>(null);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(initialNodeId ?? null);
  const [query, setQuery] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [rightPanelOpen, setRightPanelOpen] = useState(false);
  const [bottomSheetOpen, setBottomSheetOpen] = useState(false);

  // Filters
  const [nodeTypes, setNodeTypes] = useState<GraphNodeType[]>([]);
  const [relationshipTypes, setRelationshipTypes] = useState<GraphRelationshipType[]>([]);
  const [relationshipStatuses, setRelationshipStatuses] = useState<GraphRelationshipStatus[]>([]);
  const [verificationStatuses, setVerificationStatuses] = useState<string[]>([]);

  // Reference metadata
  const [nodeTypeOptions, setNodeTypeOptions] = useState<Array<{ value: string; label: string }>>([]);
  const [relationshipTypeOptions, setRelationshipTypeOptions] = useState<Array<{ value: string; label: string }>>([]);

  const selectedNode = useMemo(
    () => nodes.find((n) => n.id === selectedNodeId) ?? null,
    [nodes, selectedNodeId],
  );
  const isMobile = typeof window !== 'undefined' && window.innerWidth < 768;

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        setIsLoading(true);
        setError(null);
        const [nodeTypesResp, relationshipTypesResp] = await Promise.all([
          knowledgeGraphService.nodeTypes(),
          knowledgeGraphService.relationshipTypes(),
        ]);
        if (!cancelled) {
          setNodeTypeOptions(nodeTypesResp);
          setRelationshipTypeOptions(relationshipTypesResp);
        }
      } catch {
        if (!cancelled) setError('Failed to load knowledge graph reference data.');
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, []);

  const handleNodeSelect = useCallback((nodeId: string | null) => {
    setSelectedNodeId(nodeId);
    if (isMobile) {
      setBottomSheetOpen(Boolean(nodeId));
      setRightPanelOpen(false);
    } else {
      setRightPanelOpen(Boolean(nodeId));
      setBottomSheetOpen(false);
    }
  }, [isMobile]);

  const handleTraverse = useCallback(async (nodeId: string) => {
    setIsLoading(true);
    setError(null);
    try {
      const result = await knowledgeGraphService.traverse({
        start_node_id: nodeId,
        direction: 'both',
        max_depth: 2,
        ...(nodeTypes.length ? { node_types: nodeTypes } : {}),
        ...(relationshipTypes.length ? { relationship_types: relationshipTypes } : {}),
        ...(relationshipStatuses.length ? { relationship_statuses: relationshipStatuses } : {}),
        ...(verificationStatuses.length ? { verification_statuses: verificationStatuses } : {}),
      });
      setTraversal(result);
      handleNodeSelect(nodeId);
    } catch {
      setError('Unable to load connections.');
    } finally {
      setIsLoading(false);
    }
  }, [nodeTypes, relationshipTypes, relationshipStatuses, verificationStatuses, handleNodeSelect]);

  useEffect(() => {
    if (selectedNodeId && !traversal) {
      void handleTraverse(selectedNodeId);
    }
  }, [selectedNodeId, traversal, handleTraverse]);

  const filterCount =
    nodeTypes.length +
    relationshipTypes.length +
    relationshipStatuses.length +
    verificationStatuses.length;

  if (isLoading && nodes.length === 0 && !traversal) {
    return (
      <div className="flex h-full flex-col items-center justify-center text-circuit-muted">
        <div className="flex h-8 w-8 items-center justify-center rounded-full border border-circuit-border/40 bg-circuit-raised mb-3">
          <Plus className="h-4 w-4 animate-spin" />
        </div>
        <p className="text-xs font-mono">Loading knowledge graph…</p>
      </div>
    );
  }

  const errorPanel = error ? (
    <Alert variant="error" className="w-full max-w-[400px] mt-4">{error}</Alert>
  ) : null;

  if (isMobile) {
    return (
      <MobileView
        nodes={nodes}
        query={query}
        setQuery={setQuery}
        onNodeSelect={handleNodeSelect}
        onTraverse={handleTraverse}
        selectedNode={selectedNode}
        bottomSheetOpen={bottomSheetOpen}
        onCloseBottomSheet={() => setBottomSheetOpen(false)}
        filterCount={filterCount}
      />
    );
  }

  return (
    <DesktopView
      traversal={traversal}
      selectedNode={selectedNode}
      onNodeSelect={handleNodeSelect}
      query={query}
      setQuery={setQuery}
      nodeTypes={nodeTypes}
      setNodeTypes={setNodeTypes}
      relationshipTypes={relationshipTypes}
      setRelationshipTypes={setRelationshipTypes}
      relationshipStatuses={relationshipStatuses}
      setRelationshipStatuses={setRelationshipStatuses}
      verificationStatuses={verificationStatuses}
      setVerificationStatuses={setVerificationStatuses}
      nodeTypeOptions={nodeTypeOptions}
      relationshipTypeOptions={relationshipTypeOptions}
      rightPanelOpen={rightPanelOpen}
      onCloseRightPanel={() => setRightPanelOpen(false)}
      errorPanel={errorPanel}
    />
  );
}

function DesktopView({
  traversal,
  selectedNode,
  onNodeSelect,
  query,
  setQuery,
  nodeTypes,
  setNodeTypes,
  relationshipTypes,
  setRelationshipTypes,
  relationshipStatuses,
  setRelationshipStatuses,
  verificationStatuses,
  setVerificationStatuses,
  nodeTypeOptions,
  relationshipTypeOptions,
  rightPanelOpen,
  onCloseRightPanel,
  errorPanel,
}: {
  traversal: TraversalResult | null;
  selectedNode: GraphNodeListItem | null;
  onNodeSelect: (id: string | null) => void;
  query: string;
  setQuery: (v: string) => void;
  nodeTypes: GraphNodeType[];
  setNodeTypes: (v: GraphNodeType[]) => void;
  relationshipTypes: GraphRelationshipType[];
  setRelationshipTypes: (v: GraphRelationshipType[]) => void;
  relationshipStatuses: GraphRelationshipStatus[];
  setRelationshipStatuses: (v: GraphRelationshipStatus[]) => void;
  verificationStatuses: string[];
  setVerificationStatuses: (v: string[]) => void;
  nodeTypeOptions: { value: string; label: string }[];
  relationshipTypeOptions: { value: string; label: string }[];
  rightPanelOpen: boolean;
  onCloseRightPanel: () => void;
  errorPanel: ReactElement | null;
}) {
  return (
    <div className="flex flex-1 overflow-hidden">
      <LeftPanel
        query={query}
        setQuery={setQuery}
        nodeTypes={nodeTypes}
        setNodeTypes={setNodeTypes}
        relationshipTypes={relationshipTypes}
        setRelationshipTypes={setRelationshipTypes}
        relationshipStatuses={relationshipStatuses}
        setRelationshipStatuses={setRelationshipStatuses}
        verificationStatuses={verificationStatuses}
        setVerificationStatuses={setVerificationStatuses}
        isCollapsed={false}
        onToggle={() => {}}
        nodeTypeOptions={nodeTypeOptions}
        relationshipTypeOptions={relationshipTypeOptions}
      />
      <div className="flex-1 flex flex-col min-w-0">
        <GraphCanvas result={traversal} onNodeSelect={onNodeSelect} />
        <div className="border-t border-circuit-border bg-circuit-surface/60 px-4 py-2 flex items-center justify-between text-[10px] font-mono text-circuit-muted">
          <span>{traversal?.node_count ?? 0} nodes &middot; {traversal?.relationship_count ?? 0} relationships</span>
        </div>
        {errorPanel}
      </div>
      {rightPanelOpen && selectedNode && (
        <RightPanel
          selectedNode={selectedNode}
          onClose={onCloseRightPanel}
        />
      )}
    </div>
  );
}

function MobileView({
  nodes,
  query,
  setQuery,
  onNodeSelect,
  onTraverse,
  selectedNode,
  bottomSheetOpen,
  onCloseBottomSheet,
  filterCount,
}: {
  nodes: GraphNodeListItem[];
  query: string;
  setQuery: (v: string) => void;
  onNodeSelect: (id: string | null) => void;
  onTraverse: (id: string) => void;
  selectedNode: GraphNodeListItem | null;
  bottomSheetOpen: boolean;
  onCloseBottomSheet: () => void;
  filterCount: number;
}) {
  return (
    <div className="flex flex-1 flex-col relative">
      <div className="sticky top-0 z-20 bg-circuit-bg/90 backdrop-blur border-b border-circuit-border px-4 py-2.5 flex items-center gap-3">
        <Search className="h-4 w-4 text-circuit-faint" />
        <input
          className="flex-1 bg-transparent text-sm text-circuit-text placeholder:text-circuit-faint/70"
          placeholder="Search nodes…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button
          className="p-1.5 rounded text-circuit-muted hover:text-circuit-sage-dark"
          title="Filters"
        >
          <LayoutList className="h-4 w-4" />
          {filterCount > 0 && (
            <span className="absolute -top-1 -right-1 h-5 w-5 rounded-full bg-circuit-sage text-[#0a160f] text-[9px] font-bold flex items-center justify-center">
              {filterCount}
            </span>
          )}
        </button>
      </div>
      <div className="flex-1 overflow-y-auto p-4">
        {nodes.length === 0 ? (
          <div className="text-center py-10 text-circuit-muted">
            <p className="text-xs font-mono">No nodes found.</p>
          </div>
        ) : (
          <div className="space-y-2">
            {nodes.map((node) => (
              <div
                key={node.id}
                onClick={() => {
                  onNodeSelect(node.id);
                  void onTraverse(node.id);
                }}
                className="flex items-start gap-2 p-3 rounded-xl border border-transparent cursor-pointer hover:bg-circuit-overlay hover:border-circuit-border/40 transition-colors"
              >
                <div className="shrink-0 h-8 w-8 rounded-lg border border-circuit-border/60 flex items-center justify-center bg-circuit-surface text-circuit-sage-dark text-sm">
                  {node.entity_type.charAt(0)}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-circuit-text truncate">{node.display_name}</p>
                  <p className="text-[10px] text-circuit-muted truncate">{node.entity_type}</p>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
      <MobileBottomSheet
        isOpen={bottomSheetOpen}
        onClose={onCloseBottomSheet}
        selectedNode={selectedNode}
        selectedRelationship={null}
      />
    </div>
  );
}
