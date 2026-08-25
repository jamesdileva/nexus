import axios from 'axios';
import { API_BASE_URL } from './client';

export type Severity = 'low' | 'medium' | 'high';

export interface FrictionSignal {
  type: string;
  severity: Severity;
  count: number;
  context: string;
  threshold: number;
  recommendation_hint?: string;
}

export interface Workflow {
  id: string;
  name: string;
  sequence: string[];
  frequency: number;
  consistency: number;
  confidence: number;
  first_seen: string;
  last_seen: string;
  avg_duration_ms?: number | null;
  description?: string | null;
}

export interface BehaviorProfileData {
  interests: string[];
  interest_confidence?: Record<string, number>;
  workflows: unknown[];
  pain_points: FrictionSignal[];
  friction_score: number;
  generated_at: string | null;
}

export interface WorkflowsData {
  workflows: Workflow[];
}

export interface FrictionPointsData {
  friction_points: FrictionSignal[];
}

export const api = axios.create({
  baseURL: API_BASE_URL,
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
