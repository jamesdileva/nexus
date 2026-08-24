import { createContext, useContext, useMemo, useState, type ReactNode } from 'react';
import type { BehaviorProfileData } from '../api/behavior';

interface BehaviorContextValue {
  profile: BehaviorProfileData | null;
  setProfile: (profile: BehaviorProfileData) => void;
}

const BehaviorContext = createContext<BehaviorContextValue | undefined>(undefined);

export function BehaviorProvider({ children }: { children: ReactNode }) {
  const [profile, setProfile] = useState<BehaviorProfileData | null>(null);
  const value = useMemo(() => ({ profile, setProfile }), [profile]);
  return (
    <BehaviorContext.Provider value={value}>{children}</BehaviorContext.Provider>
  );
}

export function useBehaviorContext(): BehaviorContextValue {
  const ctx = useContext(BehaviorContext);
  if (!ctx) {
    throw new Error('useBehaviorContext must be used within a BehaviorProvider');
  }
  return ctx;
}
