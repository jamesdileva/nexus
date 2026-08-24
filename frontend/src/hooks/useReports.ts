import { useQuery } from '@tanstack/react-query';
import {
  fetchDailyReport,
  type DailyReport,
} from '../api/reports';

const REFRESH_INTERVAL_MS = 30_000;

export function useDailyReport(date?: string) {
  return useQuery<DailyReport, Error>({
    queryKey: ['reports', 'daily', date ?? 'today'],
    queryFn: () => fetchDailyReport(date),
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}
