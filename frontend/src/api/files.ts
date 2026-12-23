import { useMutation, useQueryClient } from '@tanstack/react-query';

import { api } from './client';
import { LESSONS_QUERY_KEY } from './lessons';
import type { FileInfo } from './types';

export const fileUrl = (fileId: number, inline = false) => `/api/files/${fileId}${inline ? '?inline=1' : ''}`;

export function useUploadFile(lessonId: number) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => api.upload<FileInfo>(`/lessons/${lessonId}/files`, file),
    onSuccess: () => client.invalidateQueries({ queryKey: [LESSONS_QUERY_KEY] }),
  });
}

export function useDeleteFile(lessonId: number) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (fileId: number) => api.del<null>(`/lessons/${lessonId}/files/${fileId}`),
    onSuccess: () => client.invalidateQueries({ queryKey: [LESSONS_QUERY_KEY] }),
  });
}
