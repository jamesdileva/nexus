import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  completeOnboarding,
  fetchOnboardingStatus,
} from '../api/onboarding';
import { fetchSettings, updateSettings } from '../api/settings';
import Onboarding from './Onboarding';

vi.mock('../api/onboarding', async () => {
  const actual =
    await vi.importActual<typeof import('../api/onboarding')>(
      '../api/onboarding',
    );
  return {
    ...actual,
    fetchOnboardingStatus: vi.fn(),
    completeOnboarding: vi.fn(),
  };
});

vi.mock('../api/settings', async () => {
  const actual =
    await vi.importActual<typeof import('../api/settings')>('../api/settings');
  return {
    ...actual,
    fetchSettings: vi.fn(),
    updateSettings: vi.fn(),
  };
});

const mockStatus = vi.mocked(fetchOnboardingStatus);
const mockComplete = vi.mocked(completeOnboarding);
const mockFetch = vi.mocked(fetchSettings);
const mockUpdate = vi.mocked(updateSettings);

const defaultSettings = {
  permissions: {},
  observation_days: 14,
  ai_enabled: true,
};

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/onboarding']}>
        <Routes>
          <Route path="/onboarding" element={<Onboarding />} />
          <Route path="/" element={<p>Dashboard reached</p>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  mockStatus.mockReset();
  mockComplete.mockReset();
  mockFetch.mockReset();
  mockUpdate.mockReset();
  mockUpdate.mockImplementation(async (update) => ({
    ...defaultSettings,
    ...update,
  }));
  mockComplete.mockResolvedValue({ onboarding_complete: true });
});

describe('Onboarding', () => {
  it('renders the welcome screen with permission toggles and period options', async () => {
    mockFetch.mockResolvedValue(defaultSettings);
    renderPage();

    expect(
      await screen.findByRole('heading', { name: 'Welcome to Nexus' }),
    ).toBeInTheDocument();
    expect(
      await screen.findByText('What may Nexus observe?'),
    ).toBeInTheDocument();
    for (const label of ['Applications', 'Browser', 'Files']) {
      expect(screen.getByLabelText(label)).toBeInTheDocument();
    }
    for (const days of [7, 14, 30]) {
      expect(screen.getByLabelText(`${days} days`)).toBeInTheDocument();
    }
  });

  it('saves selected permissions and period, then completes onboarding', async () => {
    mockFetch.mockResolvedValue(defaultSettings);
    renderPage();

    await screen.findByRole('button', { name: 'Complete setup' });

    fireEvent.click(screen.getByLabelText('Applications'));
    fireEvent.click(screen.getByLabelText('Browser'));
    fireEvent.click(screen.getByLabelText('7 days'));
    fireEvent.click(screen.getByRole('button', { name: 'Complete setup' }));

    await waitFor(() =>
      expect(mockUpdate).toHaveBeenCalledWith(
        {
          permissions: { applications: true, browser: true },
          observation_days: 7,
        },
        expect.anything(),
      ),
    );
    expect(mockComplete).toHaveBeenCalledTimes(1);
    expect(await screen.findByText('Dashboard reached')).toBeInTheDocument();
  }, 15000);

  it('unchecking a granted permission persists the removal', async () => {
    mockFetch.mockResolvedValue({
      permissions: { browser: true },
      observation_days: 14,
      ai_enabled: true,
    });
    renderPage();

    const browserToggle = await screen.findByLabelText('Browser');
    expect(browserToggle).toBeChecked();
    fireEvent.click(browserToggle);
    fireEvent.click(screen.getByRole('button', { name: 'Complete setup' }));

    await waitFor(() =>
      expect(mockUpdate).toHaveBeenCalledWith(
        {
          permissions: { browser: false },
          observation_days: 14,
        },
        expect.anything(),
      ),
    );
  }, 15000);

  it('shows an error state when loading settings fails', async () => {
    mockFetch.mockRejectedValue(new Error('backend down'));
    renderPage();

    expect(
      await screen.findByRole('alert'),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: 'Complete setup' }),
    ).not.toBeInTheDocument();
  });

  it('shows an error state when saving fails', async () => {
    mockFetch.mockResolvedValue(defaultSettings);
    mockUpdate.mockRejectedValue(new Error('backend down'));
    renderPage();

    await screen.findByRole('button', { name: 'Complete setup' });
    fireEvent.click(screen.getByRole('button', { name: 'Complete setup' }));

    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(mockComplete).not.toHaveBeenCalled();
  }, 15000);

  it('disables the button while saving', async () => {
    mockFetch.mockResolvedValue(defaultSettings);
    let resolveUpdate: (value: typeof defaultSettings) => void = () => {};
    mockUpdate.mockReturnValue(
      new Promise((resolve) => {
        resolveUpdate = resolve;
      }),
    );
    renderPage();

    await screen.findByRole('button', { name: 'Complete setup' });
    fireEvent.click(screen.getByRole('button', { name: 'Complete setup' }));

    const button = screen.getByRole('button', { name: 'Complete setup' });
    await waitFor(() => expect(button).toBeDisabled());
    resolveUpdate(defaultSettings);
  }, 15000);
});
