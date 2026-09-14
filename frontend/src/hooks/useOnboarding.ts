import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  completeOnboarding,
  fetchOnboardingStatus,
  restartOnboarding,
  type OnboardingStatus,
} from '../api/onboarding';

export function useOnboardingStatus() {
  return useQuery<OnboardingStatus, Error>({
    queryKey: ['onboarding', 'status'],
    queryFn: fetchOnboardingStatus,
    refetchInterval: 60_000,
    refetchOnWindowFocus: true,
  });
}

export function useCompleteOnboarding() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: completeOnboarding,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['onboarding'] });
    },
  });
}

export function useRestartObservation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: restartOnboarding,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['onboarding'] });
    },
  });
}
