import { useState, useCallback } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Share2, CircleDot, Folder } from 'lucide-react';
import { knowledgeGraphService } from '@/features/knowledge-graph/api.service';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { SearchBar } from '@/components/workspace/SearchBar';

export function GraphExplorerPage() {
  const [search, setSearch] = useState('');
  const [entityType, setEntityType] = useState<string | null>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [selectedNode, setSelectedNode] = useState<any>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [connections, setConnections] = useState<any[]>([]);
  const [isTraversing, setIsTraversing] = useState(false);

  const nodeTypesQuery = useQuery({
    queryKey: ['graph', 'node-types'],
    queryFn: () => knowledgeGraphService.nodeTypes(),
    staleTime: 60_000,
  });

  const nodesQuery = useQuery({
    queryKey: ['graph', 'nodes', search, entityType],
    queryFn: async () =>
      knowledgeGraphService.listNodes({
        search: search || undefined,
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        entity_type: (entityType as any) || undefined,
      }),
    staleTime: 15_000,
  });

  const nodes = nodesQuery.data ?? [];

  const fetchConnections = useCallback(async (nodeId: string) => {
    const [conns, evidence] = await Promise.all([
      knowledgeGraphService.getNodeConnections(nodeId),
      knowledgeGraphService.getNodeEvidence(nodeId).catch(() => []),
    ]);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    setConnections([...conns, ...(evidence as any[])]);
  }, []);

  const handleTraverse = async (nodeId: string) => {
    setIsTraversing(true);
    try {
      const result = await knowledgeGraphService.traverse({ start_node_id: nodeId });
      setConnections(result.relationships ?? []);
      setSelectedNode(result.starting_node);
    } catch {
      // traversal failed; connections remain empty
    } finally {
      setIsTraversing(false);
    }
  };

  if (nodesQuery.isPending) {
    return <LoadingState label="Loading knowledge graph…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-4 md:grid-cols-12">
        <div className="md:col-span-3 lg:col-span-2">
          <Card className="overflow-hidden">
            <div className="border-b border-circuit-border/70 px-5 py-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Controls
              </h3>
            </div>
            <div className="p-5 space-y-4">
              <div className="space-y-2">
                <SearchBar
                  placeholder="Search nodes…"
                  value={search}
                  onChange={setSearch}
                />
              </div>
              <div className="space-y-2">
                <label className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
                  Node type
                </label>
                <select
                  value={entityType ?? ''}
                  onChange={(e) => setEntityType(e.target.value || null)}
                  className="w-full rounded-md border border-circuit-border bg-circuit-card px-3 py-2 text-sm text-circuit-text focus:border-circuit-primary focus:outline-none focus:ring-1 focus:ring-circuit-primary"
                >
                  <option value="">All types</option>
                  {(nodeTypesQuery.data ?? []).map((t) => (
                    <option key={t.value} value={t.value}>
                      {t.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </Card>
        </div>

        <div className="md:col-span-9 lg:col-span-10">
          <Card className="overflow-hidden flex flex-col h-full">
            <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <Folder className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                    Graph explorer
                  </h3>
                </div>
                <p className="mt-0.5 text-sm text-circuit-text">
                  {nodes.length} node{nodes.length !== 1 ? 's' : ''} visible
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => knowledgeGraphService.relationshipTypes()}
                  className="flex items-center gap-1.5 rounded-md border border-circuit-border bg-circuit-card px-3 py-2 text-[10px] font-mono text-circuit-secondary transition-colors hover:bg-circuit-surface"
                  title="Reference: relationship types"
                >
                  <Share2 className="h-3 w-3" aria-hidden="true" />
                </button>
              </div>
            </div>
            <div className="flex-1 overflow-auto">
              {nodes.length === 0 ? (
                <div className="p-6 text-center">
                  <EmptyState
                    compact
                    icon={Folder}
                    title="No graph nodes"
                    description="Register facilities, processes or materials to populate the knowledge graph."
                  />
                </div>
              ) : (
                <DataTable
                  columns={[
                    {
                      key: 'display_name',
                      label: 'Entity',
                      render: (_v, row) => (
                        <button
                          onClick={() => {
                            setSelectedNode(row);
                            fetchConnections(row.id);
                          }}
                          className="text-sm font-medium text-circuit-text hover:text-circuit-primary flex items-center gap-1.5"
                        >
                          {row.display_name}
                          <CircleDot className="h-3 w-3" aria-hidden="true" />
                        </button>
                      ),
                    },
                    { key: 'entity_type', label: 'Type' },
                    { key: 'node_status', label: 'Status' },
                  ]}
                  data={nodes}
                  getRowKey={(row) => (row as { id: string }).id}
                />
              )}
            </div>
          </Card>

          {selectedNode && (
            <Card className="mt-6 p-0 overflow-hidden">
              <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <CircleDot className="h-3 w-3 text-circuit-secondary" aria-hidden="true" />
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                    Connections — {selectedNode.display_name}
                  </h3>
                </div>
                <button
                  onClick={() => handleTraverse(selectedNode.id)}
                  disabled={isTraversing}
                  className="flex items-center gap-1.5 rounded-md border border-circuit-border bg-circuit-card px-3 py-1.5 text-xs font-mono text-circuit-secondary transition-colors hover:bg-circuit-surface disabled:opacity-60"
                  title="Expand connected nodes"
                >
                  {isTraversing ? (
                    <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-circuit-primary border-t-transparent" aria-hidden="true" />
                  ) : (
                    <Share2 className="h-3 w-3" aria-hidden="true" />
                  )}
                  {isTraversing ? 'Expanding…' : 'Traverse'}
                </button>
              </div>
              <div className="overflow-auto">
                <DataTable
                  columns={[
                    {
                      key: 'target_node_id',
                      label: 'Connected node',
                      render: (_v, row) => (
                        <span className="text-sm font-medium text-circuit-text truncate max-w-[160px]">
                          {row.target_node_id || '—'}
                        </span>
                      ),
                    },
                    {
                      key: 'relationship_type',
                      label: 'Relationship',
                      render: (_v, row) => (
                        <span className="text-sm font-mono text-circuit-secondary">
                          {row.relationship_type}
                        </span>
                      ),
                    },
                    {
                      key: 'relationship_status',
                      label: 'Status',
                      render: (_v, row) => (
                        <Badge variant="neutral" className="text-[10px]">
                          {row.relationship_status}
                        </Badge>
                      ),
                    },
                    {
                      key: 'verification_status',
                      label: 'Verification',
                      render: (_v, row) => (
                        <Badge variant="indigo" className="text-[10px]">
                          {row.verification_status}
                        </Badge>
                      ),
                    },
                  ]}
                  data={connections}
                  getRowKey={(row) => (row as { id: string }).id || (row as { target_node_id: string }).target_node_id}
                  emptyIcon={CircleDot}
                  emptyTitle="No connections"
                  emptyDescription="This node has no connected relationships."
                />
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
