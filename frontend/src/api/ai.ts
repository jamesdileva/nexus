import axios from 'axios';
import { API_BASE_URL } from './client';

export interface AiStatusData {
  enabled: boolean;
  available: boolean;
  endpoint: string;
  model: string;
  models: string[];
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 5000,
});

export async function fetchAiStatus(): Promise<AiStatusData> {
  const { data } = await api.get<AiStatusData>('/analysis/ai-status');
  return data;
}
