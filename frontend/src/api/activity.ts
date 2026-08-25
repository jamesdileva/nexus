import axios from 'axios';
import { API_BASE_URL } from './client';

export interface AppUsage {
  app: string;
  duration_ms: number;
}

export interface TodaySummary {
  total_duration_ms: number;
  top_apps: AppUsage[];
}

export interface DailyTotal {
  date: string;
  duration_ms: number;
}

export interface HistoryData {
  daily_totals: DailyTotal[];
  hourly_pattern: number[];
}

export interface AppBreakdownEntry {
  application: string;
  category: string | null;
  total_ms: number;
  percentage: number;
}

export interface AppBreakdownData {
  breakdown: AppBreakdownEntry[];
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 5000,
});

export function formatDurationMs(ms: number): string {
  const totalMinutes = Math.floor(ms / 60000);
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  if (hours === 0 && minutes === 0) {
    return '<1m';
  }
  if (hours === 0) {
    return `${minutes}m`;
  }
  if (minutes === 0) {
    return `${hours}h`;
  }
  return `${hours}h ${minutes}m`;
}

export async function fetchTodaySummary(): Promise<TodaySummary> {
  const { data } = await api.get<TodaySummary>('/activity/today');
  return data;
}

export async function fetchHistory(days = 7): Promise<HistoryData> {
  const { data } = await api.get<HistoryData>('/activity/history', {
    params: { days },
  });
  return data;
}

export async function fetchAppBreakdown(days = 7): Promise<AppBreakdownData> {
  const { data } = await api.get<AppBreakdownData>('/activity/app-breakdown', {
    params: { days },
  });
  return data;
}
