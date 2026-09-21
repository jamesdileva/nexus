import { afterEach, describe, expect, it } from 'vitest';
import { api } from './activity';
import { api as analysisApi } from './analysis';
import {
  generateInsights,
  generatePredictions,
  GENERATE_TIMEOUT_MS,
  INSIGHTS_TIMEOUT_MS,
} from './analysis';
import type { AxiosResponse, InternalAxiosRequestConfig } from 'axios';

function jsonResponse(
  config: InternalAxiosRequestConfig,
  data: unknown,
): AxiosResponse {
  return { data, status: 200, statusText: 'OK', headers: {}, config };
}

afterEach(() => {
  delete analysisApi.defaults.adapter;
  delete api.defaults.adapter;
});

describe('slow-action timeouts', () => {
  it('gives LLM insight generation a multi-minute budget', async () => {
    let timeout: unknown;
    analysisApi.defaults.adapter = async (config) => {
      timeout = config.timeout;
      return jsonResponse(config, { generated: 0, insights: [] });
    };
    await generateInsights();
    expect(timeout).toBe(INSIGHTS_TIMEOUT_MS);
    expect(INSIGHTS_TIMEOUT_MS).toBeGreaterThanOrEqual(600_000);
  });

  it('gives prediction generation a one-minute budget', async () => {
    let timeout: unknown;
    analysisApi.defaults.adapter = async (config) => {
      timeout = config.timeout;
      return jsonResponse(config, { generated: 0, insights: [] });
    };
    await generatePredictions();
    expect(timeout).toBe(GENERATE_TIMEOUT_MS);
  });
});
