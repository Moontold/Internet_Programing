import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from './client';
import type { VkStatus } from './types';

export const VK_QUERY_KEY = 'vk';

const CODE_POLL_MS = 5_000;

export const isCodeActive = (status: VkStatus, now = Date.now()) =>
  !!status.code && !!status.code_expires_at && new Date(status.code_expires_at).getTime() > now;

export const useVkStatus = () =>
  useQuery({
    queryKey: [VK_QUERY_KEY],
    queryFn: () => api.get<VkStatus>('/vk'),
    refetchOnWindowFocus: true,
    refetchInterval: (query) => {
      const status = query.state.data;
      return status && !status.linked && isCodeActive(status) ? CODE_POLL_MS : false;
    },
  });

function useVkMutation<TResult>(fn: () => Promise<TResult>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => client.invalidateQueries({ queryKey: [VK_QUERY_KEY] }),
  });
}

export const useIssueVkCode = () => useVkMutation(() => api.post<VkStatus>('/vk/code'));
export const useUnlinkVk = () => useVkMutation(() => api.del<null>('/vk'));
