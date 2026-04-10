import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { Report, ReportGenerateRequest } from '@/types/api';

export function useReports(repoId: string | undefined) {
  return useQuery({
    queryKey: ['reports', repoId],
    queryFn: () => apiClient.get<Report[]>(`/api/v1/reports/${repoId}`),
    enabled: !!repoId,
    staleTime: 60000,
  });
}

export function useGenerateReport(repoId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: ReportGenerateRequest) =>
      apiClient.post<Report>(`/api/v1/reports/${repoId}/generate`, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['reports', repoId] });
    },
  });
}

export function useDownloadReport(reportId: string) {
  return useQuery({
    queryKey: ['report-download', reportId],
    queryFn: async () => {
      const blob = await apiClient.get<Blob>(`/api/v1/reports/${reportId}/download`);
      return blob;
    },
    enabled: false, // Manual trigger
  });
}
