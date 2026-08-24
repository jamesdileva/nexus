import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { restartOnboarding } from '../api/onboarding';
import { updateSettings } from '../api/settings';
import ObservationSettings from './ObservationSettings';

vi.mock('../api/settings', async () => {
  const actual =
    await vi.importActual<typeof import('../api/settings')>(
      '../api/settings',
    );
  return {
    ...actual,
    updateSettings: vi.fn(),
  };
});

vi.mock('../api/onboarding', async () => {
  const actual =
    await vi.importActual<typeof import('../api/onboarding')>(
      '../api/onboarding',
    );
  return {
    ...actual,
    restartOnboarding: vi.fn(),
  };
});

const mockUpdate = vi.mocked(updateSettings);
const mockRestart = vi.mocked(restartOnboarding);

function renderComponent(observationDays = 14) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <ObservationSettings
        initial={{
          permissions: {},
          observation_days: observationDays,
          ai_enabled: true,
        }}
      />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe('ObservationSettings', () => {
  it('marks the configured period as selected', () => {
    renderComponent(7);
    expect(
      screen.getByRole('radio', { name: '7 days' }),
    ).toBeChecked();
    expect(
      screen.getByRole('radio', { name: '30 days' }),
    ).not.toBeChecked();
  });

  it('saves a newly selected observation period', async () => {
    mockUpdate.mockResolvedValue({
      permissions: {},
      observation_days: 30,
      ai_enabled: true,
    });
    renderComponent(14);

    fireEvent.click(screen.getByRole('radio', { name: '30 days' }));
    fireEvent.click(screen.getByRole('button', { name: 'Save period' }));

    await waitFor(() => {
      expect(mockUpdate).toHaveBeenCalledTimes(1);
    });
    expect(mockUpdate.mock.calls[0][0]).toEqual({ observation_days: 30 });
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Observation period saved.',
    );
  });

  it('surfaces save failures', async () => {
    mockUpdate.mockRejectedValue(new Error('backend down'));
    renderComponent(14);

    fireEvent.click(screen.getByRole('button', { name: 'Save period' }));

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent('Could not save your settings.');
  });

  it('restarts the observation period without deleting data', async () => {
    mockRestart.mockResolvedValue({ onboarding_complete: false });
    renderComponent(14);

    fireEvent.click(screen.getByRole('button', { name: 'Restart Observation' }));

    await waitFor(() => {
      expect(mockRestart).toHaveBeenCalledTimes(1);
    });
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Observation restarted',
    );
  });

  it('surfaces restart failures', async () => {
    mockRestart.mockRejectedValue(new Error('backend down'));
    renderComponent(14);

    fireEvent.click(screen.getByRole('button', { name: 'Restart Observation' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Could not restart the observation period.',
    );
  });
});
