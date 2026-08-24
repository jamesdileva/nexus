import { afterEach, describe, expect, it } from 'vitest';
import {
  api,
  fetchBookmarks,
  fetchSearchCategories,
  fetchTopDomains,
} from './browser';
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

describe('browser API client', () => {
  it('GETs top domains with days and limit params', async () => {
    let requestedUrl = '';
    let requestedParams: unknown;
    const payload = {
      domains: [{ domain: 'github.com', visit_count: 42, avg_duration_ms: 90_000 }],
    };
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      requestedParams = config.params;
      return jsonResponse(config, payload);
    };
    const data = await fetchTopDomains(14, 5);
    expect(requestedUrl).toBe('/browser/domains/top');
    expect(requestedParams).toEqual({ days: 14, limit: 5 });
    expect(data).toEqual(payload);
  });

  it('GETs bookmarks and search categories from their endpoints', async () => {
    const urls: string[] = [];
    api.defaults.adapter = async (config) => {
      urls.push(config.url ?? '');
      return jsonResponse(config, { bookmarks: [], categories: [] });
    };
    await fetchBookmarks();
    await fetchSearchCategories(30);
    expect(urls).toEqual(['/browser/bookmarks', '/browser/search-queries']);
  });

  it('propagates backend failures', async () => {
    api.defaults.adapter = async () => {
      throw new Error('connection refused');
    };
    await expect(fetchTopDomains()).rejects.toThrow('connection refused');
  });
});
