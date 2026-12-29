/* eslint-disable @typescript-eslint/no-explicit-any */
import {
  useEffect,
  useRef,
  useState,
} from 'react';
import cytoscape, {
  type Core,
  type ElementDefinition,
} from 'cytoscape';
import { useQuery } from '@tanstack/react-query';
import {
  Microscope,
  Network,
} from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { useAuthStore } from '@/stores/authStore';
import { getApiError } from '@/utils/apiError';
import { knowledgeGraphService } from '../api.service';
import type {
  GraphNodeRead,
  GraphNodeType,
  GraphRelationshipRead,
} from '@/types/knowledge-graph';



const NODE_COLORS: Record<string, string> = {
  ORGANISATION: '#0ea5e9',
  FACILITY: '#10b981',
  INDUSTRIAL_PROCESS: '#8b5cf6',
  MATERIAL_CONCEPT: '#f59e0b',
  MATERIAL_CATEGORY: '#a855f7',
  RAW_MATERIAL: '#ef4444',
  INTERMEDIATE_MATERIAL: '#f97316',
  FINISHED_PRODUCT: '#3b82f6',
  WASTE_STREAM: '#6b7280',
  BYPRODUCT: '#84cc16',
  RECOVERED_RESOURCE: '#22c55e',
  INDUSTRIAL_APPLICATION: '#06b6d4',
  APPLICATION_CATEGORY: '#c084fc',
  MATERIAL_PROFILE: '#ec4899',
  MATERIAL_PROPERTY_OBSERVATION: '#6366f1',
  EVIDENCE_RECORD: '#14b8a6',
  APPLICATION_ASSESSMENT: '#f43f5e',
  PATHWAY: '#eab308',
  PATHWAY_STAGE: '#f97316',
  RESOURCE_FLOW: '#0891b2',
  USER: '#64748b',
  GLOBAL_REFERENCE: '#94a3b8',
};

const EDGE_COLORS: Record<string, string> = {
  OWNS: '#0ea5e9',
  OPERATES: '#10b981',
  LOCATED_AT: '#8b5cf6',
  PART_OF: '#f59e0b',
  MANAGES: '#a855f7',
  OPERATES_PROCESS: '#ef4444',
  USES_INPUT: '#f97316',
  GENERATES_OUTPUT: '#3b82f6',
  GENERATES_BYPRODUCT: '#84cc16',
  GENERATES_WASTE: '#6b7280',
  TREATS: '#22c55e',
  PROCESSES: '#06b6d4',
  TRANSFORMS: '#c084fc',
  RECovers: '#ec4899',
  DERIVED_FROM: '#14b8a6',
  CONTAINS: '#6366f1',
  PRODUCES: '#f43f5e',
  REPLACES: '#eab308',
  RECOVERED_FROM: '#f97316',
  CLASSIFIED_AS: '#0891b2',
  POTENTIALLY_USED_IN: '#6b7280',
  EVALUATED_FOR: '#10b981',
  MEETS_CHECKED_REQUIREMENTS_FOR: '#22c55e',
  DOES_NOT_MEET_CHECKED_REQUIREMENTS_FOR: '#ef4444',
  REQUIRES_FURTHER_TESTING_FOR: '#f59e0b',
  SUPPORTED_BY: '#0ea5e9',
  VERIFIED_BY: '#10b981',
  ASSESSED_USING: '#8b5cf6',
  POTENTIAL_RESOURCE_SOURCE_FOR: '#6b7280',
  POTENTIAL_RESOURCE_RECEIVER_FOR: '#6b7280',
  TRANSFERRED_TO: '#10b981',
  TRANSFORMED_FOR: '#84cc16',
};

function getNodeColor(type: string | undefined): string {
  return NODE_COLORS[type ?? ''] ?? '#64748b';
}

function getEdgeColor(type: string | undefined): string {
  return EDGE_COLORS[type ?? ''] ?? '#94a3b8';
}

