import axios from 'axios';

export type Severity = 'low' | 'medium' | 'high';

export interface FrictionSignal {
  type: string;
  severity: Severity;
  count: number;
  context: string;
  threshold: number;
}

export interface BehaviorProfileData {
  interests: string[];
  workflows: unknown[];
  pain_points: FrictionSignal[];
  friction_score: number;
  generated_at: string | null;
}

export interface WorkflowsData {
  workflows: unknown[];
}

export interface FrictionPointsData {
  friction_points: FrictionSignal[];
}

export const api = axios.create({
  baseURL: '/api/v1',
  timeout: 5000,
});

export async function fetchBehaviorProfile(): Promise<BehaviorProfileData> {
  const { data } = await api.get<BehaviorProfileData>('/profile');
  return data;
}

export async function fetchWorkflows(): Promise<WorkflowsData> {
  const { data } = await api.get<WorkflowsData>('/profile/workflows');
  return data;
}

export async function fetchFrictionPoints(): Promise<FrictionPointsData> {
  const { data } = await api.get<FrictionPointsData>('/profile/friction');
  return data;
}
