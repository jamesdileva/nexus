import axios from 'axios';

export type InsightCategory = 'app_idea' | 'automation' | 'workflow_improvement';

export interface InsightData {
  id: string;
  title: string;
  description: string;
  category: InsightCategory;
  evidence_ref: string[];
  created_at: string;
}

export interface InsightListData {
  insights: InsightData[];
  total: number;
}

export const api = axios.create({
  baseURL: '/api/v1',
  timeout: 5000,
});

export async function fetchInsights(): Promise<InsightListData> {
  const { data } = await api.get<InsightListData>('/analysis/insights');
  return data;
}
