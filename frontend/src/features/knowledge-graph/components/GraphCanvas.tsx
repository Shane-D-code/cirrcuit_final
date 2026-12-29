import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ComponentType,
  type SVGProps,
} from 'react';
import { Plus, Minus, RotateCw } from 'lucide-react';
import { cn } from '@/utils/cn';
import type { TraversalResult } from '@/types/knowledge-graph';

const NODE_WIDTH = 150;
const NODE_HEIGHT = 44;
const MIN_ZOOM = 0.3;
const MAX_ZOOM = 2;

const STATUS_STYLE: Record<string, { stroke: string; dot: string }> = {
  VERIFIED: { stroke: '#10b981', dot: '#34d399' },
  PROPOSED: { stroke: '#f59e0b', dot: '#fbbf24' },
  UNDER_REVIEW: { stroke: '#22d3ee', dot: '#67e8f9' },
  REJECTED: { stroke: '#f87171', dot: '#fca5a5' },
  EXPIRED: { stroke: '#93aa9e', dot: '#93aa9e' },
  RETIRED: { stroke: '#93aa9e', dot: '#93aa9e' },
};

function edgeStyleFor(status: string) {
  return STATUS_STYLE[status] ?? STATUS_STYLE.PROPOSED;
}

interface PositionedNode {
  node_id: string;
  display_name: string;
  entity_type: string;
  node_status: string;
  is_global_reference: boolean;
  x: number;
  y: number;
}

function circularLayout(
  nodes: TraversalResult['nodes'],
  centerNodeId: string,
): Record<string, { x: number; y: number }> {
  const positions: Record<string, { x: number; y: number }> = {};
  const others = nodes.filter((n) => n.node_id !== centerNodeId);
  const count = others.length;
  positions[centerNodeId] = { x: 0, y: 0 };

  if (count === 0) return positions;

  const radius = Math.max(260, 300 + count * 30);
  others.forEach((node, index) => {
    const angle = (index / count) * 2 * Math.PI - Math.PI / 2;
    positions[node.node_id] = {
      x: Math.round(radius * Math.cos(angle)),
      y: Math.round(radius * Math.sin(angle)),
    };
  });
  return positions;
}

interface GraphEdgeProps {
  source: { x: number; y: number };
  target: { x: number; y: number };
  relationship: TraversalResult['relationships'][number];
  selected: boolean;
}

function GraphEdge({ source, target, relationship, selected }: GraphEdgeProps) {
  const style = edgeStyleFor(relationship.relationship_status);
  const isDashed =
    relationship.relationship_status === 'PROPOSED' ||
    relationship.relationship_status === 'UNDER_REVIEW';
  const midX = (source.x + target.x) / 2;
  const midY = (source.y + target.y) / 2 - 10;

  return (
    <g className="pointer-events-none">
      <line
        x1={source.x}
        y1={source.y}
        x2={target.x}
        y2={target.y}
        className={cn(
          'transition-all duration-200',
          selected ? 'stroke-emerald-500' : '',
          'stroke-[2px]',
        )}
        stroke={style.stroke}
        strokeDasharray={isDashed ? '5,3' : undefined}
        markerEnd="url(#arrowhead)"
      />
      <text
        x={midX}
        y={midY}
        textAnchor="middle"
        fill="#93aa9e"
        className="text-[9px] font-mono font-medium leading-none"
        filter="drop-shadow(0 0 5px rgba(0,0,0,0.8))"
      >
        {relationship.relationship_type}
      </text>
    </g>
  );
}

interface GraphNodeProps {
  node: PositionedNode;
  selected: boolean;
  onSelect: (id: string) => void;
}

