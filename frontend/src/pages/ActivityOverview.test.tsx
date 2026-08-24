import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  fetchAppBreakdown,
  fetchHistory,
  type AppBreakdownData,
  type HistoryData,
} from '../api/activity';
import { fetchWeeklyReport, type WeeklyReport } from '../api/reports';
import { ActivityProvider } from '../contexts/ActivityContext';
import ActivityOverview from './ActivityOverview';

vi.mock('../api/activity', async () => {
  const actual =
    await vi.importActual<typeof import('../api/activity')>(
      '../api/activity',
    );
  return {
    ...actual,
    fetchHistory: vi.fn(),
    fetchAppBreakdown: vi.fn(),
  };
});

vi.mock('../api/reports', async () => {
  const actual =
    await vi.importActual<typeof import('../api/reports')>('../api/reports');
  return {
    ...actual,
    fetchWeeklyReport: vi.fn(),
  };
});

const mockHistory = vi.mocked(fetchHistory);
const mockBreakdown = vi.mocked(fetchAppBreakdown);
const mockWeekly = vi.mocked(fetchWeeklyReport);

const historyData: HistoryData = {
  daily_totals: [{ date: '2024-01-15', duration_ms: 60_000 }],
  hourly_pattern: new Array(24).fill(0),
};

const breakdownData: AppBreakdownData = {
  breakdown: [
    {
      application: 'code.exe',
      category: 'Development',
      total_ms: 60_000,
      percentage: 100,
    },
  ],
};

const weeklyReport: WeeklyReport = {
  start_date: '2024-01-08',
  end_date: '2024-01-14',
  total_duration_ms: 120_000,
  top_apps: [],
  session_count: 2,
  peak_hours: [],
  app_switches: 3,
  daily_totals: [],
  browser: {
    total_browsing_ms: 1_800_000,
    visit_count: 25,
    bookmark_count: 4,
    top_domains: [{ domain: 'github.com', visits: 15, duration_ms: 900_000 }],
    search_categories: [{ category: 'development', count: 3 }],
    daily_totals: [
      { date: '2024-01-08', duration_ms: 300_000 },
      { date: '2024-01-09', duration_ms: 0 },
    ],
  },
};

function createWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return (
      <QueryClientProvider client={client}>
        <ActivityProvider>{children}</ActivityProvider>
      </QueryClientProvider>
    );
  };
}

beforeEach(() => {
  mockHistory.mockReset();
  mockBreakdown.mockReset();
  mockWeekly.mockReset();
  mockHistory.mockResolvedValue(historyData);
  mockBreakdown.mockResolvedValue(breakdownData);
});

describe('ActivityOverview page', () => {
  it('shows activity content on the default tab', async () => {
    render(<ActivityOverview />, { wrapper: createWrapper() });

    expect(
      screen.getByRole('tab', { name: 'Activity', selected: true }),
    ).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.getByText('Time by application')).toBeInTheDocument(),
    );
    expect(screen.queryByText('Browser report')).not.toBeInTheDocument();
  });

  it('renders the browser report card on the browser tab', async () => {
    mockWeekly.mockResolvedValue(weeklyReport);
    render(<ActivityOverview />, { wrapper: createWrapper() });

    fireEvent.click(screen.getByRole('tab', { name: 'Browser' }));

    expect(
      await screen.findByRole('article', { name: 'Browser report' }),
    ).toBeInTheDocument();
    expect(
      screen.getByText('Browsing trends (2024-01-08 to 2024-01-14)'),
    ).toBeInTheDocument();
    expect(screen.getByText('github.com - 15 visits - 15m')).toBeInTheDocument();
    expect(screen.getByText('development (3)')).toBeInTheDocument();
    expect(mockWeekly).toHaveBeenCalled();
  });

  it('shows a loading state while the weekly report loads', async () => {
    mockWeekly.mockReturnValue(new Promise(() => {}));
    render(<ActivityOverview />, { wrapper: createWrapper() });

    fireEvent.click(screen.getByRole('tab', { name: 'Browser' }));

    expect(await screen.findByRole('status')).toHaveTextContent(/loading/i);
  });

  it('shows an error state when the weekly report fails', async () => {
    mockWeekly.mockRejectedValue(new Error('connection refused'));
    render(<ActivityOverview />, { wrapper: createWrapper() });

    fireEvent.click(screen.getByRole('tab', { name: 'Browser' }));

    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent(/browser data/i),
    );
  });

  it('falls back to an empty note when no browser section exists', async () => {
    mockWeekly.mockResolvedValue({ ...weeklyReport, browser: null });
    render(<ActivityOverview />, { wrapper: createWrapper() });

    fireEvent.click(screen.getByRole('tab', { name: 'Browser' }));

    expect(
      await screen.findByText('No browser report available.'),
    ).toBeInTheDocument();
  });
});
