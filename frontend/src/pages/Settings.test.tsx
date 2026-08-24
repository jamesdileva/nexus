import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchSettings, updateSettings } from '../api/settings';
import Settings from './Settings';

vi.mock('../api/settings', async () => {
  const actual =
    await vi.importActual<typeof import('../api/settings')>(
      '../api/settings',
    );
  return {
    ...actual,
    fetchSettings: vi.fn(),
    updateSettings: vi.fn(),
  };
});

const mockFetch = vi.mocked(fetchSettings);
const mockUpdate = vi.mocked(updateSettings);

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <Settings />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe('Settings', () => {
  it('shows a loading state first', () => {
    mockFetch.mockReturnValue(new Promise(() => undefined));
    renderPage();
    expect(screen.getByRole('status')).toHaveTextContent('Loading settings…');
  });

  it('surfaces backend failures', async () => {
    mockFetch.mockRejectedValue(new Error('backend down'));
    renderPage();
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Could not load your settings.',
    );
  });

  it('renders permissions, observation and data controls sections', async () => {
    mockFetch.mockResolvedValue({
      permissions: { applications: true },
      observation_days: 14,
      ai_enabled: true,
    });
    renderPage();

    expect(
      await screen.findByText('Permissions'),
    ).toBeInTheDocument();
    expect(screen.getByText('Observation')).toBeInTheDocument();
    expect(screen.getByText('Data controls')).toBeInTheDocument();
    expect(
      screen.getByRole('checkbox', { name: 'Applications' }),
    ).toBeChecked();
    expect(screen.getByRole('checkbox', { name: 'Browser' })).not.toBeChecked();
    expect(screen.getByRole('checkbox', { name: 'Files' })).not.toBeChecked();
  });

  it('persists permission toggles immediately', async () => {
    mockFetch.mockResolvedValue({
      permissions: { applications: true },
      observation_days: 14,
      ai_enabled: true,
    });
    mockUpdate.mockImplementation(async (update) => ({
      permissions: update.permissions ?? {},
      observation_days: 14,
      ai_enabled: true,
    }));
    renderPage();

    fireEvent.click(
      await screen.findByRole('checkbox', { name: 'Browser' }),
    );

    await waitFor(() => {
      expect(mockUpdate).toHaveBeenCalledTimes(1);
    });
    expect(mockUpdate.mock.calls[0][0]).toEqual({
      permissions: { applications: true, browser: true },
    });
  });

  it('surfaces save failures for toggles', async () => {
    mockFetch.mockResolvedValue({
      permissions: {},
      observation_days: 14,
      ai_enabled: true,
    });
    mockUpdate.mockRejectedValue(new Error('backend down'));
    renderPage();

    fireEvent.click(
      await screen.findByRole('checkbox', { name: 'Applications' }),
    );

    const alerts = await screen.findAllByRole('alert');
    expect(
      alerts.some((alert) =>
        alert.textContent?.includes('Could not save your settings.'),
      ),
    ).toBe(true);
  });

  it('exposes the observation period selector', async () => {
    mockFetch.mockResolvedValue({
      permissions: {},
      observation_days: 7,
      ai_enabled: true,
    });
    renderPage();

    expect(
      await screen.findByRole('radio', { name: '7 days' }),
    ).toBeChecked();
    expect(screen.getByRole('button', { name: 'Restart Observation' }));
  });
});
