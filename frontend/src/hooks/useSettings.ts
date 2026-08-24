import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  fetchSettings,
  updateSettings,
  type AppSettings,
  type SettingsUpdate,
} from '../api/settings';

const REFRESH_INTERVAL_MS = 60_000;

export function useSettings() {
  return useQuery<AppSettings, Error>({
    queryKey: ['settings'],
    queryFn: fetchSettings,
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}

export function useUpdateSettings() {
  const queryClient = useQueryClient();
  return useMutation<AppSettings, Error, SettingsUpdate>({
    mutationFn: updateSettings,
    onSuccess: (data) => {
      queryClient.setQueryData(['settings'], data);
    },
  });
}
