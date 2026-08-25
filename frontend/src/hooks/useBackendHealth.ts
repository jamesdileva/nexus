import { useEffect, useState } from 'react';
import { checkBackendHealth } from '../api/health';

/**
 * How often to re-probe /health while the local backend starts.
 */
const POLL_INTERVAL_MS = 1_000;

/**
 * Total time to wait before giving up and letting the app render with
 * its per-section graceful error states (matches the Tauri shell's
 * 20 s health-wait for the sidecar).
 */
const MAX_WAIT_MS = 20_000;

export interface BackendHealthState {
  /** True once /health has answered successfully. */
  ready: boolean;
  /** True while still polling; false once ready or after giving up. */
  waiting: boolean;
}

/**
 * Polls the backend health endpoint so the UI can hold off mounting
 * data queries until the local service is up (desktop startup race).
 */
export function useBackendHealth(): BackendHealthState {
  const [ready, setReady] = useState(false);
  const [waiting, setWaiting] = useState(true);

  useEffect(() => {
    let cancelled = false;
    let timer: number | undefined;
    const startedAt = Date.now();

    const poll = async (): Promise<void> => {
      const healthy = await checkBackendHealth();
      if (cancelled) {
        return;
      }
      if (healthy) {
        setReady(true);
        setWaiting(false);
        window.clearInterval(timer);
      } else if (Date.now() - startedAt >= MAX_WAIT_MS) {
        setWaiting(false);
        window.clearInterval(timer);
      }
    };

    void poll();
    timer = window.setInterval(() => {
      void poll();
    }, POLL_INTERVAL_MS);

    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  return { ready, waiting };
}
