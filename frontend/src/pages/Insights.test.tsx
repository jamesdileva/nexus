import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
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
  };
});

const mockProfile = vi.mocked(fetchBehaviorProfile);
const mockFriction = vi.mocked(fetchFrictionPoints);
const mockWorkflows = vi.mocked(fetchWorkflows);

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
  mockProfile.mockReset();
  mockFriction.mockReset();
  mockWorkflows.mockReset();
  mockWorkflows.mockResolvedValue({ workflows: [] });
});

describe('Insights', () => {
  it('shows a loading state while data is in flight', () => {
    mockProfile.mockReturnValue(new Promise(() => {}));
    mockFriction.mockReturnValue(new Promise(() => {}));
    render(<Insights />, { wrapper: createWrapper() });
    expect(screen.getByRole('status')).toHaveTextContent(/loading insights/i);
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

  it('renders interests as tags and friction points with severity badges', async () => {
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
});
