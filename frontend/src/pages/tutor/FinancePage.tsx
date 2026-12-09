import { Anchor, Button, Card, Group, Select, SimpleGrid, Stack, Table, Text, Title } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import dayjs from 'dayjs';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { useFinanceSummary, useMonthlyStats, useRemindPayment } from '../../api/finance';
import { BalanceBadge } from '../../components/BalanceBadge';
import { fmtMoney } from '../../lib/format';
import { QueryState } from '../../components/QueryState';

function Figure({ value, label }: { value: string; label: string }) {
  return (
    <Card>
      <Text fw={700} fz="1.75rem" lh={1.1} style={{ letterSpacing: '-0.02em' }}>
        {value}
      </Text>
      <Text size="sm" c="dimmed">
        {label}
      </Text>
    </Card>
  );
}

const monthName = (month: string) => dayjs(`${month}-01`).format('MMMM');

export function FinancePage() {
  const thisYear = dayjs().year();
  const [year, setYear] = useState(thisYear);
  const summary = useFinanceSummary();
  const remind = useRemindPayment();
  const stats = useMonthlyStats(year);
  const thisYearStats = useMonthlyStats(thisYear);
  const thisMonth = dayjs().format('YYYY-MM');
  const earnedThisMonth = thisYearStats.data?.months.find((m) => m.month === thisMonth)?.earned ?? 0;
  const years = [0, 1, 2, 3].map((delta) => String(thisYear - delta));
  const months = stats.data?.months ?? [];
  const totals = months.reduce(
    (acc, item) => ({
      lessons: acc.lessons + item.lessons_count,
      earned: acc.earned + item.earned,
      received: acc.received + item.received,
    }),
    { lessons: 0, earned: 0, received: 0 },
  );

  return (
    <Stack>
      <Title order={2}>Финансы</Title>
      <SimpleGrid cols={{ base: 1, xs: 3 }} maw={720}>
        <Figure value={fmtMoney(earnedThisMonth)} label="наработано в этом месяце" />
        <Figure value={fmtMoney(summary.data?.total_debt ?? 0)} label="долгов всего" />
        <Figure value={fmtMoney(summary.data?.total_prepaid ?? 0)} label="предоплат всего" />
      </SimpleGrid>

      {!summary.isSuccess ? (
        <QueryState query={summary} />
      ) : (
        <Card className="data-card">
          <Table.ScrollContainer minWidth={340}>
            <Table verticalSpacing="sm" highlightOnHover>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Родитель</Table.Th>
                  <Table.Th>Баланс</Table.Th>
                  <Table.Th>Не оплачено</Table.Th>
                  <Table.Th />
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {summary.data.parents.map((row) => (
                  <Table.Tr key={row.parent.id}>
                    <Table.Td>
                      <Anchor component={Link} to={`/parents/${row.parent.id}`}>
                        {row.parent.full_name}
                      </Anchor>
                    </Table.Td>
                    <Table.Td>
                      <BalanceBadge balance={row.balance} debt={row.debt} compact />
                    </Table.Td>
                    <Table.Td c={row.unpaid_count ? undefined : 'dimmed'}>
                      {row.unpaid_count ? `${row.unpaid_count} зан.` : '—'}
                    </Table.Td>
                    <Table.Td ta="right">
                      {row.debt > 0 && (
                        <Button
                          size="compact-xs"
                          variant="default"
                          onClick={() =>
                            remind.mutate(row.parent.id, {
                              onSuccess: () =>
                                notifications.show({ color: 'green', message: 'Напоминание отправлено' }),
                              onError: (error: Error) =>
                                notifications.show({ color: 'red', message: error.message }),
                            })
                          }
                        >
                          Напомнить
                        </Button>
                      )}
                    </Table.Td>
                  </Table.Tr>
                ))}
                {summary.data.parents.length === 0 && (
                  <Table.Tr>
                    <Table.Td colSpan={4} c="dimmed">
                      Родителей пока нет
                    </Table.Td>
                  </Table.Tr>
                )}
              </Table.Tbody>
            </Table>
          </Table.ScrollContainer>
        </Card>
      )}

      <Group justify="space-between" mt="md">
        <Title order={3}>Заработок по месяцам</Title>
        <Select
          data={years}
          value={String(year)}
          onChange={(v) => v && setYear(Number(v))}
          allowDeselect={false}
          w={110}
        />
      </Group>
      <Card className="data-card">
        <Table.ScrollContainer minWidth={340}>
          <Table verticalSpacing="sm">
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Месяц</Table.Th>
                <Table.Th ta="right">Занятий</Table.Th>
                <Table.Th ta="right">Наработано</Table.Th>
                <Table.Th ta="right">Получено</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {months.map((item) => {
                const empty = item.lessons_count === 0 && item.received === 0;
                return (
                  <Table.Tr key={item.month} c={empty ? 'dimmed' : undefined}>
                    <Table.Td className="first-upper">{monthName(item.month)}</Table.Td>
                    <Table.Td ta="right">{item.lessons_count || '—'}</Table.Td>
                    <Table.Td ta="right">{fmtMoney(item.earned)}</Table.Td>
                    <Table.Td ta="right">{fmtMoney(item.received)}</Table.Td>
                  </Table.Tr>
                );
              })}
              <Table.Tr fw={700}>
                <Table.Td>Итого за {year}</Table.Td>
                <Table.Td ta="right">{totals.lessons}</Table.Td>
                <Table.Td ta="right">{fmtMoney(totals.earned)}</Table.Td>
                <Table.Td ta="right">{fmtMoney(totals.received)}</Table.Td>
              </Table.Tr>
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      </Card>
    </Stack>
  );
}
