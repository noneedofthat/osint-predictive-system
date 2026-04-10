import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { RiskPredictionResponse, RiskComponent } from '@/types/api';

export function useRiskPredictions(repoId: string | undefined) {
  return useQuery({
    queryKey: ['risk-predictions', repoId],
    queryFn: () => apiClient.get<RiskPredictionResponse>(`/api/v1/predictions/${repoId}`),
    enabled: !!repoId,
    staleTime: 600000, // 10 minutes
  });
}

export function useTopRisks(repoId: string | undefined) {
  return useQuery({
    queryKey: ['top-risks', repoId],
    queryFn: () => apiClient.get<RiskComponent[]>(`/api/v1/predictions/${repoId}/top-risks`),
    enabled: !!repoId,
    staleTime: 600000,
  });
}
