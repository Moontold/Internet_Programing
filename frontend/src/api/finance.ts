import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from './client';
import type {
  FinanceSummary,
  MonthlyStats,
  ParentBalance,
  ParentFinance,
  Payment,
  PaymentCreate,
  PaymentUpdate,
} from './types';

export const FINANCE_QUERY_KEY = 'finance';

export const useFinanceSummary = () =>
  useQuery({ queryKey: [FINANCE_QUERY_KEY, 'summary'], queryFn: () => api.get<FinanceSummary>('/finance/summary') });

export const useMonthlyStats = (year: number) =>
  useQuery({
    queryKey: [FINANCE_QUERY_KEY, 'stats', year],
    queryFn: () => api.get<MonthlyStats>(`/finance/stats?year=${year}`),
  });

export const useParentFinance = (parentId: number) =>
  useQuery({
    queryKey: [FINANCE_QUERY_KEY, 'parent', parentId],
    queryFn: () => api.get<ParentFinance>(`/parents/${parentId}/finance`),
    enabled: Number.isFinite(parentId),
  });

export const useOwnBalance = () =>
  useQuery({ queryKey: [FINANCE_QUERY_KEY, 'own'], queryFn: () => api.get<ParentBalance>('/parent/finance') });

function usePaymentMutation<TVars>(fn: (vars: TVars) => Promise<unknown>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      client.invalidateQueries({ queryKey: [FINANCE_QUERY_KEY] });
      client.invalidateQueries({ queryKey: ['parents'] });
      client.invalidateQueries({ queryKey: ['students'] });
      client.invalidateQueries({ queryKey: ['lessons'] });
      client.invalidateQueries({ queryKey: ['cabinet'] });
    },
  });
}

export const useAddPayment = (parentId: number) =>
  usePaymentMutation((data: PaymentCreate) => api.post<Payment>(`/parents/${parentId}/payments`, data));
export const useUpdatePayment = () =>
  usePaymentMutation(({ id, data }: { id: number; data: PaymentUpdate }) =>
    api.patch<Payment>(`/payments/${id}`, data),
  );
export const useDeletePayment = () => usePaymentMutation((id: number) => api.del<null>(`/payments/${id}`));

export const useRemindPayment = () =>
  useMutation({ mutationFn: (parentId: number) => api.post<null>(`/parents/${parentId}/remind-payment`) });
