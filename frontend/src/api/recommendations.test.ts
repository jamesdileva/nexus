import { afterEach, describe, expect, it } from 'vitest';
import type { AxiosResponse, InternalAxiosRequestConfig } from 'axios';
import {
  api,
  fetchRecommendation,
  fetchRecommendations,
  RECOMMENDATION_STATUS_OPTIONS,
  FEEDBACK_RATING_OPTIONS,
  submitFeedback,
  updateRecommendationStatus,
} from './recommendations';

function jsonResponse(
  config: InternalAxiosRequestConfig,
  data: unknown,
): AxiosResponse {
  return { data, status: 200, statusText: 'OK', headers: {}, config };
}

const list = { recommendations: [], total_new: 0 };

afterEach(() => {
  delete api.defaults.adapter;
});

describe('recommendations API client', () => {
  it('GETs the unfiltered list from /api/v1/recommendations', async () => {
    let requestedUrl = '';
    let params: unknown;
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      params = config.params;
      return jsonResponse(config, list);
    };
    const data = await fetchRecommendations();
    expect(requestedUrl).toBe('/recommendations');
    expect(params).toBeUndefined();
    expect(data).toEqual(list);
  });

  it('passes a status filter as a query parameter', async () => {
    let params: unknown;
    api.defaults.adapter = async (config) => {
      params = config.params;
      return jsonResponse(config, list);
    };
    await fetchRecommendations('dismissed');
    expect(params).toEqual({ status: 'dismissed' });
  });

  it('passes status and limit filters together', async () => {
    let params: unknown;
    api.defaults.adapter = async (config) => {
      params = config.params;
      return jsonResponse(config, list);
    };
    await fetchRecommendations('new', 3);
    expect(params).toEqual({ status: 'new', limit: 3 });
  });

  it('passes a limit without a status filter', async () => {
    let params: unknown;
    api.defaults.adapter = async (config) => {
      params = config.params;
      return jsonResponse(config, list);
    };
    await fetchRecommendations(undefined, 5);
    expect(params).toEqual({ limit: 5 });
  });

  it('GETs one recommendation by id', async () => {
    let requestedUrl = '';
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      return jsonResponse(config, { id: 'rec-1' });
    };
    const data = await fetchRecommendation('rec-1');
    expect(requestedUrl).toBe('/recommendations/rec-1');
    expect((data as { id: string }).id).toBe('rec-1');
  });

  it('PUTs status transitions', async () => {
    let requestedUrl = '';
    let body: unknown;
    api.defaults.adapter = async (config) => {
      requestedUrl = config.url ?? '';
      body = JSON.parse(config.data as string);
      return jsonResponse(config, { id: 'rec-1', status: 'accepted' });
    };
    const data = await updateRecommendationStatus('rec-1', 'accepted');
    expect(requestedUrl).toBe('/recommendations/rec-1/status');
    expect(body).toEqual({ status: 'accepted' });
    expect(data.status).toBe('accepted');
  });

  it('POSTs feedback without an empty comment', async () => {
    let body: unknown;
    api.defaults.adapter = async (config) => {
      body = JSON.parse(config.data as string);
      return jsonResponse(config, {
        id: 'fb-1',
        recommendation_id: 'rec-1',
        rating: 'useful',
      });
    };
    await submitFeedback('rec-1', 'useful');
    expect(body).toEqual({ recommendation_id: 'rec-1', rating: 'useful' });
  });

  it('includes a comment when provided', async () => {
    let body: unknown;
    api.defaults.adapter = async (config) => {
      body = JSON.parse(config.data as string);
      return jsonResponse(config, {
        id: 'fb-2',
        recommendation_id: 'rec-2',
        rating: 'ignore',
      });
    };
    await submitFeedback('rec-2', 'ignore', 'not relevant');
    expect(body).toEqual({
      recommendation_id: 'rec-2',
      rating: 'ignore',
      comment: 'not relevant',
    });
  });

  it('propagates backend failures', async () => {
    api.defaults.adapter = async () => {
      throw new Error('boom');
    };
    await expect(fetchRecommendations()).rejects.toThrow('boom');
  });

  it('exposes the option lists in canonical order', () => {
    expect(RECOMMENDATION_STATUS_OPTIONS).toEqual([
      'new',
      'viewed',
      'accepted',
      'dismissed',
    ]);
    expect(FEEDBACK_RATING_OPTIONS).toEqual(['useful', 'not_useful', 'ignore']);
  });
});
