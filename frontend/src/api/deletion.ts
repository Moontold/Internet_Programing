import type { QueryClient } from '@tanstack/react-query';

const KEYS_AFFECTED_BY_DELETION = ['students', 'parents', 'lessons', 'finance', 'cabinet', 'notifications'];

export function markStaleAfterDeletion(client: QueryClient) {
  return Promise.all(
    KEYS_AFFECTED_BY_DELETION.map((key) => client.invalidateQueries({ queryKey: [key], refetchType: 'none' })),
  );
}
