import { Button, Center, Loader, Stack, Text } from '@mantine/core';
import type { ReactNode } from 'react';

interface QueryLike {
  isPending: boolean;
  isError: boolean;
  error: Error | null;
  refetch: () => unknown;
}

export function EmptyState({ children }: { children: ReactNode }) {
  return <Text c="dimmed">{children}</Text>;
}

export function QueryState({ query }: { query: QueryLike }) {
  if (query.isError)
    return (
      <Stack gap="xs" align="flex-start" py="md">
        <Text c="red">{query.error?.message}</Text>
        <Button size="xs" variant="default" onClick={() => query.refetch()}>
          Повторить
        </Button>
      </Stack>
    );
  if (query.isPending)
    return (
      <Center py="xl">
        <Loader size="sm" aria-label="Загрузка" />
      </Center>
    );
  return null;
}
