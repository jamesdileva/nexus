import axios from 'axios';
import { API_BASE_URL } from './client';

export type RecommendationStatus = 'new' | 'viewed' | 'accepted' | 'dismissed';
export type FeedbackRating = 'useful' | 'not_useful' | 'ignore';

export const RECOMMENDATION_STATUS_OPTIONS: RecommendationStatus[] = [
  'new',
  'viewed',
  'accepted',
  'dismissed',
];

export const FEEDBACK_RATING_OPTIONS: FeedbackRating[] = [
  'useful',
  'not_useful',
  'ignore',
];

export interface RecommendationData {
  id: string;
  title: string;
  description: string;
  category: string;
  evidence: unknown[];
  confidence: number;
  potential_benefit: string;
  status: RecommendationStatus;
  dismissed_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface RecommendationListData {
  recommendations: RecommendationData[];
  total_new: number;
}

export interface StatusUpdateData {
  id: string;
  status: RecommendationStatus;
}

export interface FeedbackResultData {
  id: string;
  recommendation_id: string;
  rating: FeedbackRating;
}

export interface FeedbackEntryData {
  id: string;
  recommendation_id: string;
  recommendation_title: string;
  category: string;
  rating: FeedbackRating;
  comment: string | null;
  created_at: string;
}

export interface FeedbackHistoryData {
  entries: FeedbackEntryData[];
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 5000,
});

function statusParams(status?: RecommendationStatus, limit?: number) {
  const params: Record<string, unknown> = {};
  if (status) {
    params.status = status;
  }
  if (limit !== undefined) {
    params.limit = limit;
  }
  return Object.keys(params).length > 0 ? { params } : undefined;
}

export async function fetchRecommendations(
  status?: RecommendationStatus,
  limit?: number,
): Promise<RecommendationListData> {
  const { data } = await api.get<RecommendationListData>(
    '/recommendations',
    statusParams(status, limit),
  );
  return data;
}

export interface GenerateRecommendationsData {
  generated: number;
  recommendations: RecommendationData[];
}

export async function generateRecommendations(): Promise<GenerateRecommendationsData> {
  const { data } = await api.post<GenerateRecommendationsData>(
    '/recommendations/generate',
    undefined,
    { timeout: 60_000 },
  );
  return data;
}

export async function fetchRecommendation(
  id: string,
): Promise<RecommendationData> {
  const { data } = await api.get<RecommendationData>(`/recommendations/${id}`);
  return data;
}

export async function updateRecommendationStatus(
  id: string,
  status: RecommendationStatus,
): Promise<StatusUpdateData> {
  const { data } = await api.put<StatusUpdateData>(
    `/recommendations/${id}/status`,
    { status },
  );
  return data;
}

export async function submitFeedback(
  recommendationId: string,
  rating: FeedbackRating,
  comment?: string,
): Promise<FeedbackResultData> {
  const { data } = await api.post<FeedbackResultData>('/feedback/', {
    recommendation_id: recommendationId,
    rating,
    comment: comment ? comment : undefined,
  });
  return data;
}

export async function fetchFeedbackHistory(): Promise<FeedbackHistoryData> {
  const { data } = await api.get<FeedbackHistoryData>('/feedback/history');
  return data;
}
