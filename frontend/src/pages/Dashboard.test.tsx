import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import Dashboard from './Dashboard';
import { fetchTodaySummary, type TodaySummary } from '../api/activity';
import { fetchDailyReport, type DailyReport } from '../api/reports';
import { fetchOnboardingStatus } from '../api/onboarding';
import { fetchSettings } from '../api/settings';
import {
  fetchBehaviorProfile,
  fetchFrictionPoints,
  fetchWorkflows,
} from '../api/behavior';
import { fetchTopDomains } from '../api/browser';
import { fetchRecommendations } from '../api/recommendations';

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

vi.mock('../api/browser', async () => {
  const actual =
    await vi.importActual<typeof import('../api/browser')>('../api/browser');
  return { ...actual, fetchTopDomains: vi.fn() };
});

vi.mock('../api/recommendations', async () => {
  const actual =
    await vi.importActual<typeof import('../api/recommendations')>(
      '../api/recommendations',
    );
  return { ...actual, fetchRecommendations: vi.fn() };
});

const mockFetch = vi.mocked(fetchTodaySummary);
const mockReportFetch = vi.mocked(fetchDailyReport);
const mockOnboarding = vi.mocked(fetchOnboardingStatus);
const mockSettings = vi.mocked(fetchSettings);
const mockProfile = vi.mocked(fetchBehaviorProfile);
const mockFriction = vi.mocked(fetchFrictionPoints);
const mockWorkflows = vi.mocked(fetchWorkflows);
const mockBrowserDomains = vi.mocked(fetchTopDomains);
const mockRecommendations = vi.mocked(fetchRecommendations);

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
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  window.localStorage.clear();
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
  mockProfile.mockResolvedValue({
    interests: [],
    workflows: [],
    pain_points: [],
    friction_score: 0.25,
    generated_at: null,
  });
  mockFriction.mockResolvedValue({ friction_points: [] });
  mockWorkflows.mockResolvedValue({ workflows: [] });
  mockBrowserDomains.mockResolvedValue({ domains: [] });
  mockRecommendations.mockResolvedValue({
    recommendations: [],
    total_new: 0,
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
    expect(screen.getAllByText('Code.exe').length).toBeGreaterThanOrEqual(1);
  });

  it('renders without crashing when the payload lacks top_apps', async () => {
    // Regression for the packaged-app white screen: outside the Vite dev
    // server there is no /api proxy, so a relative axios baseURL made
    // requests hit the webview origin and receive index.html back as a
    // truthy string. `data?.top_apps[0]` then threw before React could
    // mount, leaving #root empty. A truthy payload without top_apps must
    // degrade to the empty-state copy instead of crashing the tree.
    mockFetch.mockResolvedValue({} as unknown as TodaySummary);
    renderWithProviders(<Dashboard />);
    expect(
      await screen.findByText('Total time today'),
    ).toBeInTheDocument();
    expect(screen.getByText('None recorded yet')).toBeInTheDocument();
  });

  it('shows the recommendation preview placeholder', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    renderWithProviders(<Dashboard />);
    expect(
      await screen.findByText(/Recommendation preview/),
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/no recommendations yet/i),
    ).toBeInTheDocument();
    expect(await screen.findByText('None recorded yet')).toBeInTheDocument();
  });

  it('previews the latest recommendations with a link to the full list', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    mockRecommendations.mockResolvedValue({
      recommendations: [
        {
          id: 'rec-1',
          title: 'Batch your morning checks',
          description: 'You switch apps 24 times before 10am.',
          category: 'automation',
          evidence: ['excessive_switching: 2026-08-20 14:00'],
          confidence: 0.9,
          potential_benefit: '~3 hours/month saved',
          status: 'new',
          dismissed_reason: null,
          created_at: '2026-08-24T08:00:00Z',
          updated_at: '2026-08-24T08:00:00Z',
        },
      ],
      total_new: 1,
    });
    renderWithProviders(<Dashboard />);

    expect(
      await screen.findByRole('list', { name: 'Latest recommendations' }),
    ).toBeInTheDocument();
    expect(screen.getByTestId('recommendation-rec-1')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /view all \(1\)/i })).toHaveAttribute(
      'href',
      '/recommendations',
    );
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

  it('renders the friction panel with a color-coded score', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    mockProfile.mockResolvedValue({
      interests: [],
      workflows: [],
      pain_points: [],
      friction_score: 0.7,
      generated_at: null,
    });
    renderWithProviders(<Dashboard />);

    const score = await screen.findByTestId('friction-score-value');
    expect(score).toHaveTextContent('70%');
    expect(score).toHaveAttribute('data-score-severity', 'high');
  });

  it('lists top friction points and the switching heatmap', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    mockFriction.mockResolvedValue({
      friction_points: [
        {
          type: 'excessive_switching',
          severity: 'high',
          count: 24,
          context: '24 app switches during 2026-08-20 14:00',
          threshold: 10,
          recommendation_hint:
            'Batch similar tasks into dedicated blocks (opportunity template: Context Switch Minimizer)',
        },
      ],
    });
    renderWithProviders(<Dashboard />);

    expect(
      await screen.findByRole('list', { name: 'Top friction points' }),
    ).toBeInTheDocument();
    expect(screen.getByTestId('friction-excessive_switching')).toBeInTheDocument();
    expect(screen.getByTestId('friction-heatmap')).toBeInTheDocument();
    expect(screen.getByTitle('2026-08-20 14:00 — 24 switches')).toBeInTheDocument();
  });

  it('shows an empty friction state before any signals exist', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    renderWithProviders(<Dashboard />);

    expect(await screen.findByText('No friction detected.')).toBeInTheDocument();
    expect(screen.getByText(/switching intensity/i)).toBeInTheDocument();
  });

  it('summarizes browser activity with top domain and visit total', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    mockBrowserDomains.mockResolvedValue({
      domains: [
        { domain: 'github.com', visit_count: 30, avg_duration_ms: 60_000 },
        { domain: 'news.ycombinator.com', visit_count: 10, avg_duration_ms: 20_000 },
      ],
    });
    renderWithProviders(<Dashboard />);

    expect(
      await screen.findByTestId('dashboard-top-domain'),
    ).toHaveTextContent('github.com');
    expect(screen.getByText('40')).toBeInTheDocument();
  });

  it('notes when no browser activity has been recorded', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    renderWithProviders(<Dashboard />);

    expect(
      await screen.findByText('No browser activity recorded yet.'),
    ).toBeInTheDocument();
  });

  it('surfaces a friction load failure separately', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    mockFriction.mockRejectedValue(new Error('boom'));
    renderWithProviders(<Dashboard />);

    expect(
      await screen.findByText('Could not load friction data.'),
    ).toBeInTheDocument();
    expect(screen.queryByTestId('friction-dashboard')).not.toBeInTheDocument();
  });

  it('renders the time usage chart for the apps recorded today', async () => {
    mockFetch.mockResolvedValue({
      total_duration_ms: 2 * 3_600_000 + 30 * 60_000,
      top_apps: [
        { app: 'Code.exe', duration_ms: 2 * 3_600_000 },
        { app: 'Chrome.exe', duration_ms: 30 * 60_000 },
      ],
    });
    renderWithProviders(<Dashboard />);

    expect(await screen.findByTestId('chart-row-Code.exe')).toBeInTheDocument();
    expect(screen.getByTestId('chart-row-Chrome.exe')).toBeInTheDocument();
  });

  it('omits the chart while nothing has been tracked today', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    renderWithProviders(<Dashboard />);

    expect(
      await screen.findByText('None recorded yet'),
    ).toBeInTheDocument();
    expect(screen.queryByLabelText('Time spent by application')).not.toBeInTheDocument();
  });

  it('lists detected workflows with their frequency', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    mockWorkflows.mockResolvedValue({
      workflows: [
        {
          id: 'wf-1',
          name: 'Morning triage',
          sequence: ['Code.exe', 'Chrome.exe'],
          frequency: 12,
          consistency: 0.9,
          confidence: 0.85,
          first_seen: '2026-08-01T09:00:00Z',
          last_seen: '2026-08-20T09:00:00Z',
        },
      ],
    });
    renderWithProviders(<Dashboard />);

    expect(await screen.findByTestId('workflow-wf-1')).toBeInTheDocument();
    expect(screen.getByText(/Seen 12x/)).toBeInTheDocument();
  });

  it('requests only the three newest new recommendations for the preview', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    renderWithProviders(<Dashboard />);

    await screen.findByText(/Recommendation preview/);
    await waitFor(() =>
      expect(mockRecommendations).toHaveBeenCalledWith('new', 3),
    );
  });

  it('collapses and expands dashboard sections', async () => {
    mockFetch.mockResolvedValue({ total_duration_ms: 0, top_apps: [] });
    renderWithProviders(<Dashboard />);

    const toggle = await screen.findByTestId('section-toggle-friction');
    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
  });
});
