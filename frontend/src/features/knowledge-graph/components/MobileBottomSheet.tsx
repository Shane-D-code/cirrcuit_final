import { X, ChevronUp } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Card } from '@/components/ui/Card';
import type { GraphNodeListItem, GraphRelationshipRead } from '@/types/knowledge-graph';

interface MobileBottomSheetProps {
  isOpen: boolean;
  onClose: () => void;
  selectedNode: GraphNodeListItem | null;
  selectedRelationship: GraphRelationshipRead | null;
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

export function MobileBottomSheet({
  isOpen,
  onClose,
  selectedNode,
  selectedRelationship,
}: MobileBottomSheetProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex flex-col">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={onClose}
        aria-hidden="true"
      />
      {/* Sheet */}
      <div className="relative flex-1 flex flex-col bg-circuit-surface border-t border-circuit-border shadow-panel transform transition-transform duration-300 translate-y-0">
        <div className="flex items-center justify-between px-4 py-3 border-b border-circuit-border">
          <h2 className="text-[11px] font-mono font-medium uppercase tracking-tighter text-circuit-sage-dark">
            {selectedRelationship ? 'Relationship' : 'Node'}
          </h2>
          <button
            className="p-1.5 rounded text-circuit-muted hover:text-circuit-text transition-colors"
            aria-label="Close"
            onClick={onClose}
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {selectedRelationship ? (
            <RelationshipCard relationship={selectedRelationship} />
          ) : selectedNode ? (
            <NodeCard node={selectedNode} />
          ) : null}
        </div>
        <div className="px-4 py-3 border-t border-circuit-border">
          <button
            className="w-full flex items-center justify-center gap-2 text-sm font-medium text-circuit-sage-dark hover:text-circuit-sage-dark"
            onClick={onClose}
          >
            <ChevronUp className="h-4 w-4" /> Close details
          </button>
        </div>
      </div>
    </div>
  );
}

function NodeCard({ node }: { node: GraphNodeListItem }) {
  return (
    <Card className="p-4">
      <p className="text-[10px] font-mono font-medium uppercase tracking-tighter text-circuit-muted mb-1">
        {node.entity_type}
      </p>
      <p className="text-base font-medium text-circuit-text truncate mb-2">
        {node.display_name}
      </p>
      <div className="flex items-center gap-2 mb-3">
        <Badge variant={statusVariant(node.node_status)}>{node.node_status}</Badge>
        {node.is_global_reference && (
          <Badge variant="neutral">Global</Badge>
        )}
      </div>
      <p className="text-xs text-circuit-muted">
        Organisation-scoped: {node.organisation_id ? 'Yes' : 'No (global reference)'}
      </p>
    </Card>
  );
}

function RelationshipCard({ relationship }: { relationship: GraphRelationshipRead }) {
  return (
    <Card className="p-4">
      <p className="text-[10px] font-mono font-medium uppercase tracking-tighter text-circuit-muted mb-1">
        {relationship.relationship_type}
      </p>
      <div className="flex items-end gap-2 mb-3">
        <Badge variant={statusVariant(relationship.relationship_status)}>
          {relationship.relationship_status}
        </Badge>
        <Badge variant="neutral">{relationship.verification_status}</Badge>
      </div>
      <p className="text-xs text-circuit-muted mb-3">
        {relationship.relationship_description ?? 'No description'}
      </p>
      <p className="text-xs text-circuit-muted">
        Evidence: {relationship.evidence_reference ?? '—'}
      </p>
    </Card>
  );
}
