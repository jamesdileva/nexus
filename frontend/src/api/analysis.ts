import axios from 'axios';
import { API_BASE_URL } from './client';

export type InsightCategory = 'app_idea' | 'automation' | 'workflow_improvement';

export interface InsightData {
  id: string;
  title: string;
  description: string;
  category: InsightCategory;
  evidence_ref: string[];
  created_at: string;
  confidence?: number;
  predictive?: boolean;
}

export interface InsightListData {
  insights: InsightData[];
  total: number;
}

export interface GenerateInsightsData {
  generated: number;
  insights: InsightData[];
}

export interface GraphNodeData {
  id: string;
  type: string;
  label: string;
  weight: number;
}

export interface GraphEdgeData {
  source: string;
  target: string;
  relation: string;
}

export interface KnowledgeGraphData {
  generated_at: string;
  nodes: GraphNodeData[];
  edges: GraphEdgeData[];
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 5000,
});

// Slow-action budgets (ms): rule/template generation is local but can scan
// weeks of events; LLM inference takes minutes on CPU.
export const GENERATE_TIMEOUT_MS = 60_000;
export const INSIGHTS_TIMEOUT_MS = 600_000;

export async function fetchInsights(): Promise<InsightListData> {
  const { data } = await api.get<InsightListData>('/analysis/insights');
  return data;
}

export async function fetchPredictiveInsights(): Promise<InsightListData> {
  const { data } = await api.get<InsightListData>(
    '/analysis/insights/predictive',
  );
  return data;
}

export async function generatePredictions(): Promise<GenerateInsightsData> {
  const { data } = await api.post<GenerateInsightsData>(
    '/analysis/generate-predictions',
    undefined,
    { timeout: GENERATE_TIMEOUT_MS },
  );
  return data;
}

export async function generateInsights(): Promise<GenerateInsightsData> {
  const { data } = await api.post<GenerateInsightsData>(
    '/analysis/generate',
    undefined,
    // Local CPU inference takes minutes (measured 60-160s); the shared
    // 5s default would abort every run client-side while the server works.
    { timeout: INSIGHTS_TIMEOUT_MS },
  );
  return data;
}

export async function fetchKnowledgeGraph(): Promise<KnowledgeGraphData> {
  const { data } = await api.get<KnowledgeGraphData>(
    '/analysis/knowledge-graph',
  );
  return data;
}
