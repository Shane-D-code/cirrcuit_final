import { X } from 'lucide-react';
import type { GraphNodeListItem } from '@/types/knowledge-graph';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';

interface RightPanelProps {
  selectedNode: GraphNodeListItem | null;
  onClose: () => void;
}

function statusVariant(status: string) {
  switch (status) {
    case 'VERIFIED': return 'emerald';
    case 'PROPOSED': return 'amber';
    case 'UNDER_REVIEW': return 'cyan';
    case 'REJECTED': return 'danger';
    default: return 'neutral';
  }
}

export function RightPanel({ selectedNode, onClose }: RightPanelProps) {
  return (
    <aside className="w-[380px] flex-shrink-0 flex flex-col border-l border-circuit-border bg-circuit-surface/85 backdrop-blur-sm">
      <div className="flex items-center justify-between px-4 py-3 border-b border-circuit-border">
        <h2 className="text-[11px] font-mono font-medium uppercase tracking-tighter text-circuit-sage-dark">
          Details
        </h2>
        <button
          className="p-1.5 rounded text-circuit-muted hover:text-circuit-text transition-colors"
          aria-label="Close details"
          onClick={onClose}
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {selectedNode ? <NodeCard node={selectedNode} /> : <EmptyState />}
      </div>
    </aside>
  );
}

function EmptyState() {
  return (
    <div className="flex h-full flex-col items-center justify-center text-circuit-muted">
      <p className="text-xs font-mono">Select a node to inspect its details.</p>
    </div>
  );
}

function NodeCard({ node }: { node: GraphNodeListItem }) {
  return (
    <Card className="p-4">
      <div className="flex items-start gap-3">
        <div className="shrink-0">
          <div
            className="h-10 w-10 rounded-xl border border-circuit-border/60 flex items-center justify-center bg-circuit-raised text-circuit-sage-dark text-[14px]"
          >
            {node.entity_type.charAt(0)}
          </div>
        </div>
        <div className="flex-1">
          <p className="text-[11px] font-mono font-medium uppercase tracking-tighter text-circuit-muted mb-0.5">
            {node.entity_type}
          </p>
          <p className="text-sm font-medium text-circuit-text truncate">{node.display_name}</p>
          {node.is_global_reference && (
            <span className="mt-1 inline-flex items-center gap-1 text-[10px] text-circuit-sage-dark font-mono">
              Global reference
            </span>
          )}
        </div>
      </div>

      <div className="mt-4 flex items-end gap-2">
        <Badge variant={statusVariant(node.node_status)}>{node.node_status}</Badge>
        <span className="ml-auto text-[10px] font-mono text-circuit-faint">
          {node.source_type ?? '—'}
        </span>
      </div>

      <div className="mt-4 space-y-2">
        <h3 className="text-[10px] font-mono font-medium uppercase tracking-tighter text-circuit-muted">
          Connected entities
        </h3>
        <p className="text-xs text-circuit-muted">
          Relationships are shown on the graph canvas. Edge styling indicates status:
          solid = verified, dashed = proposed / under review.
        </p>
      </div>
    </Card>
  );
}
