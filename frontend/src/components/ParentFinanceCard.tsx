import { Anchor, Button, Card, Group, Modal, Stack, Text, Title } from '@mantine/core';
import { modals } from '@mantine/modals';
import { notifications } from '@mantine/notifications';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import {
  useAddPayment,
  useDeletePayment,
  useParentFinance,
  useRemindPayment,
  useUpdatePayment,
} from '../api/finance';
import type { Payment } from '../api/types';
import { fmtDate, fmtDateTime } from '../lib/dates';
import { fmtMoney } from '../lib/format';
import { BalanceBadge } from './BalanceBadge';
import { PaymentForm } from './PaymentForm';
import { QueryState } from './QueryState';

export function ParentFinanceCard({ parentId }: { parentId: number }) {
  const finance = useParentFinance(parentId);
  const add = useAddPayment(parentId);
  const update = useUpdatePayment();
  const remove = useDeletePayment();
  const remind = useRemindPayment();
  const [adding, setAdding] = useState(false);
  const [editing, setEditing] = useState<Payment | null>(null);
  const onError = (error: Error) => notifications.show({ color: 'red', message: error.message });

  if (!finance.data) return <QueryState query={finance} />;
  const data = finance.data;

  return (
    <Card>
      <Stack gap="sm">
        <Group justify="space-between">
          <Group gap="sm">
            <Title order={4}>Оплата</Title>
            <BalanceBadge balance={data.balance} debt={data.debt} />
          </Group>
          <Group gap="xs">
            <Button
              size="xs"
              variant="default"
              disabled={data.debt <= 0}
              loading={remind.isPending}
              onClick={() =>
                remind.mutate(parentId, {
                  onSuccess: () => notifications.show({ color: 'green', message: 'Напоминание отправлено' }),
                  onError,
                })
              }
            >
              Напомнить об оплате
            </Button>
            <Button size="xs" onClick={() => setAdding(true)}>
              Внести платёж
            </Button>
          </Group>
        </Group>

        <Text size="sm" fw={600}>
          Неоплаченные занятия
        </Text>
        {data.unpaid.length === 0 && (
          <Text size="sm" c="dimmed">
            Нет
          </Text>
        )}
        {data.unpaid.map((item) => (
          <Group key={`${item.lesson_id}-${item.student_id}`} justify="space-between" wrap="nowrap">
            <Text size="sm">
              <Anchor component={Link} to={`/lessons/${item.lesson_id}`}>
                {fmtDateTime(item.held_at)}
              </Anchor>
              {' · '}
              {item.student_name}
            </Text>
            <Text size="sm">{fmtMoney(item.price)}</Text>
          </Group>
        ))}

        <Text size="sm" fw={600} mt="xs">
          Платежи
        </Text>
        {data.payments.length === 0 && (
          <Text size="sm" c="dimmed">
            Платежей ещё не было
          </Text>
        )}
        {data.payments.map((payment) => (
          <Group key={payment.id} justify="space-between" align="flex-start">
            <div>
              <Text size="sm">
                <Text span fw={600} c={payment.amount < 0 ? 'red' : undefined}>
                  {fmtMoney(payment.amount)}
                </Text>
                {' · '}
                {fmtDate(payment.paid_on)}
              </Text>
              {payment.comment && (
                <Text size="sm" c="dimmed">
                  {payment.comment}
                </Text>
              )}
            </div>
            <Group gap="xs" wrap="nowrap">
              <Button size="compact-xs" variant="default" onClick={() => setEditing(payment)}>
                Изменить
              </Button>
              <Button
                size="compact-xs"
                variant="subtle"
                color="red"
                onClick={() =>
                  modals.openConfirmModal({
                    title: 'Удалить платёж',
                    children: (
                      <Text size="sm">
                        Платёж {fmtMoney(payment.amount)} от {fmtDate(payment.paid_on)} будет удалён, баланс пересчитается.
                      </Text>
                    ),
                    labels: { confirm: 'Удалить', cancel: 'Отмена' },
                    confirmProps: { color: 'red' },
                    onConfirm: () => remove.mutate(payment.id, { onError }),
                  })
                }
              >
                Удалить
              </Button>
            </Group>
          </Group>
        ))}
      </Stack>

      <Modal opened={adding} onClose={() => setAdding(false)} title="Внести платёж">
        <PaymentForm
          busy={add.isPending}
          onSubmit={(d) => add.mutate(d, { onSuccess: () => setAdding(false), onError })}
        />
      </Modal>
      <Modal opened={editing !== null} onClose={() => setEditing(null)} title="Изменить платёж">
        {editing && (
          <PaymentForm
            initial={editing}
            busy={update.isPending}
            onSubmit={(d) =>
              update.mutate({ id: editing.id, data: d }, { onSuccess: () => setEditing(null), onError })
            }
          />
        )}
      </Modal>
    </Card>
  );
}
