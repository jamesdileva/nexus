import axios from 'axios';
import { API_BASE_URL } from './client';

/**
 * Root URL of the local backend, derived from the pinned API base.
 *
 * `API_BASE_URL` ends with the versioned prefix `/api/v1`; the health
 * endpoint lives at the server root, so the prefix is stripped here.
 * Falls back to a relative URL in dev/test where Vite proxies to FastAPI.
 */
export const BACKEND_ORIGIN: string = API_BASE_URL.replace(/\/api\/v1\/?$/, '');

/**
 * Probe the backend health endpoint.
 * Resolves true only when the service answers; any network error is false.
 */
export async function checkBackendHealth(): Promise<boolean> {
  try {
    await axios.get(`${BACKEND_ORIGIN}/health`, { timeout: 2000 });
    return true;
  } catch {
    return false;
  }
}
