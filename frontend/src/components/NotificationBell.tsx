import { ActionIcon, Indicator, Popover, ScrollArea, Stack, Text, UnstyledButton } from '@mantine/core';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { useMarkNotificationsRead, useNotifications } from '../api/notifications';
import type { NotificationItem, Role } from '../api/types';
import { useAuth } from '../auth/AuthContext';
import { fmtRelative } from '../lib/dates';
import { QueryState } from './QueryState';

const SCHEDULE_SECTION: Partial<Record<Role, string>> = { parent: '/children', student: '/my/schedule' };
const MONEY_KINDS: NotificationItem['kind'][] = ['debt', 'payment_reminder'];

function targetFor(item: NotificationItem, role: Role): string | null {
  if (item.kind === 'schedule_changed') return SCHEDULE_SECTION[role] ?? null;
  if (MONEY_KINDS.includes(item.kind)) return role === 'parent' ? '/children' : null;
  return item.lesson_id ? `/lessons/${item.lesson_id}` : null;
}

function BellIcon() {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9" />
      <path d="M13.7 21a2 2 0 0 1-3.4 0" />
    </svg>
  );
}

export function NotificationBell() {
  const { user } = useAuth();
  const feed = useNotifications();
  const markRead = useMarkNotificationsRead();
  const navigate = useNavigate();
  const [opened, setOpened] = useState(false);
  const [freshIds, setFreshIds] = useState<Set<number>>(new Set());
  const items = feed.data?.items ?? [];
  const unread = feed.data?.unread_count ?? 0;

  if (!user) return null;

  const open = () => {
    setFreshIds(new Set(items.filter((item) => !item.read).map((item) => item.id)));
    setOpened(true);
    if (unread > 0) markRead.mutate();
  };

  return (
    <Popover opened={opened} onChange={setOpened} position="bottom-end" width={340} shadow="md" withinPortal>
      <Popover.Target>
        <Indicator label={unread > 9 ? '9+' : unread} size={16} disabled={unread === 0} color="ink.7" offset={4}>
          <ActionIcon
            variant="subtle"
            color="slate.7"
            size="lg"
            aria-label={unread > 0 ? `Уведомления: ${unread} новых` : 'Уведомления'}
            onClick={() => (opened ? setOpened(false) : open())}
          >
            <BellIcon />
          </ActionIcon>
        </Indicator>
      </Popover.Target>
      <Popover.Dropdown p={0} maw="calc(100vw - 32px)">
        <QueryState query={feed} />
        {feed.isSuccess && items.length === 0 && (
          <Text size="sm" c="dimmed" p="md">
            Пока ничего нового
          </Text>
        )}
        <ScrollArea.Autosize mah={380} type="auto">
          <Stack gap={0}>
            {items.map((item) => {
              const to = targetFor(item, user.role);
              return (
                <UnstyledButton
                  key={item.id}
                  className="notification-row"
                  data-unread={freshIds.has(item.id) || undefined}
                  data-link={to ? true : undefined}
                  style={{ cursor: to ? 'pointer' : 'default' }}
                  onClick={() => {
                    if (!to) return;
                    setOpened(false);
                    navigate(to);
                  }}
                >
                  <Text size="sm" fw={600} lh={1.3}>
                    {item.title}
                  </Text>
                  {item.body && (
                    <Text size="sm" c="dimmed" lineClamp={2}>
                      {item.body}
                    </Text>
                  )}
                  <Text size="xs" c="dimmed" mt={2}>
                    {fmtRelative(item.created_at)}
                  </Text>
                </UnstyledButton>
              );
            })}
          </Stack>
        </ScrollArea.Autosize>
      </Popover.Dropdown>
    </Popover>
  );
}
