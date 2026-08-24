import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderHook, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  fetchAppBreakdown,
  fetchHistory,
  fetchTodaySummary,
} from '../api/activity';
import {
  useAppBreakdown,
  useHistory,
  useTodaySummary,
} from './useActivity';

vi.mock('../api/activity', async () => {
  const actual =
    await vi.importActual<typeof import('../api/activity')>('../api/activity');
  return {
    ...actual,
    fetchTodaySummary: vi.fn(),
    fetchHistory: vi.fn(),
    fetchAppBreakdown: vi.fn(),
  };
});

const mockToday = vi.mocked(fetchTodaySummary);
const mockHistory = vi.mocked(fetchHistory);
const mockBreakdown = vi.mocked(fetchAppBreakdown);

function createWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
  };
}

beforeEach(() => {
  mockToday.mockReset();
  mockHistory.mockReset();
  mockBreakdown.mockReset();
});

describe('useActivity hooks', () => {
  it('useTodaySummary returns the summary', async () => {
    mockToday.mockResolvedValue({ total_duration_ms: 61_000, top_apps: [] });
    const { result } = renderHook(() => useTodaySummary(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.total_duration_ms).toBe(61_000);
  });

  it('useHistory requests the selected day window', async () => {
    mockHistory.mockResolvedValue({
      daily_totals: [{ date: '2026-08-23', duration_ms: 61_000 }],
      hourly_pattern: Array<number>(24).fill(0),
    });
    const { result } = renderHook(() => useHistory(7), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(mockHistory).toHaveBeenCalledWith(7);
  });

  it('useAppBreakdown surfaces backend errors', async () => {
    mockBreakdown.mockRejectedValue(new Error('boom'));
    const { result } = renderHook(() => useAppBreakdown(1), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isError).toBe(true));
  });
});
