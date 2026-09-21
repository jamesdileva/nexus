import { useQuery } from '@tanstack/react-query';
import { fetchAiStatus, type AiStatusData } from '../api/ai';

const REFRESH_INTERVAL_MS = 60_000;

export function useAiStatus() {
  return useQuery<AiStatusData, Error>({
    queryKey: ['ai', 'status'],
    queryFn: fetchAiStatus,
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}
