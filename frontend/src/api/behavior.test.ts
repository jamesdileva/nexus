import { afterEach, describe, expect, it } from 'vitest';
import {
  api,
  fetchBehaviorProfile,
  fetchFrictionPoints,
  fetchWorkflows,
} from './behavior';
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

describe('behavior API client', () => {
  it('GETs the profile from /api/v1/profile', async () => {
    let requestedUrl = '';
    const payload = {
      interests: ['Development', 'Finance'],
      workflows: [],
      pain_points: [],
      friction_score: 0.15,
      generated_at: null,
    };
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      return jsonResponse(config, payload);
    };
    const data = await fetchBehaviorProfile();
    expect(requestedUrl).toBe('/profile');
    expect(data).toEqual(payload);
  });

  it('GETs workflows and friction points from their endpoints', async () => {
    const urls: string[] = [];
    api.defaults.adapter = async (config) => {
      urls.push(config.url ?? '');
      return jsonResponse(config, { workflows: [], friction_points: [] });
    };
    await fetchWorkflows();
    await fetchFrictionPoints();
    expect(urls).toEqual(['/profile/workflows', '/profile/friction']);
  });

  it('propagates backend failures', async () => {
    api.defaults.adapter = async () => {
      throw new Error('connection refused');
    };
    await expect(fetchFrictionPoints()).rejects.toThrow('connection refused');
  });
});
