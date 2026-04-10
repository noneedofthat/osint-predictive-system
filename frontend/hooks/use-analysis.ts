import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { AnalysisTriggerRequest, AnalysisStatusResponse } from '@/types/api';

export function useTriggerAnalysis() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: AnalysisTriggerRequest) =>
      apiClient.post<{ job_id: string }>('/api/v1/analysis/trigger', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['repositories'] });
    },
  });
}

export function useAnalysisStatus(jobId: string | undefined) {
  return useQuery({
    queryKey: ['analysis-status', jobId],
    queryFn: () => apiClient.get<AnalysisStatusResponse>(`/api/v1/analysis/status/${jobId}`),
    enabled: !!jobId,
    refetchInterval: (query) => {
      const data = query.state.data;
      // Poll every 2 seconds if running, stop if completed/failed
      if (data?.status === 'running' || data?.status === 'queued') {
        return 2000;
      }
      return false;
    },
  });
}
