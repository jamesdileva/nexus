import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  fetchInsights,
  fetchKnowledgeGraph,
  fetchPredictiveInsights,
  generateInsights,
  generatePredictions,
  type InsightListData,
} from '../api/analysis';
import {
  useGenerateInsights,
  useGeneratePredictions,
  useInsights,
  useKnowledgeGraph,
  usePredictiveInsights,
} from './useInsights';

vi.mock('../api/analysis', async () => {
  const actual =
    await vi.importActual<typeof import('../api/analysis')>(
      '../api/analysis',
    );
  return {
    ...actual,
    fetchInsights: vi.fn(),
    fetchPredictiveInsights: vi.fn(),
    generatePredictions: vi.fn(),
    generateInsights: vi.fn(),
    fetchKnowledgeGraph: vi.fn(),
  };
});

const mockHistory = vi.mocked(fetchInsights);
const mockPredictive = vi.mocked(fetchPredictiveInsights);
const mockGenerate = vi.mocked(generatePredictions);
const mockGenerateInsights = vi.mocked(generateInsights);
const mockGraph = vi.mocked(fetchKnowledgeGraph);

const historyPage: InsightListData = {
  insights: [
    {
      id: 'ins-1',
      title: 'Fragmented mornings',
      description: 'Frequent switching.',
      category: 'workflow_improvement',
      evidence_ref: ['excessive_switching'],
      created_at: '2026-08-24T10:00:00Z',
      confidence: 0.7,
      predictive: false,
    },
  ],
  total: 1,
};

beforeEach(() => {
  mockHistory.mockReset();
  mockPredictive.mockReset();
  mockGenerate.mockReset();
  mockGenerateInsights.mockReset();
  mockGraph.mockReset();
});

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

describe('insight hooks', () => {
  it('useInsights returns the stored insight page', async () => {
    mockHistory.mockResolvedValue(historyPage);
    const { result } = renderHook(() => useInsights(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.total).toBe(1);
    expect(result.current.data?.insights[0].title).toBe('Fragmented mornings');
  });

  it('usePredictiveInsights returns only the predictive endpoint payload', async () => {
    mockPredictive.mockResolvedValue({ insights: [], total: 0 });
    const { result } = renderHook(() => usePredictiveInsights(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(mockPredictive).toHaveBeenCalledTimes(1);
    expect(mockHistory).not.toHaveBeenCalled();
  });

  it('useKnowledgeGraph returns the graph payload', async () => {
    mockGraph.mockResolvedValue({
      generated_at: '2026-08-24T10:00:00Z',
      nodes: [],
      edges: [],
    });
    const { result: graphResult } = renderHook(() => useKnowledgeGraph(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(graphResult.current.isSuccess).toBe(true));
    expect(graphResult.current.data?.nodes).toEqual([]);
  });

  it('useGeneratePredictions posts once and invalidates insight queries', async () => {
    mockHistory.mockResolvedValue(historyPage);
    mockPredictive.mockResolvedValue({ insights: [], total: 0 });
    mockGenerate.mockResolvedValue({ generated: 2, insights: [] });

    const client = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    const sharedWrapper = function Wrapper({
      children,
    }: {
      children: React.ReactNode;
    }) {
      return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
    };

    const { result: predictions } = renderHook(() => useInsights(), {
      wrapper: sharedWrapper,
    });
    await waitFor(() => expect(predictions.current.isSuccess).toBe(true));

    const { result: mutation } = renderHook(() => useGeneratePredictions(), {
      wrapper: sharedWrapper,
    });
    await act(async () => {
      await mutation.current.mutateAsync();
    });

    expect(mockGenerate.mock.calls.length).toBe(1);
    await waitFor(() =>
      expect(mockHistory.mock.calls.length).toBeGreaterThan(1),
    );
  });

  it('useGenerateInsights posts to the AI endpoint once', async () => {
    mockGenerateInsights.mockResolvedValue({ generated: 1, insights: [] });
    const { result } = renderHook(() => useGenerateInsights(), {
      wrapper: createWrapper(),
    });
    let payload: { generated: number } | undefined;
    await act(async () => {
      payload = await result.current.mutateAsync();
    });
    expect(mockGenerateInsights).toHaveBeenCalledTimes(1);
    expect(payload?.generated).toBe(1);
  });
});
