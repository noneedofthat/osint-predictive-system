import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { HealthScoreResponse, ComponentHealth } from '@/types/api';

export function useHealthScore(repoId: string | undefined) {
  return useQuery({
    queryKey: ['health-score', repoId],
    queryFn: () => apiClient.get<HealthScoreResponse>(`/api/v1/health-scores/${repoId}`),
    enabled: !!repoId,
    staleTime: 300000, // 5 minutes
  });
}

export function useHealthScoreComponents(repoId: string | undefined) {
  return useQuery({
    queryKey: ['health-score-components', repoId],
    queryFn: () => apiClient.get<ComponentHealth[]>(`/api/v1/health-scores/${repoId}/components`),
    enabled: !!repoId,
    staleTime: 300000,
  });
}
