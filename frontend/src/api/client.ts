/**
 * Shared axios base URL for all API clients.
 *
 * Dev/test keep the same-origin path so Vite's proxy forwards to FastAPI.
 * The packaged desktop build has no dev server or proxy, so it must call
 * the local backend directly; .env.production pins that absolute URL.
 */
export const API_BASE_URL: string =
  import.meta.env.VITE_API_BASE_URL ?? '/api/v1';
