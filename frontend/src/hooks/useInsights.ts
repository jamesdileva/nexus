import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  fetchInsights,
  fetchKnowledgeGraph,
  fetchPredictiveInsights,
  generateInsights,
  generatePredictions,
  type GenerateInsightsData,
  type InsightListData,
  type KnowledgeGraphData,
} from '../api/analysis';

export function useInsights() {
  return useQuery<InsightListData, Error>({
    queryKey: ['insights', 'all'],
    queryFn: fetchInsights,
  });
}

export function usePredictiveInsights() {
  return useQuery<InsightListData, Error>({
    queryKey: ['insights', 'predictive'],
    queryFn: fetchPredictiveInsights,
  });
}

export function useGeneratePredictions() {
  const queryClient = useQueryClient();
  return useMutation<GenerateInsightsData, Error>({
    mutationFn: generatePredictions,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['insights'] });
    },
  });
}

export function useGenerateInsights() {
  const queryClient = useQueryClient();
  return useMutation<GenerateInsightsData, Error>({
    mutationFn: generateInsights,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['insights'] });
    },
  });
}

export function useKnowledgeGraph() {
  return useQuery<KnowledgeGraphData, Error>({
    queryKey: ['knowledge-graph'],
    queryFn: fetchKnowledgeGraph,
  });
}
