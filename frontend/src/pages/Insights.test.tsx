import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchBehaviorProfile, fetchFrictionPoints } from '../api/behavior';
import { BehaviorProvider } from '../contexts/BehaviorContext';
import Insights from './Insights';

vi.mock('../api/behavior', async () => {
  const actual =
    await vi.importActual<typeof import('../api/behavior')>('../api/behavior');
  return {
    ...actual,
    fetchBehaviorProfile: vi.fn(),
    fetchFrictionPoints: vi.fn(),
  };
});

const mockProfile = vi.mocked(fetchBehaviorProfile);
const mockFriction = vi.mocked(fetchFrictionPoints);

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
});
