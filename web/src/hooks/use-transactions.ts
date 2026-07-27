import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiClient } from "@/lib/api-client";
import type { Transaction } from "@/lib/types";

export function useTransactions(accountId?: string) {
  return useQuery({
    queryKey: ["transactions", accountId ?? "all"],
    queryFn: async () =>
      (
        await apiClient.get<Transaction[]>("/api/v1/transactions", {
          params: accountId ? { account_id: accountId } : undefined,
        })
      ).data,
  });
}

export interface CreateTransactionInput {
  account_id: string;
  category_id?: string | null;
  merchant_name: string;
  amount_minor: number;
  txn_date: string;
}

export function useCreateTransaction() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (input: CreateTransactionInput) =>
      (await apiClient.post<Transaction>("/api/v1/transactions", input)).data,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["transactions"] });
      void queryClient.invalidateQueries({ queryKey: ["accounts"] });
    },
  });
}
