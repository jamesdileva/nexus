import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  fetchFeedbackHistory,
  fetchRecommendation,
  fetchRecommendations,
  generateRecommendations,
  submitFeedback,
  updateRecommendationStatus,
  type FeedbackHistoryData,
  type FeedbackRating,
  type FeedbackResultData,
  type GenerateRecommendationsData,
  type RecommendationData,
  type RecommendationListData,
  type RecommendationStatus,
  type StatusUpdateData,
} from '../api/recommendations';

const REFRESH_INTERVAL_MS = 30_000;

export const FEEDBACK_STATUS_BY_RATING: Record<
  FeedbackRating,
  RecommendationStatus
> = {
  useful: 'accepted',
  not_useful: 'viewed',
  ignore: 'dismissed',
};

export function useRecommendations(
  status?: RecommendationStatus,
  limit?: number,
) {
  return useQuery<RecommendationListData, Error>({
    queryKey: ['recommendations', 'list', status ?? 'all', limit ?? 'none'],
    queryFn: () => fetchRecommendations(status, limit),
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}

export function useGenerateRecommendations() {
  const queryClient = useQueryClient();
  return useMutation<GenerateRecommendationsData, Error>({
    mutationFn: generateRecommendations,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['recommendations'] });
    },
  });
}

export function useRecommendation(id: string | null) {
  return useQuery<RecommendationData, Error>({
    queryKey: ['recommendations', 'detail', id],
    queryFn: () => fetchRecommendation(id as string),
    enabled: id !== null,
  });
}

export function useUpdateRecommendationStatus() {
  const queryClient = useQueryClient();
  return useMutation<
    StatusUpdateData,
    Error,
    { id: string; status: RecommendationStatus }
  >({
    mutationFn: ({ id, status }) => updateRecommendationStatus(id, status),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['recommendations'] });
    },
  });
}

export function useSubmitFeedback() {
  const queryClient = useQueryClient();
  return useMutation<
    FeedbackResultData,
    Error,
    { id: string; rating: FeedbackRating; comment?: string }
  >({
    mutationFn: async ({ id, rating, comment }) => {
      const feedback = await submitFeedback(id, rating, comment);
      await updateRecommendationStatus(id, FEEDBACK_STATUS_BY_RATING[rating]);
      return feedback;
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['recommendations'] });
      void queryClient.invalidateQueries({ queryKey: ['feedback'] });
    },
  });
}

export function useFeedbackHistory() {
  return useQuery<FeedbackHistoryData, Error>({
    queryKey: ['feedback', 'history'],
    queryFn: fetchFeedbackHistory,
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}
