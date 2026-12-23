import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api, qs } from './client';
import type {
  FileInfo,
  MaterialDetail,
  MaterialPatch,
  MoveDirection,
  SearchResults,
  TopicDetail,
  TopicTree,
} from './types';

export const THEORY_QUERY_KEY = 'theory';

export const MIN_SEARCH_LENGTH = 2;

export const useTheoryTree = () =>
  useQuery({ queryKey: [THEORY_QUERY_KEY, 'tree'], queryFn: () => api.get<TopicTree>('/theory/tree').then((r) => r.topics) });

export const useTopic = (topicId: number | null) =>
  useQuery({
    queryKey: [THEORY_QUERY_KEY, 'topic', topicId],
    queryFn: () => api.get<TopicDetail>(`/theory/topics/${topicId}`),
    enabled: topicId !== null,
    retry: false,
  });

export const useMaterial = (materialId: number) =>
  useQuery({
    queryKey: [THEORY_QUERY_KEY, 'material', materialId],
    queryFn: () => api.get<MaterialDetail>(`/theory/materials/${materialId}`),
    enabled: Number.isFinite(materialId),
    retry: false,
  });

export const useTheorySearch = (query: string) =>
  useQuery({
    queryKey: [THEORY_QUERY_KEY, 'search', query.trim()],
    queryFn: () => api.get<SearchResults>(`/theory/search${qs({ q: query.trim() })}`),
    enabled: query.trim().length >= MIN_SEARCH_LENGTH,
  });

function useTheoryMutation<TVars, TResult>(fn: (vars: TVars) => Promise<TResult>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => client.invalidateQueries({ queryKey: [THEORY_QUERY_KEY] }),
  });
}

export const useCreateTopic = () =>
  useTheoryMutation((vars: { parent_id: number | null; title: string }) => api.post<TopicDetail>('/theory/topics', vars));

export const useRenameTopic = () =>
  useTheoryMutation(({ id, title }: { id: number; title: string }) => api.patch<TopicDetail>(`/theory/topics/${id}`, { title }));

export const useDeleteTopic = () => useTheoryMutation((id: number) => api.del<null>(`/theory/topics/${id}`));

export const useMoveTopic = () =>
  useTheoryMutation(({ id, direction }: { id: number; direction: MoveDirection }) =>
    api.post<null>(`/theory/topics/${id}/move`, { direction }),
  );

export const useCreateMaterial = () =>
  useTheoryMutation((vars: { topic_id: number; title: string }) => api.post<MaterialDetail>('/theory/materials', vars));

export const useUpdateMaterial = () =>
  useTheoryMutation(({ id, data }: { id: number; data: MaterialPatch }) =>
    api.patch<MaterialDetail>(`/theory/materials/${id}`, data),
  );

export const useDeleteMaterial = () => useTheoryMutation((id: number) => api.del<null>(`/theory/materials/${id}`));

export const useMoveMaterial = () =>
  useTheoryMutation(({ id, direction }: { id: number; direction: MoveDirection }) =>
    api.post<null>(`/theory/materials/${id}/move`, { direction }),
  );

export const useUploadMaterialFile = (materialId: number) =>
  useTheoryMutation((file: File) => api.upload<FileInfo>(`/theory/materials/${materialId}/files`, file));

export const useDeleteMaterialFile = (materialId: number) =>
  useTheoryMutation((fileId: number) => api.del<null>(`/theory/materials/${materialId}/files/${fileId}`));
