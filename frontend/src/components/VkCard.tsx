import { Badge, Button, Card, CopyButton, Group, Stack, Text, Title } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { useEffect, useRef, useState } from 'react';

import { isCodeActive, useIssueVkCode, useUnlinkVk, useVkStatus } from '../api/vk';
import type { VkStatus } from '../api/types';
import { fmtTime } from '../lib/dates';

type CardState = 'disabled' | 'linked' | 'code' | 'expired' | 'forbidden' | 'unlinked';

function cardState(status: VkStatus, now: number, lastCodeExpiry: string | null): CardState {
  if (!status.enabled) return 'disabled';
  if (status.linked) return 'linked';
  if (status.code && status.code_expires_at) return isCodeActive(status, now) ? 'code' : 'expired';
  if (lastCodeExpiry && new Date(lastCodeExpiry).getTime() <= now) return 'expired';
  if (status.unlinked_reason === 'messages_forbidden') return 'forbidden';
  return 'unlinked';
}

const MESSAGES: Record<Exclude<CardState, 'code'>, string> = {
  disabled: 'Уведомления во ВКонтакте не настроены. Все уведомления приходят на сайт.',
  linked: 'ВКонтакте привязан. Уведомления приходят в сообщения сообщества.',
  expired: 'Код устарел. Получите новый.',
  forbidden: 'Привязка снята: вы запретили сообщения от сообщества. Разрешите их и привяжите заново.',
  unlinked: 'Привяжите ВКонтакте, чтобы получать уведомления в сообщениях.',
};

function useRerenderAt(isoTime: string | null) {
  const [, setTick] = useState(0);
  useEffect(() => {
    if (!isoTime) return;
    const delay = new Date(isoTime).getTime() - Date.now();
    if (delay <= 0) return;
    const timer = setTimeout(() => setTick((tick) => tick + 1), delay + 250);
    return () => clearTimeout(timer);
  }, [isoTime]);
}

export function VkCard() {
  const status = useVkStatus();
  const issue = useIssueVkCode();
  const unlink = useUnlinkVk();
  const lastCodeExpiry = useRef<string | null>(null);
  if (status.data?.code_expires_at) lastCodeExpiry.current = status.data.code_expires_at;
  if (status.data?.linked) lastCodeExpiry.current = null;
  useRerenderAt(status.data?.code_expires_at ?? null);
  const onError = (error: Error) => notifications.show({ color: 'red', message: error.message });

  const getCode = () => issue.mutate(undefined, { onError });
  const doUnlink = () =>
    unlink.mutate(undefined, {
      onSuccess: () =>
        notifications.show({ color: 'green', message: 'ВКонтакте отвязан. Уведомления приходят только на сайт.' }),
      onError,
    });

  const title = (
    <Group justify="space-between" mb="xs">
      <Title order={4}>ВКонтакте</Title>
      {status.data?.linked && (
        <Badge color="green" variant="light">
          Привязан
        </Badge>
      )}
    </Group>
  );

  if (status.isError)
    return (
      <Card>
        {title}
        <Text c="dimmed">{status.error.message}</Text>
      </Card>
    );
  if (!status.data) return null;

  const data = status.data;
  const state = cardState(data, Date.now(), lastCodeExpiry.current);

  if (state === 'code')
    return (
      <Card>
        {title}
        <Stack gap="sm">
          <Text>Отправьте этот код в сообщения сообщества:</Text>
          <Group gap="sm" align="center">
            <Text className="vk-code" aria-label="Код привязки">
              {data.code}
            </Text>
            <CopyButton value={data.code ?? ''}>
              {({ copied, copy }) => (
                <Button size="xs" variant="default" onClick={copy}>
                  {copied ? 'Скопировано' : 'Скопировать'}
                </Button>
              )}
            </CopyButton>
          </Group>
          <Text size="sm" c="dimmed">
            Действует до {fmtTime(data.code_expires_at ?? '')}
          </Text>
          <Group gap="xs">
            {data.community_url && (
              <Button component="a" href={data.community_url} target="_blank" rel="noopener noreferrer">
                Написать сообществу
              </Button>
            )}
            <Button variant="default" loading={issue.isPending} onClick={getCode}>
              Получить новый код
            </Button>
          </Group>
          <Text size="xs" c="dimmed">
            Когда бот ответит «Готово!», здесь появится «ВКонтакте привязан».
          </Text>
        </Stack>
      </Card>
    );

  return (
    <Card>
      {title}
      <Stack gap="sm" align="flex-start">
        <Text c={state === 'disabled' ? 'dimmed' : undefined}>{MESSAGES[state]}</Text>
        {state === 'linked' && (
          <Button variant="light" color="red" loading={unlink.isPending} onClick={doUnlink}>
            Отвязать
          </Button>
        )}
        {(state === 'unlinked' || state === 'expired' || state === 'forbidden') && (
          <Button loading={issue.isPending} onClick={getCode}>
            Получить код
          </Button>
        )}
      </Stack>
    </Card>
  );
}
