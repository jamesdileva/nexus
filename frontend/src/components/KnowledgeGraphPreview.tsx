import { useKnowledgeGraph } from '../hooks/useInsights';

const NODE_COLORS: Record<string, string> = {
  app: '#2563eb',
  workflow: '#7c3aed',
  friction: '#dc2626',
};

const WIDTH = 400;
const HEIGHT = 300;
const CX = WIDTH / 2;
const CY = HEIGHT / 2;
const RADIUS_X = 150;
const RADIUS_Y = 105;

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
  const positions = new Map(
    nodes.map((node, index) => [node.id, nodePosition(index, nodes.length)]),
  );
  const maxWeight = Math.max(...nodes.map((node) => node.weight), 1);

  return (
    <div>
      <p data-testid="graph-summary">
        {nodes.length} node{nodes.length === 1 ? '' : 's'} · {edges.length}{' '}
        edge{edges.length === 1 ? '' : 's'}
      </p>
      <svg
        data-testid="knowledge-graph"
        role="img"
        aria-label={`Knowledge graph with ${nodes.length} nodes and ${edges.length} relationships`}
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        style={{ width: '100%', maxWidth: 520 }}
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
        {nodes.map((node) => {
          const position = positions.get(node.id);
          if (!position) return null;
          const radius = Math.max(8, 10 + 14 * (node.weight / maxWeight));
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
                x={position.x}
                y={position.y + radius + 12}
                textAnchor="middle"
                fontSize={10}
              >
                {node.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
