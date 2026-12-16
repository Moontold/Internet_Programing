import { AppShell as MantineShell, Button, Container, Group, Text } from '@mantine/core';
import { type ReactNode } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';

import type { Role } from '../api/types';
import { useAuth } from '../auth/AuthContext';
import { NotificationBell } from './NotificationBell';

interface NavItem {
  to: string;
  label: string;
}

const NAV: Record<Role, NavItem[]> = {
  tutor: [
    { to: '/schedule', label: 'Расписание' },
    { to: '/students', label: 'Ученики' },
    { to: '/parents', label: 'Родители' },
    { to: '/finance', label: 'Финансы' },
    { to: '/theory', label: 'Теория' },
  ],
  parent: [
    { to: '/children', label: 'Дети' },
    { to: '/theory', label: 'Теория' },
  ],
  student: [
    { to: '/my/schedule', label: 'Расписание' },
    { to: '/my/lessons', label: 'Занятия' },
    { to: '/theory', label: 'Теория' },
  ],
};

export function AppShell({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  if (!user) return <>{children}</>;
  const items = [...NAV[user.role], { to: '/profile', label: 'Профиль' }];

  return (
    <MantineShell header={{ height: 60 }} footer={{ height: 56, collapsed: false }} padding={0}>
      <MantineShell.Header className="app-header" withBorder={false}>
        <Container size="lg" h="100%">
          <Group h="100%" justify="space-between">
            <Group gap="xl">
              <NavLink to="/" className="app-brand">
                Занятия
              </NavLink>
              <Group gap={0} visibleFrom="sm">
                {items.map((item) => (
                  <NavLink key={item.to} to={item.to} className="app-nav-link">
                    {item.label}
                  </NavLink>
                ))}
              </Group>
            </Group>
            <Group gap="sm">
              <NotificationBell />
              <Text size="sm" c="dimmed" visibleFrom="sm">
                {user.full_name}
              </Text>
              <Button
                size="xs"
                variant="default"
                onClick={async () => {
                  await logout();
                  navigate('/login');
                }}
              >
                Выйти
              </Button>
            </Group>
          </Group>
        </Container>
      </MantineShell.Header>
      <MantineShell.Main pb={80}>
        <Container size="lg" py="xl">
          {children}
        </Container>
      </MantineShell.Main>
      <MantineShell.Footer className="app-footer" hiddenFrom="sm" withBorder={false}>
        <Group h="100%" gap={0} wrap="nowrap" className="app-tabs">
          {items.map((item) => (
            <NavLink key={item.to} to={item.to} className="app-tab">
              {item.label}
            </NavLink>
          ))}
        </Group>
      </MantineShell.Footer>
    </MantineShell>
  );
}
