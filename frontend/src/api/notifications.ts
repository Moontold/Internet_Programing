import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from './client';
import type { NotificationsList } from './types';

export const NOTIFICATIONS_QUERY_KEY = 'notifications';
const FEED_SIZE = 20;
const REFRESH_MS = 60_000;

export const useNotifications = () =>
  useQuery({
    queryKey: [NOTIFICATIONS_QUERY_KEY],
    queryFn: () => api.get<NotificationsList>(`/notifications?limit=${FEED_SIZE}`),
    refetchInterval: REFRESH_MS,
  });

export const useMarkNotificationsRead = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api.post<null>('/notifications/read'),
    onSuccess: () => client.invalidateQueries({ queryKey: [NOTIFICATIONS_QUERY_KEY] }),
  });
};
