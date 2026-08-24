import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import Dashboard from './Dashboard';
import { fetchTodaySummary, type TodaySummary } from '../api/activity';
import { fetchDailyReport, type DailyReport } from '../api/reports';
import { fetchOnboardingStatus } from '../api/onboarding';
import { fetchSettings } from '../api/settings';

vi.mock('../api/activity', async () => {
  const actual =
    await vi.importActual<typeof import('../api/activity')>('../api/activity');
  return { ...actual, fetchTodaySummary: vi.fn() };
});

vi.mock('../api/reports', async () => {
  const actual =
    await vi.importActual<typeof import('../api/reports')>('../api/reports');
  return { ...actual, fetchDailyReport: vi.fn() };
});

vi.mock('../api/onboarding', async () => {
  const actual =
    await vi.importActual<typeof import('../api/onboarding')>(
      '../api/onboarding',
    );
  return { ...actual, fetchOnboardingStatus: vi.fn() };
});

vi.mock('../api/settings', async () => {
  const actual =
    await vi.importActual<typeof import('../api/settings')>('../api/settings');
  return { ...actual, fetchSettings: vi.fn() };
});

const mockFetch = vi.mocked(fetchTodaySummary);
const mockReportFetch = vi.mocked(fetchDailyReport);
const mockOnboarding = vi.mocked(fetchOnboardingStatus);
const mockSettings = vi.mocked(fetchSettings);

const emptyReport: DailyReport = {
  date: '2024-01-15',
  total_duration_ms: 0,
  top_apps: [],
  session_count: 0,
  peak_hours: [],
  app_switches: 0,
};

function renderWithProviders(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

beforeEach(() => {
  mockFetch.mockReset();
  mockReportFetch.mockReset();
  mockReportFetch.mockResolvedValue(emptyReport);
  mockOnboarding.mockResolvedValue({
    onboarding_complete: true,
    observation_days_remaining: 7,
  });
  mockSettings.mockResolvedValue({
    permissions: {},
    observation_days: 14,
    ai_enabled: true,
  });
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

  it('renders the daily report card when activity exists', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    mockReportFetch.mockResolvedValue({
      ...emptyReport,
      total_duration_ms: 3_600_000,
      session_count: 2,
      app_switches: 7,
    });
    renderWithProviders(<Dashboard />);

    expect(await screen.findByText('Sessions')).toBeInTheDocument();
    expect(screen.getByText('1h')).toBeInTheDocument();
  });

  it('shows an empty note when nothing was recorded today', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    mockReportFetch.mockResolvedValue(emptyReport);
    renderWithProviders(<Dashboard />);

    expect(
      await screen.findByText('No activity recorded yet today.'),
    ).toBeInTheDocument();
  });

  it('shows a loading state while fetching', () => {
    mockFetch.mockReturnValue(new Promise<TodaySummary>(() => {}));
    renderWithProviders(<Dashboard />);
    const statuses = screen.getAllByRole('status');
    expect(
      statuses.some((el) => /Loading/.test(el.textContent ?? '')),
    ).toBe(true);
  });

  it('shows an error state when the backend is unreachable', async () => {
    mockFetch.mockRejectedValue(new Error('network down'));
    renderWithProviders(<Dashboard />);
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
  });

  it('shows the observation period progress', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    renderWithProviders(<Dashboard />);

    expect(await screen.findByText('Observation period')).toBeInTheDocument();
    expect(screen.getByTestId('days-remaining').textContent).toBe('7');
    expect(screen.getByRole('progressbar')).toBeInTheDocument();
  });
});
