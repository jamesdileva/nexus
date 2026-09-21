import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderHook, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchAiStatus } from '../api/ai';
import { useAiStatus } from './useAi';

vi.mock('../api/ai', async () => {
  const actual = await vi.importActual<typeof import('../api/ai')>(
    '../api/ai',
  );
  return { ...actual, fetchAiStatus: vi.fn() };
});

const mockStatus = vi.mocked(fetchAiStatus);

function createWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
  };
}

beforeEach(() => {
  mockStatus.mockReset();
});

describe('useAiStatus', () => {
  it('returns the AI status payload', async () => {
    mockStatus.mockResolvedValue({
      enabled: true,
      available: true,
      endpoint: 'http://127.0.0.1:11434',
      model: 'llama3.1:8b',
      models: ['llama3.1:8b'],
    });
    const { result } = renderHook(() => useAiStatus(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.model).toBe('llama3.1:8b');
  });

  it('surfaces backend errors', async () => {
    mockStatus.mockRejectedValue(new Error('boom'));
    const { result } = renderHook(() => useAiStatus(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isError).toBe(true));
  });
});
