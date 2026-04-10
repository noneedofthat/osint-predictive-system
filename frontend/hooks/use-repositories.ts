import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { Repository, RepositoryConnectRequest } from '@/types/api';

export function useRepositories() {
  return useQuery({
    queryKey: ['repositories'],
    queryFn: () => apiClient.get<Repository[]>('/api/v1/repositories'),
    staleTime: 60000, // 1 minute
  });
}

export function useRepository(repoId: string | undefined) {
  return useQuery({
    queryKey: ['repository', repoId],
    queryFn: () => apiClient.get<Repository>(`/api/v1/repositories/${repoId}`),
    enabled: !!repoId,
    staleTime: 60000,
  });
}

export function useConnectRepository() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: RepositoryConnectRequest) =>
      apiClient.post<Repository>('/api/v1/repositories/connect', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['repositories'] });
    },
  });
}

export function useDeleteRepository() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (repoId: string) =>
      apiClient.delete(`/api/v1/repositories/${repoId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['repositories'] });
    },
  });
}
