import { useKnowledgeGraph } from '../hooks/useInsights';
import type { GraphNodeData } from '../api/analysis';

const NODE_COLORS: Record<string, string> = {
  app: '#2563eb',
  workflow: '#7c3aed',
  friction: '#dc2626',
};

const WIDTH = 480;
const HEIGHT = 340;
const CX = WIDTH / 2;
const CY = HEIGHT / 2;
const RADIUS_X = 185;
const RADIUS_Y = 125;

// Declutter budget: long workflow-sequence labels are the overlap culprits.
const MAX_LABEL_CHARS = 24;
const MAX_NODES = 12;

export function truncateLabel(label: string): string {
  if (label.length <= MAX_LABEL_CHARS) {
    return label;
  }
  return `${label.slice(0, MAX_LABEL_CHARS - 1)}…`;
}

function topNodes(nodes: GraphNodeData[]): {
  shown: GraphNodeData[];
  hidden: number;
} {
  const sorted = [...nodes].sort((a, b) => b.weight - a.weight);
  return {
    shown: sorted.slice(0, MAX_NODES),
    hidden: Math.max(0, sorted.length - MAX_NODES),
  };
}

function nodePosition(index: number, total: number) {
  const angle = (index / total) * Math.PI * 2 - Math.PI / 2;
  return {
    x: CX + RADIUS_X * Math.cos(angle),
    y: CY + RADIUS_Y * Math.sin(angle),
  };
}

export default function KnowledgeGraphPreview() {
  const graph = useKnowledgeGraph();

  if (graph.isLoading) {
    return <p data-testid="graph-loading">Loading knowledge graph…</p>;
  }
  if (graph.isError) {
    return (
      <p data-testid="graph-error">
        Could not load the knowledge graph. Is the backend running on
        127.0.0.1:8000?
      </p>
    );
  }
  if (!graph.data || graph.data.nodes.length === 0) {
    return (
      <p data-testid="graph-empty">
        No graph data yet — use tracked apps a little longer.
      </p>
    );
  }

  const { nodes, edges } = graph.data;
  const { shown, hidden } = topNodes(nodes);
  const positions = new Map(
    shown.map((node, index) => [node.id, nodePosition(index, shown.length)]),
  );
  const maxWeight = Math.max(...shown.map((node) => node.weight), 1);

  return (
    <div>
      <p data-testid="graph-summary">
        {nodes.length} node{nodes.length === 1 ? '' : 's'} · {edges.length}{' '}
        edge{edges.length === 1 ? '' : 's'}
        {hidden > 0 && ` (showing top ${shown.length})`}
      </p>
      <svg
        data-testid="knowledge-graph"
        role="img"
        aria-label={`Knowledge graph with ${shown.length} nodes and ${edges.length} relationships`}
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        style={{ width: '100%', maxWidth: 560 }}
      >
        {edges.map((edge) => {
          const source = positions.get(edge.source);
          const target = positions.get(edge.target);
          if (!source || !target) return null;
          return (
            <line
              key={`${edge.source}->${edge.target}:${edge.relation}`}
              x1={source.x}
              y1={source.y}
              x2={target.x}
              y2={target.y}
              stroke="#94a3b8"
              strokeWidth={1}
            />
          );
        })}
        {shown.map((node) => {
          const position = positions.get(node.id);
          if (!position) return null;
          const radius = Math.max(8, 10 + 14 * (node.weight / maxWeight));
          // Labels alternate above/below by hemisphere so neighbours on the
          // ring stop stacking on the same side.
          const above = position.y < CY;
          return (
            <g key={node.id}>
              <circle
                cx={position.x}
                cy={position.y}
                r={radius}
                fill={NODE_COLORS[node.type] ?? '#64748b'}
              >
                <title>{`${node.label} (${node.type})`}</title>
              </circle>
              <text
                data-testid={`graph-label-${node.id}`}
                x={position.x}
                y={above ? position.y - radius - 6 : position.y + radius + 12}
                textAnchor="middle"
                fontSize={10}
              >
                {truncateLabel(node.label)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
