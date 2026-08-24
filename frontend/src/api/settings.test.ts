import { afterEach, describe, expect, it } from 'vitest';
import { api } from './activity';
import {
  fetchSettings,
  OBSERVATION_PERIOD_OPTIONS,
  PERMISSION_OPTIONS,
  permissionLabel,
  updateSettings,
} from './settings';
import type { AxiosResponse, InternalAxiosRequestConfig } from 'axios';

function jsonResponse(
  config: InternalAxiosRequestConfig,
  data: unknown,
): AxiosResponse {
  return { data, status: 200, statusText: 'OK', headers: {}, config };
}

const settings = {
  permissions: { applications: true },
  observation_days: 14,
  ai_enabled: true,
};

afterEach(() => {
  delete api.defaults.adapter;
});

describe('settings API client', () => {
  it('GETs settings from /api/v1/settings', async () => {
    let requestedUrl = '';
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      return jsonResponse(config, settings);
    };
    const data = await fetchSettings();
    expect(requestedUrl).toBe('/settings');
    expect(data).toEqual(settings);
  });

  it('PUTs partial updates to /api/v1/settings', async () => {
    let requestedUrl = '';
    let body: unknown;
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      body = JSON.parse(config.data as string);
      return jsonResponse(config, { ...settings, ai_enabled: false });
    };
    const data = await updateSettings({ ai_enabled: false });
    expect(requestedUrl).toBe('/settings');
    expect(body).toEqual({ ai_enabled: false });
    expect(data.ai_enabled).toBe(false);
  });

  it('propagates backend failures', async () => {
    api.defaults.adapter = async () => {
      throw new Error('boom');
    };
    await expect(updateSettings({})).rejects.toThrow('boom');
  });
});

describe('permission helpers', () => {
  it('exposes the sprint permission and period options', () => {
    expect(PERMISSION_OPTIONS).toEqual(['applications', 'browser', 'files']);
    expect(OBSERVATION_PERIOD_OPTIONS).toEqual([7, 14, 30]);
  });

  it('labels permissions for display', () => {
    expect(permissionLabel('applications')).toBe('Applications');
    expect(permissionLabel('files')).toBe('Files');
  });
});
