import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  fetchInsights,
  fetchKnowledgeGraph,
  fetchPredictiveInsights,
  generateInsights,
  generatePredictions,
  type InsightData,
} from '../api/analysis';
import { buildBehaviorProfile } from '../api/behavior';
import { fetchAiStatus } from '../api/ai';
import { fetchOnboardingStatus } from '../api/onboarding';
import { fetchBehaviorProfile, fetchFrictionPoints, fetchWorkflows } from '../api/behavior';
import { BehaviorProvider } from '../contexts/BehaviorContext';
import Insights from './Insights';

vi.mock('../api/behavior', async () => {
  const actual =
    await vi.importActual<typeof import('../api/behavior')>('../api/behavior');
  return {
    ...actual,
    fetchBehaviorProfile: vi.fn(),
    fetchFrictionPoints: vi.fn(),
    fetchWorkflows: vi.fn(),
    buildBehaviorProfile: vi.fn(),
  };
});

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

vi.mock('../api/ai', async () => {
  const actual = await vi.importActual<typeof import('../api/ai')>(
    '../api/ai',
  );
  return { ...actual, fetchAiStatus: vi.fn() };
});

vi.mock('../api/onboarding', async () => {
  const actual =
    await vi.importActual<typeof import('../api/onboarding')>(
      '../api/onboarding',
    );
  return { ...actual, fetchOnboardingStatus: vi.fn() };
});

const mockProfile = vi.mocked(fetchBehaviorProfile);
const mockFriction = vi.mocked(fetchFrictionPoints);
const mockWorkflows = vi.mocked(fetchWorkflows);
const mockHistory = vi.mocked(fetchInsights);
const mockPredictive = vi.mocked(fetchPredictiveInsights);
const mockGenerate = vi.mocked(generatePredictions);
const mockGenerateInsights = vi.mocked(generateInsights);
const mockBuildProfile = vi.mocked(buildBehaviorProfile);
const mockAiStatus = vi.mocked(fetchAiStatus);
const mockOnboardingStatus = vi.mocked(fetchOnboardingStatus);
const mockGraph = vi.mocked(fetchKnowledgeGraph);

const historicalInsight: InsightData = {
  id: 'ins-1',
  title: 'Fragmented mornings',
  description: 'Frequent app switching during morning hours breaks focus.',
  category: 'workflow_improvement',
  evidence_ref: ['excessive_switching'],
  created_at: '2026-08-24T10:00:00Z',
};

function createWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return (
      <QueryClientProvider client={client}>
        <BehaviorProvider>{children}</BehaviorProvider>
      </QueryClientProvider>
    );
  };
}

beforeEach(() => {
  window.localStorage.clear();
  mockProfile.mockReset();
  mockFriction.mockReset();
  mockWorkflows.mockReset();
  mockHistory.mockReset();
  mockPredictive.mockReset();
  mockGenerate.mockReset();
  mockGenerateInsights.mockReset();
  mockBuildProfile.mockReset();
  mockAiStatus.mockReset();
  mockAiStatus.mockResolvedValue({
    enabled: false,
    available: false,
    endpoint: 'http://127.0.0.1:11434',
    model: 'llama3',
    models: [],
  });
  mockOnboardingStatus.mockReset();
  mockOnboardingStatus.mockResolvedValue({
    onboarding_complete: true,
    observation_days_remaining: 0,
    observation_complete: true,
  });
  mockGraph.mockReset();
  mockWorkflows.mockResolvedValue({ workflows: [] });
  mockHistory.mockResolvedValue({ insights: [], total: 0 });
  mockPredictive.mockResolvedValue({ insights: [], total: 0 });
  mockGraph.mockResolvedValue({
    generated_at: '2026-08-24T10:00:00Z',
    nodes: [],
    edges: [],
  });
});

