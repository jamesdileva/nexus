import { afterEach, describe, expect, it } from 'vitest';
import { api } from './activity';
import { deleteAllData, exportAllData } from './export';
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

describe('export API client', () => {
  it('POSTs to export and returns the full dataset', async () => {
    let requestedUrl = '';
    let method = '';
    const payload = { users: [{ id: 'u1' }], activity_events: [] };
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      method = config.method ?? '';
      return jsonResponse(config, payload);
    };
    const data = await exportAllData();
    expect(requestedUrl).toBe('/export');
    expect(method).toBe('post');
    expect(data).toEqual(payload);
  });

  it('DELETEs all data and returns the deletion report', async () => {
    let requestedUrl = '';
    let method = '';
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      method = config.method ?? '';
      return jsonResponse(config, {
        status: 'deleted',
        counts: { activity_events: 3 },
      });
    };
    const data = await deleteAllData();
    expect(requestedUrl).toBe('/data');
    expect(method).toBe('delete');
    expect(data.status).toBe('deleted');
  });

  it('propagates backend failures', async () => {
    api.defaults.adapter = async () => {
      throw new Error('connection refused');
    };
    await expect(exportAllData()).rejects.toThrow('connection refused');
  });
});
