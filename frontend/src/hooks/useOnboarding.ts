import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  completeOnboarding,
  fetchOnboardingStatus,
  type OnboardingStatus,
} from '../api/onboarding';

export function useOnboardingStatus() {
  return useQuery<OnboardingStatus, Error>({
    queryKey: ['onboarding', 'status'],
    queryFn: fetchOnboardingStatus,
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
