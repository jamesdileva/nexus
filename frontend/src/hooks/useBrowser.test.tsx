import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderHook, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  fetchBookmarks,
  fetchSearchCategories,
  fetchTopDomains,
} from '../api/browser';
import {
  useBookmarks,
  useSearchCategories,
  useTopDomains,
} from './useBrowser';

vi.mock('../api/browser', async () => {
  const actual =
    await vi.importActual<typeof import('../api/browser')>('../api/browser');
  return {
    ...actual,
    fetchTopDomains: vi.fn(),
    fetchBookmarks: vi.fn(),
    fetchSearchCategories: vi.fn(),
  };
});

const mockDomains = vi.mocked(fetchTopDomains);
const mockBookmarks = vi.mocked(fetchBookmarks);
const mockCategories = vi.mocked(fetchSearchCategories);

function createWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
  };
}

beforeEach(() => {
  mockDomains.mockReset();
  mockBookmarks.mockReset();
  mockCategories.mockReset();
});

describe('useBrowser hooks', () => {
  it('useTopDomains returns domain stats', async () => {
    mockDomains.mockResolvedValue({
      domains: [{ domain: 'github.com', visit_count: 12, avg_duration_ms: 45_000 }],
    });
    const { result } = renderHook(() => useTopDomains(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.domains[0].domain).toBe('github.com');
  });

  it('useBookmarks surfaces backend errors', async () => {
    mockBookmarks.mockRejectedValue(new Error('boom'));
    const { result } = renderHook(() => useBookmarks(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isError).toBe(true));
  });

  it('useSearchCategories returns category counts', async () => {
    mockCategories.mockResolvedValue({
      categories: [{ category: 'Development', count: 8 }],
    });
    const { result } = renderHook(() => useSearchCategories(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.categories[0].category).toBe('Development');
  });
});
