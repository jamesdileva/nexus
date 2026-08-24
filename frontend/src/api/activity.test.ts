import { afterEach, describe, expect, it } from 'vitest';
import { api, fetchAppBreakdown, fetchTodaySummary, formatDurationMs } from './activity';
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

describe('formatDurationMs', () => {
  it.each([
    [0, '<1m'],
    [59_999, '<1m'],
    [60_000, '1m'],
    [3_600_000, '1h'],
    [3_900_000, '1h 5m'],
    [7_440_000, '2h 4m'],
  ])('formats %i ms as %s', (ms, expected) => {
    expect(formatDurationMs(ms)).toBe(expected);
  });
});

describe('activity API client', () => {
  it('GETs the today summary from /api/v1/activity/today', async () => {
    const payload = { total_duration_ms: 61_000, top_apps: [] };
    api.defaults.adapter = async (config) => jsonResponse(config, payload);
    const data = await fetchTodaySummary();
    expect(data).toEqual(payload);
  });

  it('GETs the app breakdown with a days query param', async () => {
    let requestedUrl = '';
    let requestedParams: unknown = null;
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      requestedParams = config.params;
      return jsonResponse(config, {
        breakdown: [
          {
            application: 'Code.exe',
            category: 'Development',
            total_ms: 1000,
            percentage: 100,
          },
        ],
      });
    };
    const data = await fetchAppBreakdown(30);
    expect(data.breakdown[0].application).toBe('Code.exe');
    expect(requestedUrl).toBe('/activity/app-breakdown');
    expect(requestedParams).toEqual({ days: 30 });
  });

  it('propagates backend failures', async () => {
    api.defaults.adapter = async () => {
      throw new Error('connection refused');
    };
    await expect(fetchAppBreakdown(7)).rejects.toThrow('connection refused');
  });
});