describe('Insights', () => {
  it('shows a loading state while data is in flight', () => {
    mockProfile.mockReturnValue(new Promise(() => {}));
    mockFriction.mockReturnValue(new Promise(() => {}));
    render(<Insights />, { wrapper: createWrapper() });
    const statuses = screen.getAllByRole('status');
    expect(
      statuses.some((el) => /loading insights/i.test(el.textContent ?? '')),
    ).toBe(true);
  });

  it('shows an error state when the backend is unreachable', async () => {
    mockProfile.mockRejectedValue(new Error('connection refused'));
    mockFriction.mockRejectedValue(new Error('connection refused'));
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByRole('alert')).toBeInTheDocument(),
    );
  });

  it('shows an error state when only the workflows query fails', async () => {
    mockProfile.mockResolvedValue({
      interests: [],
      workflows: [],
      pain_points: [],
      friction_score: 0,
      generated_at: null,
    });
    mockFriction.mockResolvedValue({ friction_points: [] });
    mockWorkflows.mockRejectedValue(new Error('connection refused'));
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByRole('alert')).toBeInTheDocument(),
    );
  });

  it('renders interests as tags and grouped friction points', async () => {
    mockProfile.mockResolvedValue({
      interests: ['Development', 'Finance'],
      workflows: [],
      pain_points: [],
      friction_score: 0.35,
      generated_at: null,
    });
    mockFriction.mockResolvedValue({
      friction_points: [
        {
          type: 'excessive_switching',
          severity: 'high',
          count: 24,
          context: '24 app switches in one hour',
          threshold: 10,
        },
      ],
    });
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('friction-score')).toBeInTheDocument(),
    );
    expect(screen.getByTestId('friction-score')).toHaveTextContent('35%');
    expect(screen.getByText('Development')).toBeInTheDocument();
    expect(screen.getByText('Finance')).toBeInTheDocument();
    expect(screen.getByRole('list', { name: 'Interests' })).toBeInTheDocument();
    expect(screen.getByTestId('section-toggle-friction-excessive_switching'))
      .toHaveTextContent(/Excessive switching ×1 · high/);
    fireEvent.click(
      screen.getByTestId('section-toggle-friction-excessive_switching'),
    );
    expect(screen.getByTestId('friction-excessive_switching')).toBeInTheDocument();
    expect(screen.getByText('high')).toBeInTheDocument();
  });

  it('renders interests with confidence percentages when provided', async () => {
    mockProfile.mockResolvedValue({
      interests: ['Development'],
      interest_confidence: { Development: 0.62 },
      workflows: [],
      pain_points: [],
      friction_score: 0,
      generated_at: null,
    });
    mockFriction.mockResolvedValue({ friction_points: [] });
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByText('Development')).toBeInTheDocument(),
    );
    expect(screen.getByText('62%')).toBeInTheDocument();
  });

  it('renders empty states when nothing has been detected yet', async () => {
    mockProfile.mockResolvedValue({
      interests: [],
      workflows: [],
      pain_points: [],
      friction_score: 0,
      generated_at: null,
    });
    mockFriction.mockResolvedValue({ friction_points: [] });
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByText('No interests detected yet.')).toBeInTheDocument(),
    );
    expect(screen.getByText('No friction detected.')).toBeInTheDocument();
  });

  it('summarizes detected workflows with the top pattern', async () => {
    mockWorkflows.mockResolvedValue({
      workflows: [
        {
          id: 'wf-1',
          name: 'Morning triage',
          sequence: ['Slack', 'Gmail'],
          frequency: 12,
          consistency: 0.85,
          confidence: 0.9,
          first_seen: '2026-08-01T08:00:00Z',
          last_seen: '2026-08-20T08:00:00Z',
        },
        {
          id: 'wf-2',
          name: 'Deploy ritual',
          sequence: ['Terminal'],
          frequency: 5,
          consistency: 0.6,
          confidence: 0.7,
          first_seen: '2026-08-02T09:00:00Z',
          last_seen: '2026-08-19T09:00:00Z',
        },
      ],
    });
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('workflow-summary')).toBeInTheDocument(),
    );
    expect(screen.getByTestId('workflow-summary')).toHaveTextContent(
      '2 workflows detected — top: Morning triage',
    );
  });

  it('shows the empty workflow summary before detection', async () => {
    mockProfile.mockResolvedValue({
      interests: ['Development'],
      workflows: [],
      pain_points: [],
      friction_score: 0.1,
      generated_at: null,
    });
    mockFriction.mockResolvedValue({ friction_points: [] });
    mockWorkflows.mockResolvedValue({ workflows: [] });
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByText('No workflows detected yet.')).toBeInTheDocument(),
    );
  });

  it('shows the AI insights section with an empty state', async () => {
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(
        screen.getByText('No AI insights stored yet — run Generate insights above.'),
      ).toBeInTheDocument(),
    );
    expect(screen.getByTestId('section-toggle-ai-insights')).toBeInTheDocument();
    expect(
      screen.getByTestId('section-toggle-predictive-insights'),
    ).toBeInTheDocument();
  });

  it('lists stored insights as cards in the AI insights section', async () => {
    mockHistory.mockResolvedValue({
      insights: [historicalInsight],
      total: 1,
    });
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('insight-ins-1')).toBeInTheDocument(),
    );
    expect(screen.getByText('Fragmented mornings')).toBeInTheDocument();
    expect(screen.getByRole('list', { name: 'AI insights' })).toBeInTheDocument();
  });

  it('renders predictive insights with confidence and Predicted badges', async () => {
    mockPredictive.mockResolvedValue({
      insights: [
        {
          ...historicalInsight,
          id: 'pred-1',
          title: 'Consider a workspace launcher for morning startup',
          predictive: true,
          confidence: 0.66,
        },
      ],
      total: 1,
    });
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('insight-pred-1')).toBeInTheDocument(),
    );
    expect(screen.getByTestId('insight-predictive-pred-1')).toHaveTextContent(
      'Predicted',
    );
    expect(screen.getByTestId('insight-confidence')).toHaveTextContent('66%');
  });

  it('triggers one prediction generation pass per click and shows the result', async () => {
    mockGenerate.mockResolvedValue({ generated: 2, insights: [] });
    render(<Insights />, { wrapper: createWrapper() });
    fireEvent.click(screen.getByTestId('generate-predictions'));
    await waitFor(() =>
      expect(screen.getByTestId('generate-result')).toHaveTextContent(
        /Generated 2 predictions/,
      ),
    );
    expect(mockGenerate).toHaveBeenCalledTimes(1);
  });

  it('shows an inline error state when the history query fails', async () => {
    mockHistory.mockRejectedValue(new Error('connection refused'));
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('history-error')).toBeInTheDocument(),
    );
    expect(screen.getByRole('alert').textContent).not.toContain('historical');
  });

  it('shows an error state when predictions fail to load', async () => {
    mockPredictive.mockRejectedValue(new Error('connection refused'));
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('predictions-error')).toBeInTheDocument(),
    );
  });

  it('renders the knowledge graph section below the tabs', async () => {
    mockGraph.mockResolvedValue({
      generated_at: '2026-08-24T10:00:00Z',
      nodes: [
        { id: 'app:code', type: 'app', label: 'Code', weight: 120 },
        { id: 'workflow:1', type: 'workflow', label: 'Triage', weight: 4 },
      ],
      edges: [{ source: 'workflow:1', target: 'app:code', relation: 'involves' }],
    });
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('graph-summary')).toBeInTheDocument(),
    );
    expect(screen.getByTestId('graph-summary')).toHaveTextContent(
      '2 nodes · 1 edge',
    );
  });

  it('triggers one insight generation pass and names its section', async () => {
    mockGenerateInsights.mockResolvedValue({ generated: 1, insights: [] });
    render(<Insights />, { wrapper: createWrapper() });
    fireEvent.click(screen.getByTestId('generate-insights'));
    await waitFor(() =>
      expect(screen.getByTestId('insights-generate-result')).toHaveTextContent(
        /Generated 1 insight.*AI insights below/,
      ),
    );
    expect(mockGenerateInsights).toHaveBeenCalledTimes(1);
  });

  it('strictly splits kinds between the two sections', async () => {
    const predictiveOnly = {
      ...historicalInsight,
      id: 'pred-9',
      title: 'Morning launcher idea',
      predictive: true,
    };
    mockHistory.mockResolvedValue({
      insights: [historicalInsight, predictiveOnly],
      total: 2,
    });
    mockPredictive.mockResolvedValue({
      insights: [predictiveOnly],
      total: 1,
    });
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('insight-ins-1')).toBeInTheDocument(),
    );
    // Predictive rows never leak into the AI section and vice versa.
    expect(
      screen.getByRole('list', { name: 'AI insights' }).textContent,
    ).not.toContain('Morning launcher idea');
    expect(screen.getByTestId('insight-pred-9')).toBeInTheDocument();
    expect(
      screen.getByRole('list', { name: 'Predictive insights' }).textContent,
    ).not.toContain('Fragmented mornings');
  });

  it('reports zero-new runs instead of silence', async () => {
    mockGenerateInsights.mockResolvedValue({ generated: 0, insights: [] });
    mockGenerate.mockResolvedValue({ generated: 0, insights: [] });
    render(<Insights />, { wrapper: createWrapper() });
    fireEvent.click(screen.getByTestId('generate-insights'));
    await waitFor(() =>
      expect(screen.getByTestId('insights-generate-result')).toHaveTextContent(
        /already stored/,
      ),
    );
    fireEvent.click(screen.getByTestId('generate-predictions'));
    await waitFor(() =>
      expect(screen.getByTestId('generate-result')).toHaveTextContent(
        /no strong daily patterns/i,
      ),
    );
  });

  it('builds the behavior profile from the Build/refresh profile button', async () => {
    mockBuildProfile.mockResolvedValue({
      interests: [],
      workflows: [],
      pain_points: [],
      friction_score: 0,
      generated_at: '2026-09-15T00:00:00Z',
    });
    render(<Insights />, { wrapper: createWrapper() });
    fireEvent.click(screen.getByTestId('build-profile'));
    await waitFor(() =>
      expect(screen.getByTestId('build-result')).toBeInTheDocument(),
    );
    expect(mockBuildProfile).toHaveBeenCalledTimes(1);
  });

  it('explains timeouts with a wait-and-retry message', async () => {
    mockGenerateInsights.mockRejectedValue({ code: 'ECONNABORTED' });
    render(<Insights />, { wrapper: createWrapper() });
    fireEvent.click(screen.getByTestId('generate-insights'));
    await waitFor(() =>
      expect(screen.getByTestId('insights-generate-error')).toHaveTextContent(
        /several minutes on CPU/,
      ),
    );
  });

  it('names the active-day count in the predictive empty state', async () => {
    mockOnboardingStatus.mockResolvedValue({
      onboarding_complete: true,
      observation_days_remaining: 5,
      observation_complete: false,
      distinct_active_days: 28,
    });
    render(<Insights />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByText(/28 active days/)).toBeInTheDocument(),
    );
  });
});

