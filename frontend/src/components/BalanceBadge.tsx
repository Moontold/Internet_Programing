import { Text } from '@mantine/core';

import { fmtMoney } from '../lib/format';

interface Props {
  balance: number;
  debt: number;
  compact?: boolean;
}

export function BalanceBadge({ balance, debt, compact = false }: Props) {
  if (debt > 0) {
    return <span className="alert-pill">{compact ? fmtMoney(-debt) : `Долг: ${fmtMoney(debt)}`}</span>;
  }
  if (balance > 0) {
    return (
      <Text span fw={600}>
        {compact ? fmtMoney(balance) : `Предоплата: ${fmtMoney(balance)}`}
      </Text>
    );
  }
  return (
    <Text span c="dimmed">
      {compact ? '0 ₽' : 'Баланс: 0 ₽'}
    </Text>
  );
}
