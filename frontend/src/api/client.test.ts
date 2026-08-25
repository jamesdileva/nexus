import { describe, expect, it } from 'vitest';
import { API_BASE_URL } from './client';

describe('API base URL', () => {
  it('defaults to the same-origin path handled by the dev proxy', () => {
    expect(API_BASE_URL).toBe('/api/v1');
  });
});