function GraphNode({ node, selected, onSelect }: GraphNodeProps) {
  const style = edgeStyleFor(node.node_status);
  const isGlobal = node.is_global_reference;

  return (
    <g
      className="cursor-pointer"
      onClick={(e) => {
        e.stopPropagation();
        onSelect(node.node_id);
      }}
      transform={`translate(${node.x - NODE_WIDTH / 2},${node.y - NODE_HEIGHT / 2})`}
    >
      <rect
        width={NODE_WIDTH}
        height={NODE_HEIGHT}
        rx={10}
        className={cn(
          'transition-all duration-200',
          selected
            ? 'fill-emerald-50/60 stroke-emerald-400 stroke-[2px] shadow-[0_0_18px_rgba(16,185,129,0.35)]'
            : 'fill-[#0e1d17]/80 stroke-[#1c3329]/60 stroke-[1.5px]',
        )}
        stroke={style.stroke}
      />
      <foreignObject
        x={8}
        y={10}
        width={NODE_WIDTH - 16}
        height={20}
        className="pointer-events-none"
      >
        <div
          className="flex items-center gap-2"
          style={{
            color: selected ? '#0a160f' : '#e8f1ec',
            fontSize: 11,
            fontWeight: 600,
            fontFamily: 'inherit',
            textTransform: 'uppercase',
            letterSpacing: '0.05em',
            overflow: 'hidden',
            whiteSpace: 'nowrap',
            textOverflow: 'ellipsis',
          }}
        >
          <span className={cn(selected ? 'opacity-100' : 'opacity-90', isGlobal && 'text-circuit-sage-dark')}>
            {node.display_name}
          </span>
          {isGlobal && <span className="text-[9px] opacity-70">(global)</span>}
        </div>
      </foreignObject>
      <circle
        cx={NODE_WIDTH - 10}
        cy={NODE_HEIGHT - 10}
        onClick={(e) => {
          e.stopPropagation();
          onSelect(node.node_id);
        }}
        className="cursor-pointer transition-all duration-200"
        fill={style.dot}
        stroke={selected ? '#a3e635' : 'rgba(255,255,255,0.6)'}
        strokeWidth={selected ? 2 : 1.5}
      />
    </g>
  );
}

interface GraphCanvasProps {
  result: TraversalResult | null;
  onNodeSelect: (nodeId: string | null) => void;
}

