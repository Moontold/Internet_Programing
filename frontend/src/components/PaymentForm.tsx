import { Button, NumberInput, Stack, Textarea } from '@mantine/core';
import { DateInput } from '@mantine/dates';
import dayjs from 'dayjs';
import { useState, type FormEvent } from 'react';

import type { Payment, PaymentCreate } from '../api/types';
import { toDateOnly } from '../lib/dates';

const MAX_AMOUNT = 1_000_000;

interface Props {
  initial?: Payment;
  busy?: boolean;
  onSubmit: (data: PaymentCreate) => void;
}

function amountError(amount: number | string): string | null {
  if (amount === '' || Number(amount) === 0) return 'Сумма платежа не может быть нулевой';
  if (Math.abs(Number(amount)) > MAX_AMOUNT) return 'Сумма платежа слишком большая';
  return null;
}

function dateError(paidOn: Date | null): string | null {
  if (!paidOn) return 'Укажите дату платежа';
  if (dayjs(paidOn).isAfter(dayjs(), 'day')) return 'Дата платежа не может быть в будущем';
  return null;
}

export function PaymentForm({ initial, busy, onSubmit }: Props) {
  const [amount, setAmount] = useState<number | string>(initial?.amount ?? '');
  const [paidOn, setPaidOn] = useState<Date | null>(initial ? dayjs(initial.paid_on).toDate() : new Date());
  const [comment, setComment] = useState(initial?.comment ?? '');
  const [submitted, setSubmitted] = useState(false);

  const errors = { amount: amountError(amount), paidOn: dateError(paidOn) };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    setSubmitted(true);
    if (errors.amount || errors.paidOn || !paidOn) return;
    onSubmit({ amount: Number(amount), paid_on: toDateOnly(paidOn), comment });
  };

  return (
    <form onSubmit={submit} noValidate>
      <Stack>
        <NumberInput
          label="Сумма, ₽"
          description="Отрицательная сумма — возврат или исправление ошибочной записи"
          value={amount}
          onChange={setAmount}
          allowDecimal={false}
          thousandSeparator=" "
          step={500}
          error={submitted && errors.amount}
          required
          data-autofocus
        />
        <DateInput
          label="Дата"
          value={paidOn}
          onChange={setPaidOn}
          valueFormat="D MMMM YYYY"
          maxDate={new Date()}
          error={submitted && errors.paidOn}
          required
        />
        <Textarea
          label="Комментарий"
          value={comment}
          onChange={(e) => setComment(e.currentTarget.value)}
          maxLength={500}
          autosize
        />
        <Button type="submit" loading={busy}>
          {initial ? 'Сохранить' : 'Внести'}
        </Button>
      </Stack>
    </form>
  );
}
