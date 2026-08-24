import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  completeOnboarding,
  fetchOnboardingStatus,
} from '../api/onboarding';
import { useCompleteOnboarding, useOnboardingStatus } from './useOnboarding';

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

const mockStatus = vi.mocked(fetchOnboardingStatus);
const mockComplete = vi.mocked(completeOnboarding);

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
  mockComplete.mockReset();
});

describe('onboarding hooks', () => {
  it('useOnboardingStatus returns the status', async () => {
    mockStatus.mockResolvedValue({
      onboarding_complete: false,
      observation_days_remaining: 14,
    });
    const { result } = renderHook(() => useOnboardingStatus(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.observation_days_remaining).toBe(14);
  });

  it('useOnboardingStatus surfaces backend errors', async () => {
    mockStatus.mockRejectedValue(new Error('boom'));
    const { result } = renderHook(() => useOnboardingStatus(), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isError).toBe(true));
  });

  it('useCompleteOnboarding posts and invalidates the status query', async () => {
    mockStatus.mockResolvedValue({
      onboarding_complete: false,
      observation_days_remaining: 14,
    });
    mockComplete.mockResolvedValue({ onboarding_complete: true });

    const client = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    const wrapper = ({ children }: { children: React.ReactNode }) => (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    );

    // Prime the cache so we can observe the invalidation refetch.
    const { result } = renderHook(() => useOnboardingStatus(), { wrapper });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    const complete = renderHook(() => useCompleteOnboarding(), { wrapper });
    await act(async () => {
      await complete.result.current.mutateAsync();
    });

    expect(mockComplete).toHaveBeenCalledTimes(1);
    // The invalidation triggers a background refetch of the status query.
    await waitFor(() => expect(mockStatus).toHaveBeenCalledTimes(2));
  });
});
