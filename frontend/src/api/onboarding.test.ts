import { afterEach, describe, expect, it } from 'vitest';
import { api } from './activity';
import { completeOnboarding, fetchOnboardingStatus } from './onboarding';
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

describe('onboarding API client', () => {
  it('GETs the onboarding status', async () => {
    let requestedUrl = '';
    const payload = { onboarding_complete: false, observation_days_remaining: 7 };
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      return jsonResponse(config, payload);
    };
    const data = await fetchOnboardingStatus();
    expect(requestedUrl).toBe('/onboarding/status');
    expect(data).toEqual(payload);
  });

  it('POSTs to complete onboarding', async () => {
    let requestedUrl = '';
    let method = '';
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      method = config.method ?? '';
      return jsonResponse(config, { onboarding_complete: true });
    };
    const data = await completeOnboarding();
    expect(requestedUrl).toBe('/onboarding/complete');
    expect(method).toBe('post');
    expect(data.onboarding_complete).toBe(true);
  });

  it('propagates backend failures', async () => {
    api.defaults.adapter = async () => {
      throw new Error('connection refused');
    };
    await expect(fetchOnboardingStatus()).rejects.toThrow('connection refused');
  });
});
