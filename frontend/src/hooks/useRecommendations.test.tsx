import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  fetchRecommendation,
  fetchRecommendations,
  generateRecommendations,
  submitFeedback,
  updateRecommendationStatus,
} from '../api/recommendations';
import {
  FEEDBACK_STATUS_BY_RATING,
  useGenerateRecommendations,
  useRecommendation,
  useRecommendations,
  useSubmitFeedback,
  useUpdateRecommendationStatus,
} from './useRecommendations';

vi.mock('../api/recommendations', async () => {
  const actual =
    await vi.importActual<typeof import('../api/recommendations')>(
      '../api/recommendations',
    );
  return {
    ...actual,
    fetchRecommendations: vi.fn(),
    fetchRecommendation: vi.fn(),
    updateRecommendationStatus: vi.fn(),
    submitFeedback: vi.fn(),
    generateRecommendations: vi.fn(),
  };
});

const mockList = vi.mocked(fetchRecommendations);
const mockDetail = vi.mocked(fetchRecommendation);
const mockUpdate = vi.mocked(updateRecommendationStatus);
const mockFeedback = vi.mocked(submitFeedback);
const mockGenerate = vi.mocked(generateRecommendations);

function makeWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    );
  };
}

beforeEach(() => {
  mockList.mockReset();
  mockDetail.mockReset();
  mockUpdate.mockReset();
  mockFeedback.mockReset();
  mockGenerate.mockReset();
});

describe('useRecommendations', () => {
  it('fetches the unfiltered list by default', async () => {
    mockList.mockResolvedValue({ recommendations: [], total_new: 0 });
    const { result } = renderHook(() => useRecommendations(), {
      wrapper: makeWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(mockList).toHaveBeenCalledWith(undefined, undefined);
  });

  it('passes a status filter through', async () => {
    mockList.mockResolvedValue({ recommendations: [], total_new: 0 });
    const { result } = renderHook(() => useRecommendations('accepted'), {
      wrapper: makeWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(mockList).toHaveBeenCalledWith('accepted', undefined);
  });

  it('passes a limit through for dashboard previews', async () => {
    mockList.mockResolvedValue({ recommendations: [], total_new: 0 });
    const { result } = renderHook(() => useRecommendations('new', 3), {
      wrapper: makeWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(mockList).toHaveBeenCalledWith('new', 3);
  });
});

describe('useRecommendation', () => {
  it('does not fetch until an id is selected', async () => {
    renderHook(() => useRecommendation(null), { wrapper: makeWrapper() });
    expect(mockDetail).not.toHaveBeenCalled();
  });

  it('fetches the selected recommendation', async () => {
    mockDetail.mockResolvedValue({ id: 'rec-1' } as never);
    const { result } = renderHook(() => useRecommendation('rec-1'), {
      wrapper: makeWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(mockDetail).toHaveBeenCalledWith('rec-1');
  });
});

describe('useUpdateRecommendationStatus', () => {
  it('updates status and refreshes recommendation queries', async () => {
    mockUpdate.mockResolvedValue({ id: 'rec-1', status: 'dismissed' });
    const client = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    const invalidateSpy = vi.spyOn(client, 'invalidateQueries');
    const wrapper = function Wrapper({ children }: { children: React.ReactNode }) {
      return (
        <QueryClientProvider client={client}>{children}</QueryClientProvider>
      );
    };
    const { result } = renderHook(() => useUpdateRecommendationStatus(), {
      wrapper,
    });
    act(() => {
      result.current.mutate({ id: 'rec-1', status: 'dismissed' });
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(mockUpdate).toHaveBeenCalledWith('rec-1', 'dismissed');
    expect(invalidateSpy).toHaveBeenCalledWith({
      queryKey: ['recommendations'],
    });
  });
});

describe('useSubmitFeedback', () => {  it('maps ratings to lifecycle statuses and chains both calls', async () => {
    mockFeedback.mockResolvedValue({
      id: 'fb-1',
      recommendation_id: 'rec-1',
      rating: 'useful',
    });
    mockUpdate.mockResolvedValue({ id: 'rec-1', status: 'accepted' });
    const { result } = renderHook(() => useSubmitFeedback(), {
      wrapper: makeWrapper(),
    });
    act(() => {
      result.current.mutate({ id: 'rec-1', rating: 'useful' });
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(FEEDBACK_STATUS_BY_RATING.useful).toBe('accepted');
    expect(FEEDBACK_STATUS_BY_RATING.not_useful).toBe('viewed');
    expect(FEEDBACK_STATUS_BY_RATING.ignore).toBe('dismissed');
    expect(mockFeedback).toHaveBeenCalledWith('rec-1', 'useful', undefined);
    expect(mockUpdate).toHaveBeenCalledWith('rec-1', 'accepted');
    expect(result.current.data?.rating).toBe('useful');
  });

  it('does not touch status when feedback submission fails', async () => {
    mockFeedback.mockRejectedValue(new Error('boom'));
    const { result } = renderHook(() => useSubmitFeedback(), {
      wrapper: makeWrapper(),
    });
    act(() => {
      result.current.mutate({ id: 'rec-1', rating: 'ignore' });
    });
    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(mockUpdate).not.toHaveBeenCalled();
  });
});

describe('useGenerateRecommendations', () => {
  it('posts once and reports the generated count', async () => {
    mockGenerate.mockResolvedValue({ generated: 2, recommendations: [] });
    const { result } = renderHook(() => useGenerateRecommendations(), {
      wrapper: makeWrapper(),
    });
    act(() => {
      result.current.mutate();
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(mockGenerate).toHaveBeenCalledTimes(1);
    expect(result.current.data?.generated).toBe(2);
  });
});
