import {
  createContext,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

interface RecommendationContextValue {
  selectedId: string | null;
  select: (id: string | null) => void;
}

const RecommendationContext = createContext<
  RecommendationContextValue | undefined
>(undefined);

export function RecommendationProvider({ children }: { children: ReactNode }) {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const value = useMemo(
    () => ({ selectedId, select: setSelectedId }),
    [selectedId],
  );
  return (
    <RecommendationContext.Provider value={value}>
      {children}
    </RecommendationContext.Provider>
  );
}

export function useRecommendationContext(): RecommendationContextValue {
  const ctx = useContext(RecommendationContext);
  if (!ctx) {
    throw new Error(
      'useRecommendationContext must be used within a RecommendationProvider',
    );
  }
  return ctx;
}
