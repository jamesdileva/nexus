import { useQuery } from '@tanstack/react-query';
import {
  fetchDailyReport,
  fetchWeeklyReport,
  type DailyReport,
  type WeeklyReport,
} from '../api/reports';

const REFRESH_INTERVAL_MS = 30_000;

export function useDailyReport(date?: string) {
  return useQuery<DailyReport, Error>({
    queryKey: ['reports', 'daily', date ?? 'today'],
    queryFn: () => fetchDailyReport(date),
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}

export function useWeeklyReport(start?: string) {
  return useQuery<WeeklyReport, Error>({
    queryKey: ['reports', 'weekly', start ?? 'recent'],
    queryFn: () => fetchWeeklyReport(start),
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}
