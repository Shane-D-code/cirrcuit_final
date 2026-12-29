import { useState } from 'react';
import { Search, Filter, ChevronDown, ChevronUp, ChevronLeft } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { cn } from '@/utils/cn';
import type {
  GraphNodeType,
  GraphRelationshipStatus,
  GraphRelationshipType,
} from '@/types/knowledge-graph';

interface LeftPanelProps {
  query: string;
  setQuery: (value: string) => void;
  nodeTypes: GraphNodeType[];
  setNodeTypes: (types: GraphNodeType[]) => void;
  relationshipTypes: GraphRelationshipType[];
  setRelationshipTypes: (types: GraphRelationshipType[]) => void;
  relationshipStatuses: GraphRelationshipStatus[];
  setRelationshipStatuses: (statuses: GraphRelationshipStatus[]) => void;
  verificationStatuses: string[];
  setVerificationStatuses: (statuses: string[]) => void;
  isCollapsed: boolean;
  onToggle: () => void;
  nodeTypeOptions: Array<{ value: string; label: string }>;
  relationshipTypeOptions: Array<{ value: string; label: string }>;
}

const STATUS_OPTIONS: GraphRelationshipStatus[] = [
  'PROPOSED',
  'UNDER_REVIEW',
  'VERIFIED',
  'REJECTED',
  'EXPIRED',
  'RETIRED',
];

const VERIFICATION_OPTIONS = ['UNVERIFIED', 'PENDING', 'VERIFIED', 'EXTERNALLY_VERIFIED'] as const;

type FilterPanel = 'node' | 'relationship' | 'status' | 'verification' | null;

