import axios from 'axios';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { BACKEND_ORIGIN, checkBackendHealth } from './health';

vi.mock('axios', () => ({
  default: { get: vi.fn() },
}));

const mockGet = vi.mocked(axios.get);

afterEach(() => {
  mockGet.mockReset();
});

describe('checkBackendHealth', () => {
  it('resolves true and probes /health at the backend origin', async () => {
    mockGet.mockResolvedValueOnce({ data: { status: 'healthy' } });
    await expect(checkBackendHealth()).resolves.toBe(true);
    expect(mockGet).toHaveBeenCalledWith(`${BACKEND_ORIGIN}/health`, {
      timeout: 2000,
    });
  });

  it('strips the versioned API prefix when deriving the origin', () => {
    expect(BACKEND_ORIGIN.endsWith('/api/v1')).toBe(false);
  });

  it('resolves false on network errors instead of throwing', async () => {
    mockGet.mockRejectedValueOnce(new Error('ECONNREFUSED'));
    await expect(checkBackendHealth()).resolves.toBe(false);
  });
});
