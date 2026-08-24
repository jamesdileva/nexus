import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderHook, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  fetchBehaviorProfile,
  fetchFrictionPoints,
  fetchWorkflows,
} from '../api/behavior';
import { useBehaviorProfile, useFrictionPoints, useWorkflows } from './useBehavior';

vi.mock('../api/behavior', async () => {
  const actual =
    await vi.importActual<typeof import('../api/behavior')>('../api/behavior');
  return {
    ...actual,
    fetchBehaviorProfile: vi.fn(),
    fetchWorkflows: vi.fn(),
    fetchFrictionPoints: vi.fn(),
  };
});

const mockProfile = vi.mocked(fetchBehaviorProfile);
const mockWorkflows = vi.mocked(fetchWorkflows);
const mockFriction = vi.mocked(fetchFrictionPoints);

function createWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
  };
}

beforeEach(() => {
  mockProfile.mockReset();
  mockWorkflows.mockReset();
  mockFriction.mockReset();
});

describe('useBehavior hooks', () => {
  it('useBehaviorProfile returns the profile', async () => {
    mockProfile.mockResolvedValue({
      interests: ['Development'],
      workflows: [],
      pain_points: [],
      friction_score: 0.25,
      generated_at: null,
    });
    const { result } = renderHook(() => useBehaviorProfile(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.interests).toEqual(['Development']);
  });

  it('useWorkflows surfaces backend errors', async () => {
    mockWorkflows.mockRejectedValue(new Error('boom'));
    const { result } = renderHook(() => useWorkflows(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isError).toBe(true));
  });

  it('useFrictionPoints returns friction points', async () => {
    mockFriction.mockResolvedValue({
      friction_points: [
        {
          type: 'repeated_actions',
          severity: 'low',
          count: 6,
          context: 'same sequence repeated',
          threshold: 5,
        },
      ],
    });
    const { result } = renderHook(() => useFrictionPoints(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.friction_points[0].type).toBe('repeated_actions');
  });
});
