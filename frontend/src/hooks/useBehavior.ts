import { useQuery } from '@tanstack/react-query';
import {
  fetchBehaviorProfile,
  fetchFrictionPoints,
  fetchWorkflows,
  type BehaviorProfileData,
  type FrictionPointsData,
  type WorkflowsData,
} from '../api/behavior';

const REFRESH_INTERVAL_MS = 30_000;

export function useBehaviorProfile() {
  return useQuery<BehaviorProfileData, Error>({
    queryKey: ['behavior', 'profile'],
    queryFn: fetchBehaviorProfile,
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}

export function useWorkflows() {
  return useQuery<WorkflowsData, Error>({
    queryKey: ['behavior', 'workflows'],
    queryFn: fetchWorkflows,
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}

export function useFrictionPoints() {
  return useQuery<FrictionPointsData, Error>({
    queryKey: ['behavior', 'friction'],
    queryFn: fetchFrictionPoints,
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}
