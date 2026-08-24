import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import Dashboard from './Dashboard';
import { fetchTodaySummary, type TodaySummary } from '../api/activity';

vi.mock('../api/activity', async () => {
  const actual =
    await vi.importActual<typeof import('../api/activity')>('../api/activity');
  return { ...actual, fetchTodaySummary: vi.fn() };
});

const mockFetch = vi.mocked(fetchTodaySummary);

function renderWithProviders(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

beforeEach(() => {
  mockFetch.mockReset();
});

describe('Dashboard', () => {
  it('renders total time and top app once loaded', async () => {
    mockFetch.mockResolvedValue({
      total_duration_ms: 2 * 3_600_000 + 5 * 60_000,
      top_apps: [{ app: 'Code.exe', duration_ms: 2 * 3_600_000 }],
    });
    renderWithProviders(<Dashboard />);
    await waitFor(() =>
      expect(screen.getByText('Total time today')).toBeInTheDocument(),
    );
    expect(screen.getByText('2h 5m')).toBeInTheDocument();
    expect(screen.getByText('Code.exe')).toBeInTheDocument();
  });

  it('shows the recommendation preview placeholder', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    renderWithProviders(<Dashboard />);
    expect(
      await screen.findByText('Recommendation preview'),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/observation period completes/i),
    ).toBeInTheDocument();
    expect(await screen.findByText('None recorded yet')).toBeInTheDocument();
  });

  it('shows a loading state while fetching', () => {
    mockFetch.mockReturnValue(new Promise<TodaySummary>(() => {}));
    renderWithProviders(<Dashboard />);
    expect(screen.getByRole('status')).toHaveTextContent('Loading');
  });

  it('shows an error state when the backend is unreachable', async () => {
    mockFetch.mockRejectedValue(new Error('network down'));
    renderWithProviders(<Dashboard />);
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
  });
});
