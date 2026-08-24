import { createContext, useContext, useMemo, useState, type ReactNode } from 'react';
import type { TopDomainsData } from '../api/browser';

interface BrowserContextValue {
  domains: TopDomainsData | null;
  setDomains: (domains: TopDomainsData) => void;
}

const BrowserContext = createContext<BrowserContextValue | undefined>(undefined);

export function BrowserProvider({ children }: { children: ReactNode }) {
  const [domains, setDomains] = useState<TopDomainsData | null>(null);
  const value = useMemo(() => ({ domains, setDomains }), [domains]);
  return (
    <BrowserContext.Provider value={value}>{children}</BrowserContext.Provider>
  );
}

export function useBrowserContext(): BrowserContextValue {
  const ctx = useContext(BrowserContext);
  if (!ctx) {
    throw new Error('useBrowserContext must be used within a BrowserProvider');
  }
  return ctx;
}
