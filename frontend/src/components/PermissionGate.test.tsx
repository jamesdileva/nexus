import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchSettings } from '../api/settings';
import PermissionGate from './PermissionGate';

vi.mock('../api/settings', async () => {
  const actual =
    await vi.importActual<typeof import('../api/settings')>('../api/settings');
  return { ...actual, fetchSettings: vi.fn() };
});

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
  mockFetch.mockReset();
});

describe('PermissionGate', () => {
  it('renders children when the permission is granted', async () => {
    mockFetch.mockResolvedValue({
      permissions: { browser: true },
      observation_days: 14,
      ai_enabled: true,
    });
    renderWithProviders(
      <PermissionGate permission="browser">
        <p>Browser insights</p>
      </PermissionGate>,
    );
    expect(
      await screen.findByText('Browser insights'),
    ).toBeInTheDocument();
  });

  it('hides content when the permission was not granted', async () => {
    mockFetch.mockResolvedValue({
      permissions: { browser: false },
      observation_days: 14,
      ai_enabled: true,
    });
    renderWithProviders(
      <PermissionGate permission="browser" fallback={<p>Locked</p>}>
        <p>Browser insights</p>
      </PermissionGate>,
    );
    await waitFor(() => expect(mockFetch).toHaveBeenCalled());
    expect(screen.queryByText('Browser insights')).not.toBeInTheDocument();
    expect(screen.getByText('Locked')).toBeInTheDocument();
  });

  it('shows nothing without a fallback while loading or denied', () => {
    mockFetch.mockReturnValue(new Promise(() => {}));
    renderWithProviders(
      <PermissionGate permission="files">
        <p>File insights</p>
      </PermissionGate>,
    );
    expect(screen.queryByText('File insights')).not.toBeInTheDocument();
  });

  it('falls back to locked content on backend errors', async () => {
    mockFetch.mockRejectedValue(new Error('network down'));
    renderWithProviders(
      <PermissionGate permission="files" fallback={<p>Locked</p>}>
        <p>File insights</p>
      </PermissionGate>,
    );
    expect(await screen.findByText('Locked')).toBeInTheDocument();
    expect(screen.queryByText('File insights')).not.toBeInTheDocument();
  });
});
