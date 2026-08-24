import { createContext, useContext, useMemo, useState, type ReactNode } from 'react';

interface ActivityContextValue {
  days: number;
  setDays: (days: number) => void;
}

const ActivityContext = createContext<ActivityContextValue | undefined>(undefined);

export function ActivityProvider({ children }: { children: ReactNode }) {
  const [days, setDays] = useState(7);
  const value = useMemo(() => ({ days, setDays }), [days]);
  return <ActivityContext.Provider value={value}>{children}</ActivityContext.Provider>;
}

export function useActivityWindow(): ActivityContextValue {
  const ctx = useContext(ActivityContext);
  if (!ctx) {
    throw new Error('useActivityWindow must be used within an ActivityProvider');
  }
  return ctx;
}
