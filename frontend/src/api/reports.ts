import { api, type AppUsage, type DailyTotal } from './activity';

export interface ReportPeakHour {
  hour: number;
  duration_ms: number;
}

export interface BrowserReportDomain {
  domain: string;
  visits: number;
  duration_ms: number;
}

export interface BrowserSearchCategory {
  category: string;
  count: number;
}

export interface BrowserTrendTotal {
  date: string;
  duration_ms: number;
}

export interface BrowserReportSection {
  total_browsing_ms: number;
  visit_count: number;
  bookmark_count: number;
  top_domains: BrowserReportDomain[];
  search_categories: BrowserSearchCategory[];
}

export interface BrowserWeeklySection extends BrowserReportSection {
  daily_totals: BrowserTrendTotal[];
}

export interface DailyReport {
  date: string;
  total_duration_ms: number;
  top_apps: AppUsage[];
  session_count: number;
  peak_hours: ReportPeakHour[];
  app_switches: number;
  browser?: BrowserReportSection | null;
}

export interface WeeklyReport {
  start_date: string;
  end_date: string;
  total_duration_ms: number;
  top_apps: AppUsage[];
  session_count: number;
  peak_hours: ReportPeakHour[];
  app_switches: number;
  daily_totals: DailyTotal[];
  browser?: BrowserWeeklySection | null;
}

export async function fetchDailyReport(date?: string): Promise<DailyReport> {
  const { data } = await api.get<DailyReport>('/activity/report', {
    params: date ? { date } : undefined,
  });
  return data;
}

export async function fetchWeeklyReport(start?: string): Promise<WeeklyReport> {
  const { data } = await api.get<WeeklyReport>('/activity/weekly', {
    params: start ? { start } : undefined,
  });
  return data;
}
