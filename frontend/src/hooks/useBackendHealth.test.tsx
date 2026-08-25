import { act, renderHook } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { checkBackendHealth } from '../api/health';
import { useBackendHealth } from './useBackendHealth';

vi.mock('../api/health', () => ({
  checkBackendHealth: vi.fn(),
}));

const mockHealth = vi.mocked(checkBackendHealth);

beforeEach(() => {
  vi.useFakeTimers();
  mockHealth.mockReset();
});

afterEach(() => {
  vi.useRealTimers();
});

describe('useBackendHealth', () => {
  it('becomes ready on the first successful probe', async () => {
    mockHealth.mockResolvedValue(true);
    const { result } = renderHook(() => useBackendHealth());
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(result.current).toEqual({ ready: true, waiting: false });
    expect(mockHealth).toHaveBeenCalledTimes(1);
  });

  it('keeps polling while the backend is down, then becomes ready', async () => {
    mockHealth
      .mockResolvedValueOnce(false)
      .mockResolvedValueOnce(false)
      .mockResolvedValue(true);
    const { result } = renderHook(() => useBackendHealth());
    await act(async () => {
      await vi.advanceTimersByTimeAsync(2_500);
    });
    expect(result.current).toEqual({ ready: true, waiting: false });
    expect(mockHealth).toHaveBeenCalledTimes(3);
  });

  it('gives up after the max wait and reports not ready', async () => {
    mockHealth.mockResolvedValue(false);
    const { result } = renderHook(() => useBackendHealth());
    await act(async () => {
      await vi.advanceTimersByTimeAsync(21_000);
    });
    expect(result.current).toEqual({ ready: false, waiting: false });
  });
});
