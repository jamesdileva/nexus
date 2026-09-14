import { api } from './activity';

export interface OnboardingStatus {
  onboarding_complete: boolean;
  observation_days_remaining: number;
  observation_start?: string | null;
  observation_days?: number;
  observation_elapsed_days?: number;
  observation_complete?: boolean;
  event_count?: number;
  distinct_active_days?: number;
}

export async function fetchOnboardingStatus(): Promise<OnboardingStatus> {
  const { data } = await api.get<OnboardingStatus>('/onboarding/status');
  return data;
}

export interface CompleteResult {
  onboarding_complete: boolean;
}

export async function completeOnboarding(): Promise<CompleteResult> {
  const { data } = await api.post<CompleteResult>('/onboarding/complete');
  return data;
}

export async function restartOnboarding(): Promise<CompleteResult> {
  const { data } = await api.post<CompleteResult>('/onboarding/restart');
  return data;
}