export function LeftPanel({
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
  isCollapsed,
  onToggle,
  nodeTypeOptions,
  relationshipTypeOptions,
}: LeftPanelProps) {
  const [openFilter, setOpenFilter] = useState<FilterPanel>(null);

  const toggleNode = (value: GraphNodeType) => {
    setNodeTypes(
      nodeTypes.includes(value)
        ? nodeTypes.filter((t) => t !== value)
        : [...nodeTypes, value],
    );
  };

  const toggleRelationship = (value: GraphRelationshipType) => {
    setRelationshipTypes(
      relationshipTypes.includes(value)
        ? relationshipTypes.filter((t) => t !== value)
        : [...relationshipTypes, value],
    );
  };

  const toggleStatus = (value: GraphRelationshipStatus) => {
    setRelationshipStatuses(
      relationshipStatuses.includes(value)
        ? relationshipStatuses.filter((s) => s !== value)
        : [...relationshipStatuses, value],
    );
  };

  const toggleVerification = (value: string) => {
    setVerificationStatuses(
      verificationStatuses.includes(value)
        ? verificationStatuses.filter((s) => s !== value)
        : [...verificationStatuses, value],
    );
  };

  const isSelected = (arr: readonly string[], value: string) => arr.includes(value);

  const filterCount =
    nodeTypes.length +
    relationshipTypes.length +
    relationshipStatuses.length +
    verificationStatuses.length;

  if (isCollapsed) {
    return (
      <div className="w-14 flex-shrink-0 border-r border-circuit-border bg-circuit-surface/80 backdrop-blur">
        <button
          className="w-full h-full flex items-center justify-center text-circuit-muted hover:text-circuit-sage-dark transition-colors"
          aria-label="Expand filters"
          onClick={onToggle}
        >
          <Filter className="h-5 w-5" />
        </button>
      </div>
    );
  }

  return (
    <aside className="w-[340px] flex-shrink-0 flex flex-col border-r border-circuit-border bg-circuit-surface/85 backdrop-blur-sm">
      <div className="flex items-center gap-2 px-4 py-3 border-b border-circuit-border">
        <h2 className="text-[11px] font-mono font-medium uppercase tracking-tighter text-circuit-sage-dark">
          Explorer
        </h2>
        <button
          className="ml-auto p-1.5 rounded text-circuit-muted hover:text-circuit-text transition-colors"
          aria-label="Collapse panel"
          onClick={onToggle}
        >
          <ChevronLeft className="h-4 w-4" />
        </button>
      </div>

      <div className="px-4 py-3 space-y-3">
        <div className="relative">
          <Search
            className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-circuit-faint"
          />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search nodes…"
            className="w-full pl-9 h-9 text-sm text-circuit-text bg-transparent placeholder:text-circuit-faint/70"
          />
        </div>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => setOpenFilter((openFilter === 'node' ? null : 'node'))}
          className="w-full justify-between text-[10px] px-3"
        >
          <span>Filters <span className="text-circuit-faint">({filterCount})</span></span>
          {openFilter === 'node' ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </Button>
      </div>

      {openFilter === 'node' && (
        <div className="px-4 pb-4 space-y-4 overflow-y-auto max-h-[60vh]">
          <section className="space-y-2">
            <div className="flex items-center justify-between px-2 mb-1">
              <span className="text-[10px] font-mono font-medium uppercase text-circuit-muted">
                Node types
              </span>
              <button
                className="p-1 rounded text-circuit-faint hover:text-circuit-text"
                onClick={() => setNodeTypes([])}
              >
                Clear
              </button>
            </div>
            <div className="grid grid-cols-2 gap-1.5">
              {nodeTypeOptions.map((opt) => (
                <button
                  key={opt.value}
                  onClick={() => toggleNode(opt.value as GraphNodeType)}
                  className={cn(
                    'px-2 py-1.5 rounded border text-[10px] font-mono leading-none uppercase',
                    isSelected(nodeTypes.map(String), opt.value)
                      ? 'border-circuit-sage/30 bg-circuit-sage-light text-circuit-sage-dark'
                      : 'border-circuit-border/50 text-circuit-muted hover:bg-white/[0.03]',
                  )}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </section>

          <section className="space-y-2 mt-3 border-t border-circuit-border/40 pt-3">
            <div className="flex items-center justify-between px-2 mb-1">
              <span className="text-[10px] font-mono font-medium uppercase text-circuit-muted">
                Relationships
              </span>
              <button
                className="p-1 rounded text-circuit-faint hover:text-circuit-text"
                onClick={() => setRelationshipTypes([])}
              >
                Clear
              </button>
            </div>
            <div className="grid grid-cols-2 gap-1.5">
              {relationshipTypeOptions.map((opt) => (
                <button
                  key={opt.value}
                  onClick={() => toggleRelationship(opt.value as GraphRelationshipType)}
                  className={cn(
                    'px-2 py-1.5 rounded border text-[10px] font-mono leading-none uppercase',
                    isSelected(relationshipTypes.map(String), opt.value)
                      ? 'border-circuit-cyan/60 bg-circuit-cyan/20 text-cyan-300'
                      : 'border-circuit-border/50 text-circuit-muted hover:bg-white/[0.03]',
                  )}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </section>

          <section className="space-y-2 mt-3 border-t border-circuit-border/40 pt-3">
            <div className="flex items-center justify-between px-2 mb-1">
              <span className="text-[10px] font-mono font-medium uppercase text-circuit-muted">
                Status
              </span>
              <button
                className="p-1 rounded text-circuit-faint hover:text-circuit-text"
                onClick={() => setRelationshipStatuses([])}
              >
                Clear
              </button>
            </div>
            <div className="grid grid-cols-2 gap-1.5">
              {STATUS_OPTIONS.map((opt) => (
                <button
                  key={opt}
                  onClick={() => toggleStatus(opt)}
                  className={cn(
                    'px-2 py-1.5 rounded border text-[10px] font-mono leading-none uppercase',
                    isSelected(relationshipStatuses, opt)
                      ? 'border-circuit-sage/30 bg-circuit-sage-light text-circuit-sage-dark'
                      : 'border-circuit-border/50 text-circuit-muted hover:bg-white/[0.03]',
                  )}
                >
                  {opt}
                </button>
              ))}
            </div>
          </section>

          <section className="space-y-2 mt-3 border-t border-circuit-border/40 pt-3">
            <div className="flex items-center justify-between px-2 mb-1">
              <span className="text-[10px] font-mono font-medium uppercase text-circuit-muted">
                Verification
              </span>
              <button
                className="p-1 rounded text-circuit-faint hover:text-circuit-text"
                onClick={() => setVerificationStatuses([])}
              >
                Clear
              </button>
            </div>
            <div className="grid grid-cols-2 gap-1.5">
              {VERIFICATION_OPTIONS.map((opt) => (
                <button
                  key={opt}
                  onClick={() => toggleVerification(opt)}
                  className={cn(
                    'px-2 py-1.5 rounded border text-[10px] font-mono leading-none uppercase',
                    isSelected(verificationStatuses, opt)
                      ? 'border-circuit-sage/30 bg-circuit-sage-light text-circuit-sage-dark'
                      : 'border-circuit-border/50 text-circuit-muted hover:bg-white/[0.03]',
                  )}
                >
                  {opt}
                </button>
              ))}
            </div>
          </section>
        </div>
      )}
    </aside>
  );
}
