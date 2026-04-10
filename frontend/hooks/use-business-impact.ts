import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { BusinessImpactResponse, BusinessConfig } from '@/types/api';

export function useBusinessImpact(repoId: string | undefined) {
  return useQuery({
    queryKey: ['business-impact', repoId],
    queryFn: () => apiClient.get<BusinessImpactResponse>(`/api/v1/business-impact/${repoId}`),
    enabled: !!repoId,
    staleTime: 600000, // 10 minutes
  });
}

export function useConfigureBusinessImpact(repoId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (config: BusinessConfig) =>
      apiClient.post(`/api/v1/business-impact/${repoId}/configure`, config),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['business-impact', repoId] });
    },
  });
}
