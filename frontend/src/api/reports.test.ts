import { afterEach, describe, expect, it } from 'vitest';
import { api } from './activity';
import { fetchDailyReport, fetchWeeklyReport } from './reports';
import type { AxiosResponse, InternalAxiosRequestConfig } from 'axios';

function jsonResponse(
  config: InternalAxiosRequestConfig,
  data: unknown,
): AxiosResponse {
  return { data, status: 200, statusText: 'OK', headers: {}, config };
}

afterEach(() => {
  delete api.defaults.adapter;
});

describe('reports API client', () => {
  it('GETs the daily report without params by default', async () => {
    let requestedUrl = '';
    let requestedParams: unknown = null;
    const payload = {
      date: '2024-01-15',
      total_duration_ms: 3500,
      top_apps: [],
      session_count: 1,
      peak_hours: [{ hour: 9, duration_ms: 3500 }],
      app_switches: 1,
    };
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      requestedParams = config.params;
      return jsonResponse(config, payload);
    };

    const data = await fetchDailyReport();

    expect(data).toEqual(payload);
    expect(requestedUrl).toBe('/activity/report');
    expect(requestedParams).toBeUndefined();
  });

  it('GETs the daily report with a date query param', async () => {
    let requestedParams: unknown = null;
    api.defaults.adapter = async (config) => {
      requestedParams = config.params;
      return jsonResponse(config, {
        date: '2024-01-15',
        total_duration_ms: 0,
        top_apps: [],
        session_count: 0,
        peak_hours: [],
        app_switches: 0,
      });
    };

    await fetchDailyReport('2024-01-15');

    expect(requestedParams).toEqual({ date: '2024-01-15' });
  });

  it('GETs the weekly report with a start query param', async () => {
    let requestedUrl = '';
    let requestedParams: unknown = null;
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      requestedParams = config.params;
      return jsonResponse(config, {
        start_date: '2024-01-08',
        end_date: '2024-01-14',
        total_duration_ms: 1500,
        top_apps: [],
        session_count: 2,
        peak_hours: [],
        app_switches: 3,
        daily_totals: [],
      });
    };

    const data = await fetchWeeklyReport('2024-01-08');

    expect(data.end_date).toBe('2024-01-14');
    expect(requestedUrl).toBe('/activity/weekly');
    expect(requestedParams).toEqual({ start: '2024-01-08' });
  });

  it('propagates backend failures', async () => {
    api.defaults.adapter = async () => {
      throw new Error('connection refused');
    };
    await expect(fetchDailyReport()).rejects.toThrow('connection refused');
  });
});
