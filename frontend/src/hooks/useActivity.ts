import { useQuery } from '@tanstack/react-query';
import {
  fetchAppBreakdown,
  fetchHistory,
  fetchTodaySummary,
  type AppBreakdownData,
  type HistoryData,
  type TodaySummary,
} from '../api/activity';

const REFRESH_INTERVAL_MS = 30_000;

export function useTodaySummary() {
  return useQuery<TodaySummary, Error>({
    queryKey: ['activity', 'today'],
    queryFn: fetchTodaySummary,
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}

export function useHistory(days: number) {
  return useQuery<HistoryData, Error>({
    queryKey: ['activity', 'history', days],
    queryFn: () => fetchHistory(days),
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}

export function useAppBreakdown(days: number) {
  return useQuery<AppBreakdownData, Error>({
    queryKey: ['activity', 'app-breakdown', days],
    queryFn: () => fetchAppBreakdown(days),
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}