export function GraphCanvas({ result, onNodeSelect }: GraphCanvasProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const [transform, setTransform] = useState({ x: 0, y: 0, k: 1 });
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  const { nodes: resultNodes, relationships } = useMemo(
    () => (result ? { nodes: result.nodes, relationships: result.relationships } : { nodes: [], relationships: [] }),
    [result],
  );

  const positions = useMemo(
    () => circularLayout(resultNodes, result?.starting_node.node_id ?? ''),
    [resultNodes, result?.starting_node.node_id],
  );

  const positionedNodes = useMemo<PositionedNode[]>(
    () =>
      resultNodes.map((n) => ({
        ...n,
        x: positions[n.node_id]?.x ?? 0,
        y: positions[n.node_id]?.y ?? 0,
      })),
    [resultNodes, positions],
  );

  useEffect(() => {
    if (!result || !svgRef.current) return;
    const svg = svgRef.current;
    const bb = svg.getBoundingClientRect();
    let minX = 0;
    let minY = 0;
    let maxX = 0;
    let maxY = 0;
    if (positionedNodes.length > 0) {
      minX = Math.min(...positionedNodes.map((n) => n.x - NODE_WIDTH / 2));
      minY = Math.min(...positionedNodes.map((n) => n.y - NODE_HEIGHT / 2));
      maxX = Math.max(...positionedNodes.map((n) => n.x + NODE_WIDTH / 2));
      maxY = Math.max(...positionedNodes.map((n) => n.y + NODE_HEIGHT / 2));
    }
    const contentW = maxX - minX + 80;
    const contentH = maxY - minY + 80;
    const scale = Math.min(bb.width / contentW, bb.height / contentH, 1);
    setTransform({
      x: bb.width / 2 - (minX + contentW / 2) * scale,
      y: bb.height / 2 - (minY + contentH / 2) * scale,
      k: Math.max(scale, MIN_ZOOM),
    });
  }, [result, positionedNodes]);

  const onWheel = useCallback(
    (e: React.WheelEvent) => {
      e.preventDefault();
      const svg = svgRef.current;
      if (!svg) return;
      const pt = svg.createSVGPoint();
      pt.x = e.clientX;
      pt.y = e.clientY;
      const ctm = svg.getScreenCTM();
      if (!ctm) return;
      const { x, y } = pt.matrixTransform(ctm.inverse());
      const zoom = e.deltaY > 0 ? 1 / 1.002 : 1.002;
      const nextK = Math.min(Math.max(transform.k * zoom, MIN_ZOOM), MAX_ZOOM);
      setTransform((prev) => ({
        x: x - (x - prev.x) * (nextK / prev.k),
        y: y - (y - prev.y) * (nextK / prev.k),
        k: nextK,
      }));
    },
    [transform.k],
  );

  const onMouseDown = useCallback((e: React.MouseEvent) => {
    if (e.button !== 0) return;
    const startX = e.clientX;
    const startY = e.clientY;
    const startTransform = { ...transform };
    const onMove = (ev: MouseEvent) => {
      setTransform({
        x: startTransform.x + (ev.clientX - startX),
        y: startTransform.y + (ev.clientY - startY),
        k: startTransform.k,
      });
    };
    const onUp = () => {
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup', onUp);
    };
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp, { once: true });
  }, [transform]);

  const onPaneClick = useCallback(() => {
    setSelectedNodeId(null);
    onNodeSelect(null);
  }, [onNodeSelect]);

  return (
    <div
      ref={containerRef}
      className={cn(
        'relative w-full h-[600px] min-h-[400px] rounded-xl border border-circuit-border bg-circuit-surface/80 backdrop-blur-sm overflow-hidden',
        result ? '' : 'bg-circuit-void/40',
      )}
      onWheel={onWheel}
      onMouseDown={onMouseDown}
      onClick={onPaneClick}
    >
      <svg
        ref={svgRef}
        className="w-full h-full"
        style={{ transformOrigin: '0 0' }}
      >
        <g style={{ transform: `translate(${transform.x}px,${transform.y}px) scale(${transform.k})` }}>
          <defs>
            <marker
              id="arrowhead"
              viewBox="0 0 10 10"
              refX="8"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 0 L 10 5 L 0 10 z" fill="#22d3ee" />
            </marker>
          </defs>
          {relationships.map((rel) => {
            const s = positionedNodes.find((n) => n.node_id === rel.source_node_id);
            const t = positionedNodes.find((n) => n.node_id === rel.target_node_id);
            if (!s || !t) return null;
            return (
              <GraphEdge
                key={rel.id}
                source={{ x: s.x, y: s.y }}
                target={{ x: t.x, y: t.y }}
                relationship={rel}
                selected={
                  selectedNodeId === rel.source_node_id ||
                  selectedNodeId === rel.target_node_id
                }
              />
            );
          })}
          {positionedNodes.map((node) => (
            <GraphNode
              key={node.node_id}
              node={node}
              selected={selectedNodeId === node.node_id}
              onSelect={(id) => {
                setSelectedNodeId(id);
                onNodeSelect(id);
              }}
            />
          ))}
        </g>
      </svg>
      {!result && (
        <div className="absolute inset-0 flex flex-col items-center justify-center text-circuit-muted">
          <p className="text-xs font-mono">Select a node to explore its connections</p>
        </div>
      )}
      <div className="absolute bottom-4 left-4 z-10 flex gap-2">
        <ButtonIcon
          icon={Minus}
          onClick={() =>
            setTransform((t) => ({ ...t, k: Math.max(t.k - 0.2, MIN_ZOOM) }))
          }
          title="Zoom out"
        />
        <ButtonIcon
          icon={Plus}
          onClick={() =>
            setTransform((t) => ({ ...t, k: Math.min(t.k + 0.2, MAX_ZOOM) }))
          }
          title="Zoom in"
        />
        <ButtonIcon icon={RotateCw} onClick={() => setTransform({ x: 0, y: 0, k: 1 })} title="Reset view" />
      </div>
    </div>
  );
}

function ButtonIcon({
  icon: Icon,
  onClick,
  title,
}: {
  icon: ComponentType<SVGProps<SVGSVGElement>>;
  onClick: () => void;
  title: string;
}) {
  return (
    <button
      title={title}
      onClick={(e) => {
        e.stopPropagation();
        onClick();
      }}
      className="h-8 w-8 rounded-lg border border-circuit-border bg-circuit-raised text-circuit-text flex items-center justify-center text-[10px] hover:bg-circuit-overlay hover:text-circuit-sage-dark transition-colors"
    >
      <Icon className="h-4 w-4" />
    </button>
  );
}

GraphCanvas.displayName = 'GraphCanvas';
