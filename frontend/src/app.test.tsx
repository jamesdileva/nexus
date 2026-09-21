import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './app';
import indexCss from './index.css?raw';
import { useBackendHealth } from './hooks/useBackendHealth';

vi.mock('./hooks/useBackendHealth');

const mockHealth = vi.mocked(useBackendHealth);

vi.mock('./api/activity', async () => {
  const actual =
    await vi.importActual<typeof import('./api/activity')>('./api/activity');
  return {
    ...actual,
    fetchTodaySummary: vi.fn().mockResolvedValue({
      total_duration_ms: 3_660_000,
      top_apps: [{ app: 'Code.exe', duration_ms: 3_600_000 }],
    }),
    fetchHistory: vi.fn().mockResolvedValue({
      daily_totals: [{ date: '2026-08-23', duration_ms: 3_660_000 }],
      hourly_pattern: Array<number>(24).fill(0),
    }),
    fetchAppBreakdown: vi.fn().mockResolvedValue({
      breakdown: [
        {
          application: 'Code.exe',
          category: 'Development',
          total_ms: 3_600_000,
          percentage: 98.4,
        },
        {
          application: 'chrome.exe',
          category: null,
          total_ms: 60_000,
          percentage: 1.6,
        },
      ],
    }),
  };
});

describe('App', () => {
  beforeEach(() => {
    window.history.pushState({}, '', '/');
    mockHealth.mockReturnValue({ ready: true, waiting: false });
  });

  it('holds data routes behind a connecting status until the backend is ready', () => {
    mockHealth.mockReturnValue({ ready: false, waiting: true });
    render(<App />);
    expect(screen.getByRole('status')).toHaveTextContent(
      'Connecting to the local Nexus service',
    );
    expect(screen.queryByText('Total time today')).not.toBeInTheDocument();
  });

  it('renders the dashboard route with live data', async () => {
    render(<App />);
    expect(screen.getByRole('link', { name: 'Dashboard' })).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.getByText('Total time today')).toBeInTheDocument(),
    );
    expect(screen.getByText('1h 1m')).toBeInTheDocument();
    expect(screen.getAllByText('Code.exe').length).toBeGreaterThanOrEqual(2);
  });

  it('renders the activity overview route with chart and table', async () => {
    window.history.pushState({}, '', '/activity');
    render(<App />);
    await waitFor(() =>
      expect(screen.getByTestId('chart-row-Code.exe')).toBeInTheDocument(),
    );
    expect(screen.getByText('App breakdown')).toBeInTheDocument();
    expect(screen.getByTestId('chart-row-chrome.exe')).toBeInTheDocument();
    expect(screen.getAllByText('chrome.exe').length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText(/Daily totals/i)).toBeInTheDocument();
  });

  it('marks the current nav route and keeps visited links uniform', async () => {
    window.history.pushState({}, '', '/insights');
    render(<App />);
    await waitFor(() =>
      expect(screen.getByRole('link', { name: 'Insights' })).toHaveAttribute(
        'aria-current',
        'page',
      ),
    );
    expect(
      screen.getByRole('link', { name: 'Dashboard' }),
    ).not.toHaveAttribute('aria-current');
    // Visited links keep the uniform nav color (no default purple).
    expect(indexCss).toMatch(/nav a:visited/);
  });
});
