import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchKnowledgeGraph, type KnowledgeGraphData } from '../api/analysis';
import KnowledgeGraphPreview from './KnowledgeGraphPreview';

vi.mock('../api/analysis', async () => {
  const actual =
    await vi.importActual<typeof import('../api/analysis')>(
      '../api/analysis',
    );
  return {
    ...actual,
    fetchKnowledgeGraph: vi.fn(),
  };
});

const mockGraph = vi.mocked(fetchKnowledgeGraph);

const sampleGraph: KnowledgeGraphData = {
  generated_at: '2026-08-24T10:00:00Z',
  nodes: [
    { id: 'app:vscode', type: 'app', label: 'Code', weight: 5400 },
    { id: 'workflow:1', type: 'workflow', label: 'Morning triage', weight: 12 },
    {
      id: 'friction:switching',
      type: 'friction',
      label: 'Excessive switching',
      weight: 24,
    },
  ],
  edges: [
    { source: 'workflow:1', target: 'app:vscode', relation: 'involves' },
    { source: 'friction:switching', target: 'app:vscode', relation: 'affects' },
  ],
};

function createWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    );
  };
}

beforeEach(() => {
  mockGraph.mockReset();
});

describe('KnowledgeGraphPreview', () => {
  it('shows a loading state while the graph is in flight', () => {
    mockGraph.mockReturnValue(new Promise(() => {}));
    render(<KnowledgeGraphPreview />, { wrapper: createWrapper() });
    expect(screen.getByTestId('graph-loading')).toBeInTheDocument();
  });

  it('shows an error state when the backend is unreachable', async () => {
    mockGraph.mockRejectedValue(new Error('connection refused'));
    render(<KnowledgeGraphPreview />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('graph-error')).toBeInTheDocument(),
    );
  });

  it('shows an empty state when there is no graph data', async () => {
    mockGraph.mockResolvedValue({
      generated_at: '2026-08-24T10:00:00Z',
      nodes: [],
      edges: [],
    });
    render(<KnowledgeGraphPreview />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('graph-empty')).toBeInTheDocument(),
    );
  });

  it('renders a node and edge summary for the fetched graph', async () => {
    mockGraph.mockResolvedValue(sampleGraph);
    render(<KnowledgeGraphPreview />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('graph-summary')).toBeInTheDocument(),
    );
    expect(screen.getByTestId('graph-summary')).toHaveTextContent(
      '3 nodes · 2 edges',
    );
  });

  it('draws one circle per node with type colors and labels', async () => {
    mockGraph.mockResolvedValue(sampleGraph);
    render(<KnowledgeGraphPreview />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('knowledge-graph')).toBeInTheDocument(),
    );
    const svg = screen.getByTestId('knowledge-graph');
    expect(svg.querySelectorAll('circle')).toHaveLength(3);
    expect(svg.querySelectorAll('line')).toHaveLength(2);
    expect(screen.getByText('Morning triage')).toBeInTheDocument();
    expect(screen.getByText('Excessive switching')).toBeInTheDocument();
    const circles = Array.from(svg.querySelectorAll('circle'));
    const fills = circles.map((circle) => circle.getAttribute('fill'));
    expect(fills).toContain('#2563eb');
    expect(fills).toContain('#7c3aed');
    expect(fills).toContain('#dc2626');
  });

  it('scales the largest-weight node bigger than the smallest', async () => {
    mockGraph.mockResolvedValue(sampleGraph);
    render(<KnowledgeGraphPreview />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('knowledge-graph')).toBeInTheDocument(),
    );
    const radii = Array.from(
      screen.getByTestId('knowledge-graph').querySelectorAll('circle'),
    ).map((circle) => Number(circle.getAttribute('r')));
    expect(Math.max(...radii)).toBeGreaterThan(Math.min(...radii));
  });

  it('alternates labels above and below nodes by hemisphere', async () => {
    mockGraph.mockResolvedValue(sampleGraph);
    render(<KnowledgeGraphPreview />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('knowledge-graph')).toBeInTheDocument(),
    );
    const groups = Array.from(
      screen.getByTestId('knowledge-graph').querySelectorAll('g'),
    );
    const placements = groups.map((group) => {
      const cy = Number(group.querySelector('circle')?.getAttribute('cy'));
      const ty = Number(group.querySelector('text')?.getAttribute('y'));
      return ty < cy ? 'above' : 'below';
    });
    expect(placements).toContain('above');
    expect(placements).toContain('below');
  });

  it('truncates long labels but keeps the full text in the tooltip', async () => {
    mockGraph.mockResolvedValue({
      generated_at: '2026-08-24T10:00:00Z',
      nodes: [
        {
          id: 'workflow:long',
          type: 'workflow',
          label: 'code.exe -> firefox.exe -> code.exe -> terminal.exe',
          weight: 5,
        },
      ],
      edges: [],
    });
    render(<KnowledgeGraphPreview />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('knowledge-graph')).toBeInTheDocument(),
    );
    const label = screen.getByTestId('graph-label-workflow:long');
    expect(label.textContent ?? '').toHaveLength(24);
    expect(label.textContent).toMatch(/…$/);
    expect(
      screen.getByTestId('knowledge-graph').querySelector('title')?.textContent,
    ).toContain('code.exe -> firefox.exe');
  });

  it('caps crowded graphs at the top nodes with an overflow note', async () => {
    const nodes = Array.from({ length: 15 }, (_, index) => ({
      id: `app:${index}`,
      type: 'app',
      label: `App ${index}`,
      weight: index + 1,
    }));
    mockGraph.mockResolvedValue({
      generated_at: '2026-08-24T10:00:00Z',
      nodes,
      edges: [],
    });
    render(<KnowledgeGraphPreview />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('knowledge-graph')).toBeInTheDocument(),
    );
    expect(
      screen.getByTestId('knowledge-graph').querySelectorAll('circle'),
    ).toHaveLength(12);
    expect(screen.getByTestId('graph-summary')).toHaveTextContent(
      '15 nodes · 0 edges (showing top 12)',
    );
  });
});
