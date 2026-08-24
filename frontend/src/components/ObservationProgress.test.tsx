import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchOnboardingStatus } from '../api/onboarding';
import { fetchSettings } from '../api/settings';
import ObservationProgress from './ObservationProgress';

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

const mockStatus = vi.mocked(fetchOnboardingStatus);
const mockFetch = vi.mocked(fetchSettings);

function renderWithProviders(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>{ui}</QueryClientProvider>,
  );
}

beforeEach(() => {
  mockStatus.mockReset();
  mockFetch.mockReset();
});

describe('ObservationProgress', () => {
  it('shows days remaining and progress percentage', async () => {
    mockStatus.mockResolvedValue({
      onboarding_complete: true,
      observation_days_remaining: 5,
    });
    mockFetch.mockResolvedValue({
      permissions: {},
      observation_days: 7,
      ai_enabled: true,
    });
    renderWithProviders(<ObservationProgress />);

    expect(await screen.findByText(/Day 2 of 7/)).toBeInTheDocument();
    expect(screen.getByTestId('days-remaining').textContent).toBe('5');
    expect(screen.getByRole('progressbar')).toHaveAttribute(
      'aria-valuenow',
      '29',
    );
  });

  it('clamps the bar at 100% once the period is over', async () => {
    mockStatus.mockResolvedValue({
      onboarding_complete: true,
      observation_days_remaining: 0,
    });
    mockFetch.mockResolvedValue({
      permissions: {},
      observation_days: 14,
      ai_enabled: true,
    });
    renderWithProviders(<ObservationProgress />);

    expect(await screen.findByRole('progressbar')).toHaveAttribute(
      'aria-valuenow',
      '100',
    );
  });

  it('renders a loading state while fetching', () => {
    mockStatus.mockReturnValue(new Promise(() => {}));
    renderWithProviders(<ObservationProgress />);
    expect(
      screen.getByText(/Loading observation progress/i),
    ).toBeInTheDocument();
  });

  it('renders an error state when the backend is unreachable', async () => {
    mockStatus.mockRejectedValue(new Error('network down'));
    renderWithProviders(<ObservationProgress />);
    expect(
      await screen.findByRole('alert'),
    ).toBeInTheDocument();
  });
});