export function CytoscapeGraphExplorer() {
  const cyRef = useRef<Core | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [nodes, setNodes] = useState<GraphNodeRead[]>([]);
  const [relationships, setRelationships] = useState<GraphRelationshipRead[]>([]);
  const [selectedNode, setSelectedNode] = useState<GraphNodeRead | null>(null);
  const [selectedRelationship, setSelectedRelationship] = useState<
    GraphRelationshipRead | null
  >(null);
  const [isLoading, setIsLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [nodeTypeFilter, setNodeTypeFilter] = useState<GraphNodeType | null>(null);
  const [showPotential, setShowPotential] = useState(true);
  const [showActual, setShowActual] = useState(true);
  const [maxDepth, setMaxDepth] = useState(2);
  const [nodeTypes, setNodeTypes] = useState<string[]>([]);

  const canWrite = useAuthStore((state) => {
    const role = state.user?.role;
    return role === 'ADMIN' || role === 'ANALYST' || role === 'OPERATOR';
  });

  // ── Load node types reference ──
  const nodeTypesQuery = useQuery({
    queryKey: ['graph', 'node-types'],
    queryFn: () => knowledgeGraphService.nodeTypes(),
    staleTime: 60_000,
  });

  useEffect(() => {
    if (nodeTypesQuery.data) {
      setNodeTypes(nodeTypesQuery.data.map((t) => t.value));
    }
  }, [nodeTypesQuery.data]);

  // ── Load all nodes ──
  const nodesQuery = useQuery({
    queryKey: ['graph', 'nodes', searchQuery, nodeTypeFilter],
    queryFn: async () => {
      const response = await knowledgeGraphService.listNodes({
        search: searchQuery || undefined,
        entity_type: nodeTypeFilter || undefined,
        page: 1,
        page_size: 200,
      });
      return response;
    },
    staleTime: 15_000,
  });

  // ── Load all relationships ──
  const relsQuery = useQuery({
    queryKey: ['graph', 'relationships'],
    queryFn: async () => {
      const response = await knowledgeGraphService.listRelationships({
        page: 1,
        page_size: 500,
      });
      return response;
    },
    staleTime: 15_000,
  });

  useEffect(() => {
    if (nodesQuery.data) {
      const data = nodesQuery.data as any;
      setNodes(Array.isArray(data) ? data : data.items ?? []);
    }
    if (nodesQuery.error) {
      console.error(getApiError(nodesQuery.error).message);
    }
  }, [nodesQuery.data, nodesQuery.error]);

  useEffect(() => {
    if (relsQuery.data) {
      const data = relsQuery.data as any;
      setRelationships(Array.isArray(data) ? data : data.items ?? []);
    }
    if (relsQuery.error) {
      console.error(getApiError(relsQuery.error).message);
    }
  }, [relsQuery.data, relsQuery.error]);

  // ── Initialize Cytoscape ──
  useEffect(() => {
    if (!containerRef.current) return;
    let cy: any;
    try {
      cy = (cytoscape as any)({
        container: containerRef.current,
        elements: [],
        style: [
          {
            selector: 'node',
            style: {
              'background-color': (ele: any) => getNodeColor(ele.data('type')),
              label: (ele: any) => ele.data('label'),
              'text-valign': 'center',
              'color': '#e2e8f0',
              'text-outline-width': 2,
              'text-outline-color': '#0f172a',
              'font-size': 10,
              'width': 40,
              'height': 40,
              'border-width': 2,
              'border-color': '#334155',
              'text-wrap': 'wrap',
              'text-max-width': 80,
            },
          },
          {
            selector: 'edge',
            style: {
              'width': (ele: any) =>
                ele.data('verified') === 'VERIFIED' ? 3 : 2,
              'line-color': (ele: any) => getEdgeColor(ele.data('type')),
              'target-arrow-color': (ele: any) => getEdgeColor(ele.data('type')),
              'target-arrow-shape': 'triangle',
              'curve-style': 'bezier',
              'label': (ele: any) => ele.data('label'),
              'font-size': 8,
              'color': '#94a3b8',
              'text-rotation': 'autorotate',
            },
          },
          {
            selector: '.highlighted',
            style: {
              'border-width': 3,
              'border-color': '#22d3ee',
              'background-color': (ele: any) => getNodeColor(ele.data('type')),
            },
          },
          {
            selector: '.faded',
            style: {
              opacity: 0.25,
            },
          },
        ],
        layout: {
          name: 'cose',
          padding: 10,
          nodeRepulsion: 4500,
          idealEdgeLength: 120,
          elasticCompounding: false,
        },
        wheelSensitivity: 0.2,
        boxSelectionEnabled: true,
        autoungrabify: false,
        autolock: false,
      });

      cyRef.current = cy;
    } catch {
      // Cytoscape initialization may fail in test environments (jsdom).
      // The graph will still render data-driven UI without interactive canvas.
    }

    // Node selection handler
    cy.on('tap', 'node', (evt: any) => {
      const node = evt.target;
      const nodeId = node.data('id');
      const found = nodes.find((n) => n.id === nodeId);
      if (found) {
        setSelectedNode(found);
        setSelectedRelationship(null);
        cy.elements().removeClass('highlighted faded');
        node.addClass('highlighted');
        // Highlight connected edges
        node.connectedEdges().addClass('highlighted');
        node.connectedEdges().forEach((edge: any) => {
          const target = edge.target().id();
          const source = edge.source().id();
          const neighborId = target === nodeId ? source : target;
          cy.getElementById(neighborId).addClass('highlighted');
        });
        cy.nodes().not(node).not(node.neighborhood().nodes()).addClass('faded');
        cy.edges().not(node.connectedEdges()).addClass('faded');
      }
    });

    // Edge selection handler
    cy.on('tap', 'edge', (evt: any) => {
      const edge = evt.target;
      const edgeId = edge.data('id');
      const found = relationships.find((r) => r.id === edgeId);
      if (found) {
        setSelectedRelationship(found);
        setSelectedNode(null);
        cy.elements().removeClass('highlighted faded');
        edge.addClass('highlighted');
        edge.source().addClass('highlighted');
        edge.target().addClass('highlighted');
      }
    });

    // Background tap clears selection
    cy.on('tap', (evt: any) => {
      if (evt.target === cy) {
        setSelectedNode(null);
        setSelectedRelationship(null);
        cy.elements().removeClass('highlighted faded');
      }
    });

    return () => {
      cy.destroy();
      cyRef.current = null;
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Render graph when data changes ──
  useEffect(() => {
    const filteredNodes = nodes.filter((n) => {
      if (nodeTypeFilter && n.entity_type !== nodeTypeFilter) return false;
      if (searchQuery && !n.display_name.toLowerCase().includes(searchQuery.toLowerCase())) return false;
      return true;
    });

    const elements: ElementDefinition[] = [];

    filteredNodes.forEach((n) => {
      elements.push({
        group: 'nodes',
        data: {
          id: n.id,
          label: n.display_name,
          type: n.entity_type,
          status: n.node_status,
          is_global: n.organisation_id == null,
        },
        classes: n.node_status === 'PROPOSED' ? 'proposed' : '',
      });
    });

    relationships.forEach((r) => {
      const sourceNode = nodes.find((n) => n.id === r.source_node_id);
      const targetNode = nodes.find((n) => n.id === r.target_node_id);
      if (!sourceNode || !targetNode) return;
      if (
        (nodeTypeFilter &&
          !(sourceNode.entity_type === nodeTypeFilter ||
            targetNode.entity_type === nodeTypeFilter)) ||
        (searchQuery &&
          !sourceNode.display_name.toLowerCase().includes(searchQuery.toLowerCase()) &&
          !targetNode.display_name.toLowerCase().includes(searchQuery.toLowerCase()))
      ) {
        return;
      }
      const isPotential =
        r.relationship_type === 'POTENTIAL_RESOURCE_SOURCE_FOR' ||
        r.relationship_type === 'POTENTIAL_RESOURCE_RECEIVER_FOR';
      const isActual =
        r.relationship_type === 'TRANSFERRED_TO' ||
        r.relationship_type === 'TRANSFORMED_FOR';
      if (!showPotential && isPotential) return;
      if (!showActual && isActual) return;
      elements.push({
        group: 'edges',
        data: {
          id: r.id,
          source: r.source_node_id,
          target: r.target_node_id,
          label: r.relationship_type,
          type: r.relationship_type,
          status: r.relationship_status,
          verified: r.verification_status,
          is_potential: isPotential,
          is_actual: isActual,
        },
      });
    });

    const cy = cyRef.current;
    if (cy) {
      cy.json({ elements });
      cy.layout({ name: 'cose' }).run();
    }
    setIsLoading(false);
  }, [nodes, relationships, nodeTypeFilter, searchQuery, showPotential, showActual]);

  if (isLoading) {
    return (
      <Card className="p-8 text-center">
        <Network className="mx-auto h-6 w-6 text-circuit-faint animate-pulse" aria-hidden="true" />
        <p className="mt-2 text-sm text-circuit-muted">Loading graph…</p>
      </Card>
    );
  }

  return (
    <div className="h-full flex flex-col overflow-hidden">
      {/* Toolbar */}
      <div className="flex items-center justify-between gap-3 border-b border-circuit-border/60 px-3 py-2 bg-circuit-surface/50 shrink-0">
        <div className="flex items-center gap-2 shrink-0">
          <Network className="h-3.5 w-3.5 text-circuit-sage-dark" aria-hidden="true" />
          <h3 className="text-xs font-semibold uppercase tracking-[0.14em] text-circuit-text">
            Knowledge Graph Explorer
          </h3>
        </div>

        <div className="flex items-center gap-2 shrink-0 flex-1 min-w-0">
          <Input
            label="Search nodes"
            placeholder="Search nodes…"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full text-xs"
          />
        </div>

        <div className="flex items-center gap-1 shrink-0">
          <label className="text-[10px] text-circuit-faint uppercase tracking-[0.1em]">
            Depth
          </label>
          <select
            value={maxDepth}
            onChange={(e) => setMaxDepth(Number(e.target.value))}
            className="text-xs rounded border border-circuit-border bg-circuit-surface px-1.5 py-1"
          >
            {[1, 2, 3, 4, 5].map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-1 shrink-0">
          <label className="text-[10px] text-circuit-faint uppercase tracking-[0.1em]">
            Type
          </label>
          <select
            value={nodeTypeFilter ?? ''}
            onChange={(e) =>
              setNodeTypeFilter((e.target.value || null) as GraphNodeType | null)
            }
            className="text-xs rounded border border-circuit-border bg-circuit-surface px-1.5 py-1"
          >
            <option value="">All types</option>
            {nodeTypes.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-1 shrink-0">
          <Button
            size="sm"
            variant={showPotential ? 'secondary' : 'ghost'}
            onClick={() => setShowPotential((p) => !p)}
          >
            Potential flows
          </Button>
          <Button
            size="sm"
            variant={showActual ? 'secondary' : 'ghost'}
            onClick={() => setShowActual((a) => !a)}
          >
            Actual flows
          </Button>
        </div>

      </div>

      {/* Graph canvas */}
      <div className="flex-1 relative overflow-hidden bg-[#0f172a]">
        <div ref={containerRef} className="absolute inset-0" />
        {selectedNode && (
          <div className="absolute top-4 left-4 z-10 flex items-center gap-2 px-3 py-2 rounded-lg border border-circuit-sage/30 bg-circuit-sage-light text-xs text-circuit-sage-dark">
            <Microscope className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="font-medium">{selectedNode.display_name}</span>
            <Badge variant="cyan">
              {selectedNode.entity_type}
            </Badge>
          </div>
        )}
      </div>

      {/* Right detail panel */}
      <div className="w-80 border-l border-circuit-border/60 bg-circuit-surface flex flex-col shrink-0">
        <div className="p-3 border-b border-circuit-border/60">
          <h3 className="text-xs font-semibold uppercase tracking-[0.14em] text-circuit-faint">
            {selectedNode ? 'Node details' : 'Relationship details'}
          </h3>
        </div>

        <div className="overflow-y-auto p-3 space-y-3">
          {selectedNode ? (
            <div className="space-y-3">
              <div>
                <p className="text-[10px] font-medium text-circuit-text">
                  {selectedNode.display_name}
                </p>
                <Badge variant={getStatusTone(selectedNode.node_status)}>
                  {selectedNode.node_status}
                </Badge>
              </div>
              <dl className="space-y-2 text-xs">
                <div className="flex justify-between gap-2 border-b border-circuit-border/50 pb-1">
                  <span className="text-circuit-faint">Entity type</span>
                  <span className="font-mono text-circuit-text">{selectedNode.entity_type}</span>
                </div>
                <div className="flex justify-between gap-2 border-b border-circuit-border/50 pb-1">
                  <span className="text-circuit-faint">Canonical identifier</span>
                  <span className="font-mono text-circuit-text truncate">
                    {selectedNode.canonical_identifier || '—'}
                  </span>
                </div>
                <div className="flex justify-between gap-2 border-b border-circuit-border/50 pb-1">
                  <span className="text-circuit-faint">Source type</span>
                  <span className="font-mono text-circuit-text">
                    {selectedNode.source_type || '—'}
                  </span>
                </div>
                <div className="flex justify-between gap-2 border-b border-circuit-border/50 pb-1">
                  <span className="text-circuit-faint">Scope</span>
                  <span className="font-mono text-circuit-text">
                    {selectedNode.organisation_id ? 'Organisation' : 'Global reference'}
                  </span>
                </div>
                <div className="flex justify-between gap-2 border-b border-circuit-border/50 pb-1">
                  <span className="text-circuit-faint">Description</span>
                  <span className="text-circuit-text break-all">
                    {selectedNode.description || '—'}
                  </span>
                </div>
              </dl>

              <div className="pt-2 border-t border-circuit-border/60 space-y-2">
                <p className="text-[10px] font-medium text-circuit-faint uppercase tracking-[0.1em]">
                  Connected relationships
                </p>
                {relationships
                  .filter(
                    (r) =>
                      r.source_node_id === selectedNode!.id ||
                      r.target_node_id === selectedNode!.id,
                  )
                  .map((r) => {
                    const isSource = r.source_node_id === selectedNode!.id;
                    const other = nodes.find(
                      (n) => n.id === (isSource ? r.target_node_id : r.source_node_id),
                    );
                    return (
                      <div
                        key={r.id}
                        className="rounded border border-circuit-border/50 bg-circuit-void/25 p-2 cursor-pointer hover:bg-circuit-surface/50"
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedRelationship(r);
                          setSelectedNode(null);
                        }}
                      >
                        <div className="flex items-center justify-between gap-1 mb-1">
                          <span className="text-[10px] font-mono text-circuit-text">
                            {r.relationship_type}
                          </span>
                          <Badge variant="neutral">
                            {r.verification_status}
                          </Badge>
                        </div>
                        <div className="flex items-center gap-1 text-[10px] text-circuit-muted">
                          <span className="font-mono">{isSource ? '→' : '←'}</span>
                          <span className="truncate max-w-[120px]">
                            {other?.display_name || 'Unknown'}
                          </span>
                        </div>
                      </div>
                    );
                  })}
              </div>
            </div>
          ) : selectedRelationship ? (
            <div className="space-y-3">
              <div>
                <p className="text-[10px] font-medium text-circuit-text">
                  {selectedRelationship.relationship_type}
                </p>
                <Badge variant={getStatusTone(selectedRelationship.verification_status)}>
                  {selectedRelationship.verification_status}
                </Badge>
              </div>
              <dl className="space-y-2 text-xs">
                <div className="flex justify-between gap-2 border-b border-circuit-border/50 pb-1">
                  <span className="text-circuit-faint">Source node</span>
                  <span className="font-mono text-circuit-text truncate">
                    {nodes.find((n) => n.id === selectedRelationship.source_node_id)?.display_name || '—'}
                  </span>
                </div>
                <div className="flex justify-between gap-2 border-b border-circuit-border/50 pb-1">
                  <span className="text-circuit-faint">Target node</span>
                  <span className="font-mono text-circuit-text truncate">
                    {nodes.find((n) => n.id === selectedRelationship.target_node_id)?.display_name || '—'}
                  </span>
                </div>
                <div className="flex justify-between gap-2 border-b border-circuit-border/50 pb-1">
                  <span className="text-circuit-faint">Status</span>
                  <span className="font-mono text-circuit-text">
                    {selectedRelationship.relationship_status}
                  </span>
                </div>
                <div className="flex justify-between gap-2 border-b border-circuit-border/50 pb-1">
                  <span className="text-circuit-faint">Evidence reference</span>
                  <span className="font-mono text-circuit-text">
                    {selectedRelationship.evidence_reference || '—'}
                  </span>
                </div>
              </dl>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center py-10 text-center">
              <Network className="h-8 w-8 text-circuit-faint" aria-hidden="true" />
              <p className="mt-2 text-sm text-circuit-muted">
                Select a node to explore its connections
              </p>
            </div>
          )}
        </div>

        <div className="p-3 border-t border-circuit-border/60 bg-circuit-void/25">
          {canWrite && selectedNode ? (
            <p className="text-[10px] text-circuit-muted">
              Node creation and relationship creation coming soon.
            </p>
          ) : null}
        </div>
      </div>
    </div>
  );
}

function getStatusTone(status: string): 'emerald' | 'cyan' | 'amber' | 'danger' | 'neutral' {
  switch (status) {
    case 'ACTIVE':
    case 'VERIFIED':
      return 'emerald';
    case 'PENDING_REVIEW':
    case 'UNDER_REVIEW':
      return 'cyan';
    case 'PROPOSED':
      return 'amber';
    case 'REJECTED':
      return 'danger';
    default:
      return 'neutral';
  }
}
