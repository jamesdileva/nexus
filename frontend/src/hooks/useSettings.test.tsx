import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchSettings, updateSettings } from '../api/settings';
import { useSettings, useUpdateSettings } from './useSettings';

vi.mock('../api/settings', async () => {
  const actual =
    await vi.importActual<typeof import('../api/settings')>('../api/settings');
  return {
    ...actual,
    fetchSettings: vi.fn(),
    updateSettings: vi.fn(),
  };
});

const mockFetch = vi.mocked(fetchSettings);
const mockUpdate = vi.mocked(updateSettings);

function createWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
  };
}

beforeEach(() => {
  mockFetch.mockReset();
  mockUpdate.mockReset();
});

describe('settings hooks', () => {
  it('useSettings returns settings once loaded', async () => {
    mockFetch.mockResolvedValue({
      permissions: { browser: true },
      observation_days: 7,
      ai_enabled: true,
    });
    const { result } = renderHook(() => useSettings(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.observation_days).toBe(7);
  });

  it('useUpdateSettings persists the response into the query cache', async () => {
    const saved = {
      permissions: {},
      observation_days: 30,
      ai_enabled: false,
    };
    mockUpdate.mockResolvedValue(saved);
    const client = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
        mutations: { retry: false },
      },
    });
    const wrapper = ({ children }: { children: React.ReactNode }) => (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    );

    const update = renderHook(() => useUpdateSettings(), { wrapper });
    await act(async () => {
      await update.result.current.mutateAsync({ ai_enabled: false });
    });

    await waitFor(() => expect(update.result.current.data).toEqual(saved));
    expect(client.getQueryData(['settings'])).toEqual(saved);
  });
});
